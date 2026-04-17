"""
Deterministic Question Selection Engine.

Uses strict weighted scoring and explicit sorting algorithms to guarantee
identical outcomes for identical blueprints over identical question banks.
"""

from fastapi import HTTPException
from collections import defaultdict
from app.db import get_supabase

class SelectionGapError(Exception):
    def __init__(self, section_name: str, missing_type: str, missing_marks: int | None, difficulty_quotas: dict, subject_id: str, topic_ids: list[str], subtopic_ids: list[str] | None):
        self.section_name = section_name
        self.missing_type = missing_type
        self.missing_marks = missing_marks
        self.difficulty_quotas = difficulty_quotas
        self.subject_id = subject_id
        # We pass target taxonomy nodes directly to the generator
        self.topic_ids = topic_ids
        self.subtopic_ids = subtopic_ids
        super().__init__(f"Gap in Section '{section_name}': Requires {missing_type} [{missing_marks} marks]")
        
def compute_difficulty_quotas(total_questions: int, distribution: dict) -> dict[str, int]:
    """Deterministically allocates difficulty counts ensuring sum equals total."""
    easy = int(round(total_questions * distribution.get("easy", 0.33)))
    medium = int(round(total_questions * distribution.get("medium", 0.34)))
    hard = total_questions - easy - medium
    
    # Handle rare rounding edge cases forcing negatives
    if hard < 0:
        if medium > easy:
            medium += hard
        else:
            easy += hard
        hard = 0
        
    return {"easy": easy, "medium": medium, "hard": hard}

def generate_exam(blueprint_id: str) -> dict:
    db = get_supabase()
    
    # 1. Load Blueprint
    bp_resp = db.table("exam_blueprints").select("*").eq("id", blueprint_id).maybe_single().execute()
    if not bp_resp.data:
        raise HTTPException(404, "Blueprint not found")
    bp = bp_resp.data
    
    if bp["status"] != "finalized":
        raise HTTPException(400, "Can only generate exams from finalized blueprints.")
        
    priorities_data = db.table("subtopic_priorities").select("*").eq("blueprint_id", blueprint_id).execute().data or []
    constraints_data = db.table("blueprint_constraints").select("*").eq("blueprint_id", blueprint_id).execute().data or []
    
    # 2. Extract configuration
    sections = bp["blueprint_data"].get("sections", [])
    priorities = {p["subtopic_id"]: p for p in priorities_data}
    
    must_include = defaultdict(set)
    must_exclude = defaultdict(set)
    for c in constraints_data:
        t = c["constraint_type"]
        if t == "must_include": must_include[c["target_type"]].add(c["target_id"])
        elif t == "must_exclude": must_exclude[c["target_type"]].add(c["target_id"])
        
    # 3. State tracking
    difficulty_quotas = compute_difficulty_quotas(bp["total_questions"], bp["difficulty_distribution"])
    subtopic_counts = defaultdict(int)
    
    # 4. Fetch Question Pool
    pool_resp = db.table("questions").select("*, tags:question_tags(tag_id)").eq("subject_id", bp["subject_id"]).execute()
    pool = pool_resp.data or []
    
    def is_excluded(q) -> bool:
        if q["topic_id"] in must_exclude["topic"]: return True
        if q["subtopic_id"] and q["subtopic_id"] in must_exclude["subtopic"]: return True
        if q["id"] in must_exclude["question"]: return True
        return False
        
    def is_included(q) -> bool:
        if q["topic_id"] in must_include["topic"]: return True
        if q["subtopic_id"] and q["subtopic_id"] in must_include["subtopic"]: return True
        if q["id"] in must_include["question"]: return True
        return False

    # 5. Iterative Selection
    exam_sections = []
    selected_questions_global = set()
    
    for sec in sections:
        section_id = sec["id"]
        count = sec["count"]
        q_type = sec["question_type"]
        marks = sec["marks_each"]
        
        section_selections = []
        
        while len(section_selections) < count:
            valid_pool = []
            for q in pool:
                if q["id"] in selected_questions_global:
                    continue
                if is_excluded(q):
                    continue
                if q_type != "mixed" and q["question_type"] != q_type:
                    continue
                if marks is not None and q["marks"] != marks:
                    continue
                    
                # Quota checks
                if difficulty_quotas[q["difficulty"]] <= 0:
                    continue
                    
                p_rules = priorities.get(q["subtopic_id"], {})
                max_q = p_rules.get("max_questions")
                if max_q is not None and subtopic_counts[q["subtopic_id"]] >= max_q:
                    continue
                    
                # Score Calculation
                weight = p_rules.get("priority_weight", 1.0)
                score = (float(weight) * 10)
                
                # Incorporate Phase 8 quality_score loop (offsetting extreme penalties or boons linearly)
                q_score = q.get("quality_score", 100.0)
                quality_delta = q_score - 100.0
                score += quality_delta
                
                min_q = p_rules.get("min_questions", 0)
                if subtopic_counts[q["subtopic_id"]] < min_q:
                    score += 50
                    
                if is_included(q):
                    score += 1000.0
                    
                valid_pool.append((score, q))
            
            if not valid_pool:
                # Build explicit structured error for the orchestrator to catch and generate AI questions
                
                # Determine which topics/subtopics are most critical to fill.
                # If there are must_include rules that aren't met, feed those to the AI.
                # Otherwise, feed the highest priority subtopics that haven't reached their min_questions or are just generally prioritized.
                target_topics = list(must_include["topic"])
                target_subtopics = list(must_include["subtopic"])
                
                if not target_topics and not target_subtopics:
                    # Collect prioritized subtopics mapped to this blueprint
                    sorted_priorities = sorted(priorities.values(), key=lambda x: (-x.get("priority_weight", 1.0), -x.get("min_questions", 0)))
                    if sorted_priorities:
                        top_p = sorted_priorities[0]
                        target_topics = [top_p["topic_id"]]
                        target_subtopics = [top_p["subtopic_id"]]

                raise SelectionGapError(
                    section_name=sec["name"],
                    missing_type=q_type,
                    missing_marks=marks,
                    difficulty_quotas=dict(difficulty_quotas),
                    subject_id=bp["subject_id"],
                    topic_ids=target_topics,
                    subtopic_ids=target_subtopics,
                )
                
            # Deterministic Primary/Secondary/Tertiary Sort
            # Sort by: Score (DESC), times_asked (ASC), id (ASC)
            valid_pool.sort(key=lambda x: (-x[0], x[1]["times_asked"], x[1]["id"]))
            
            best_tuple = valid_pool[0]
            best_q = best_tuple[1]
            
            # Commit selection
            section_selections.append({
                "id": best_q["id"],
                "selection_score": best_tuple[0],
                "is_ai_replaced": False
            })
            selected_questions_global.add(best_q["id"])
            
            difficulty_quotas[best_q["difficulty"]] -= 1
            if best_q["subtopic_id"]:
                subtopic_counts[best_q["subtopic_id"]] += 1
                
        exam_sections.append({
            "section_id": section_id,
            "questions": section_selections
        })
        
    return {
        "blueprint_id": blueprint_id,
        "organization_id": bp["organization_id"],
        "created_by": bp["created_by"],
        "status": "finalized",
        "sections": exam_sections
    }

def get_replacement_question(blueprint_id: str, section_id: str, exclude_ids: list[str]) -> dict:
    """
    Reruns the deterministic matrix exclusively to find a 1:1 slot replacement.
    Strictly excludes the array of previously utilized IDs.
    Returns: {"id": str, "selection_score": float, "is_ai_replaced": bool}
    """
    db = get_supabase()
    
    # Needs entire matrix logic to be accurate
    bp_resp = db.table("exam_blueprints").select("*").eq("id", blueprint_id).maybe_single().execute()
    if not bp_resp.data: raise HTTPException(404, "Blueprint not found")
    bp = bp_resp.data
    
    sec = next((s for s in bp["blueprint_data"]["sections"] if s["id"] == section_id), None)
    if not sec: raise HTTPException(404, "Section not found")
        
    priorities_data = db.table("subtopic_priorities").select("*").eq("blueprint_id", blueprint_id).execute().data or []
    constraints_data = db.table("blueprint_constraints").select("*").eq("blueprint_id", blueprint_id).execute().data or []
    
    priorities = {p["subtopic_id"]: p for p in priorities_data}
    
    must_include = defaultdict(set)
    must_exclude = defaultdict(set)
    for c in constraints_data:
        t = c["constraint_type"]
        if t == "must_include": must_include[c["target_type"]].add(c["target_id"])
        elif t == "must_exclude": must_exclude[c["target_type"]].add(c["target_id"])
        
    def is_excluded(q) -> bool:
        if q["topic_id"] in must_exclude["topic"]: return True
        if q["subtopic_id"] and q["subtopic_id"] in must_exclude["subtopic"]: return True
        if q["id"] in must_exclude["question"]: return True
        return False
        
    def is_included(q) -> bool:
        if q["topic_id"] in must_include["topic"]: return True
        if q["subtopic_id"] and q["subtopic_id"] in must_include["subtopic"]: return True
        if q["id"] in must_include["question"]: return True
        return False

    pool_resp = db.table("questions").select("*, tags:question_tags(tag_id)").eq("subject_id", bp["subject_id"]).execute()
    pool = pool_resp.data or []
    
    valid_pool = []
    
    for q in pool:
        if q["id"] in exclude_ids: continue
        if is_excluded(q): continue
        if sec["question_type"] != "mixed" and q["question_type"] != sec["question_type"]: continue
        if sec["marks_each"] is not None and q["marks"] != sec["marks_each"]: continue
        
        p_rules = priorities.get(q["subtopic_id"], {})
        
        # Base Selection Score Equation mapping Priorities + Hard Includes + Feedback Quality Modifier
        score = (float(p_rules.get("priority_weight", 1.0)) * 10)
        
        # Incorporate Phase 8 quality_score loop (offsetting extreme penalties or boons linearly)
        q_score = q.get("quality_score", 100.0)
        # Quality score delta: e.g. 100=0 change. 70=-30. 115=+15.
        quality_delta = q_score - 100.0
        score += quality_delta
        
        # Hard constraints get overwhelming absolute priority so deterministic sorting locks them first
        if is_included(q): score += 1000.0
        
        valid_pool.append((score, q))
        
    if not valid_pool:
        raise HTTPException(400, "No valid replacement questions exist in the Question Bank matching section constraints.")
        
    valid_pool.sort(key=lambda x: (-x[0], x[1]["times_asked"], x[1]["id"]))
    best = valid_pool[0]
    
    return {
        "id": best[1]["id"],
        "selection_score": best[0],
        "is_ai_replaced": False
    }
