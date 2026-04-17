"""
Generated Exams Router.

Manages the triggering of the selection engine and retrieval of generated papers.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import StreamingResponse

from app.db import get_supabase
from app.engines.selection_engine import generate_exam, SelectionGapError
from app.engines.ai_generator import generate_questions_for_gap
from app.engines.ai_validator import validate_generated_question
from app.engines.export_engine import generate_exam_pdf, generate_exam_docx
from app.schemas.exam import ExamGenerateReq, ExamOut, ExamFullOut

router = APIRouter(prefix="/api/exams", tags=["exams"])


@router.post("/generate", response_model=ExamOut, status_code=status.HTTP_201_CREATED)
def trigger_generation(
    body: ExamGenerateReq,
):
    """
    Run the deterministic selection engine against a finalized blueprint.
    If exhausted, explicitly invokes the AI Generator to patch the gap.
    Repeats up to 2 times before falling back to strict failure Mode.
    Creates a new generated_exams row and increments times_asked on selected questions.
    """
    db = get_supabase()
    
    # Run Engine with AI fallbacks
    MAX_RETRIES = 2
    raw_exam = None
    
    for attempt in range(MAX_RETRIES + 1):
        try:
            raw_exam = generate_exam(str(body.blueprint_id))
            break
        except SelectionGapError as e:
            if attempt >= MAX_RETRIES:
                # Target failure mode: strict halt and structured error text.
                raise HTTPException(400, str(e))
                
            print(f"Selection engine trapped gap: {str(e)}")
            
            # Retrieve taxonomy names to context prompt the LLM explicitly
            subject = db.table("subjects").select("name, organization_id").eq("id", e.subject_id).maybe_single().execute().data
            if not subject: raise HTTPException(400, str(e))
            
            topic_id = e.topic_ids[0] if e.topic_ids else None
            if not topic_id: raise HTTPException(400, str(e))
            
            topic = db.table("topics").select("name").eq("id", topic_id).maybe_single().execute().data
            subtopic_id = e.subtopic_ids[0] if e.subtopic_ids else None
            subtopic = None
            if subtopic_id:
                subtopic = db.table("subtopics").select("name").eq("id", subtopic_id).maybe_single().execute().data

            # Figure out what difficulty to ask for
            # Find the highest remaining quota bucket (e.g. need 2 easy, 0 med -> ask for easy)
            best_diff = "medium"
            if e.difficulty_quotas:
                best_diff = max(e.difficulty_quotas.items(), key=lambda x: x[1])[0]
                
            # 1. GENERATE
            print(f"Triggering OpenRouter generation for 1 {best_diff} {e.missing_type} question...")
            new_q = generate_questions_for_gap(
                missing_type=e.missing_type,
                missing_marks=e.missing_marks,
                target_difficulty=best_diff,
                subject_name=subject["name"],
                topic_name=topic["name"] if topic else "General",
                subtopic_name=subtopic["name"] if subtopic else None
            )
            
            if not new_q:
                # LLM execution failed or returned garbage, fallback to strict failure
                raise HTTPException(400, "AI generator failed to respond correctly. " + str(e))
                
            # 2. VALIDATE
            is_valid = validate_generated_question(new_q, topic_id)
            if not is_valid:
                raise HTTPException(400, "AI generated an invalid or duplicative question. " + str(e))
                
            # 3. INSERT
            q_payload = {
                "organization_id": subject["organization_id"],
                "subject_id": e.subject_id,
                "topic_id": topic_id,
                "subtopic_id": subtopic_id,
                "question_text": new_q["question_text"],
                "question_type": new_q["question_type"],
                "marks": new_q["marks"],
                "difficulty": new_q["difficulty"],
                "bt_level": new_q["bt_level"],
                "is_generated": True,
                "metadata": {"confidence_score": 85.0}, # Simulated heuristic baseline for prototype
                "created_by": None
            }
            
            ins_resp = db.table("questions").insert(q_payload).execute()
            if not ins_resp.data:
                raise HTTPException(500, "Failed to insert generated question")
                
            q_id = ins_resp.data[0]["id"]
            
            # Tagging
            if new_q["tags"]:
                for t in new_q["tags"]:
                    tag_resp = db.table("tags").select("id").eq("organization_id", subject["organization_id"]).eq("name", t).maybe_single().execute()
                    tag_id = None
                    if tag_resp.data:
                        tag_id = tag_resp.data["id"]
                    else:
                        tag_ins = db.table("tags").insert({"name": t, "organization_id": subject["organization_id"]}).execute()
                        if tag_ins.data: tag_id = tag_ins.data[0]["id"]
                    if tag_id:
                        db.table("question_tags").insert({"question_id": q_id, "tag_id": tag_id}).execute()
                        
            print(f"Successfully bridged gap! Retrying generation... (Attempt {attempt+1}/{MAX_RETRIES})")
            # Loop restarts with the new question in the DB!
    
    if not raw_exam:
        raise HTTPException(500, "Engine failed unexpectedly.")

    
    # Validate uniqueness
    existing = db.table("generated_exams").select("id").eq("blueprint_id", str(body.blueprint_id)).execute()
    if existing.data:
        # For simplicity, we currently allow one exam per blueprint. You could allow multiple or archive old ones.
        # But let's delete the old one or just create a new one. We create a new one.
        pass

    # Transaction-like persistence
    exam_ins = db.table("generated_exams").insert(raw_exam).execute()
    if not exam_ins.data:
        raise HTTPException(500, "Failed to persist generated exam")
        
    exam_row = exam_ins.data[0]
    
    # Increment times_asked for heavily rotated questions
    all_selected_q = []
    for s in raw_exam["sections"]:
        all_selected_q.extend([q["id"] for q in s["questions"]])
        
    # We loop update due to postgrest limitations on bulk updating varying rows, 
    # ideally an RPC would do this, but this is fine for a demo prototype.
    if all_selected_q:
        q_resp = db.table("questions").select("id, times_asked").in_("id", all_selected_q).execute()
        for q in (q_resp.data or []):
            db.table("questions").update({"times_asked": q["times_asked"] + 1}).eq("id", q["id"]).execute()
            
    return exam_row


@router.get("/{exam_id}", response_model=ExamFullOut)
def get_exam(exam_id: str):
    """Retrieve full exam heavily hydrated with actual question datastructures."""
    db = get_supabase()
    
    exam_resp = db.table("generated_exams").select("*").eq("id", exam_id).maybe_single().execute()
    if not exam_resp.data:
        raise HTTPException(404, "Exam not found")
    exam = exam_resp.data
    
    # Collect all needed question ids
    req_question_ids = []
    for s in exam["sections"]:
        req_question_ids.extend([q["id"] for q in s["questions"]])
        
    questions = []
    if req_question_ids:
        q_resp = db.table("questions").select("*, tags:question_tags(tags(*))").in_("id", req_question_ids).execute()
        raw_qs = q_resp.data or []
        # Flatten tags relation
        for q in raw_qs:
            q["tags"] = [t["tags"] for t in q.get("tags", []) if t.get("tags")]
            questions.append(q)
            
    q_map = {q["id"]: q for q in questions}
    
    # Hydrate sections preserving strict order
    hydrated_sections = []
    for s in exam["sections"]:
        hydrated_qs = []
        for q_ref in s["questions"]:
            qid = q_ref["id"]
            if qid in q_map:
                hq = dict(q_map[qid])
                hq["selection_score"] = q_ref.get("selection_score", 0.0)
                hq["is_ai_replaced"] = q_ref.get("is_ai_replaced", False)
                hydrated_qs.append(hq)
        hydrated_sections.append({
            "section_id": s["section_id"],
            "questions": hydrated_qs
        })
        
    return {
        **exam,
        "hydrated_sections": hydrated_sections
    }

from pydantic import BaseModel
class ReplaceReq(BaseModel):
    section_id: str
    question_id: str

@router.put("/{exam_id}/replace")
def replace_question(exam_id: str, body: ReplaceReq):
    """Deterministically find the next best question and swap it in."""
    from app.engines.selection_engine import get_replacement_question
    db = get_supabase()
    
    exam = db.table("generated_exams").select("*").eq("id", exam_id).maybe_single().execute().data
    if not exam: raise HTTPException(404, "Exam not found")
    
    # Collect IDs already in the entire paper to brutally exclude them
    exclude_ids = []
    for s in exam["sections"]:
        exclude_ids.extend([q["id"] for q in s["questions"]])
        
    new_q_ref = get_replacement_question(exam["blueprint_id"], body.section_id, exclude_ids)
    
    # Swap
    for s in exam["sections"]:
        if s["section_id"] == body.section_id:
            for i, q_ref in enumerate(s["questions"]):
                if q_ref["id"] == body.question_id:
                    s["questions"][i] = new_q_ref
                    break
                    
    db.table("generated_exams").update({"sections": exam["sections"]}).eq("id", exam_id).execute()
    return {"status": "success", "new_ref": new_q_ref}


@router.delete("/{exam_id}/sections/{section_id}/questions/{question_id}")
def delete_question(exam_id: str, section_id: str, question_id: str):
    """Pluck a question out of the paper blindly."""
    db = get_supabase()
    exam = db.table("generated_exams").select("*").eq("id", exam_id).maybe_single().execute().data
    if not exam: raise HTTPException(404, "Exam not found")
    
    found = False
    for s in exam["sections"]:
        if s["section_id"] == section_id:
            s["questions"] = [q for q in s["questions"] if q["id"] != question_id]
            found = True
            
    if not found:
        raise HTTPException(404, "Section not found.")
        
    db.table("generated_exams").update({"sections": exam["sections"]}).eq("id", exam_id).execute()
    return {"status": "deleted"}


@router.put("/{exam_id}/regenerate")
def regenerate_question(exam_id: str, body: ReplaceReq):
    """Explicitly tell AI to write a brand new question for this exact slot."""
    db = get_supabase()
    exam = db.table("generated_exams").select("*").eq("id", exam_id).maybe_single().execute().data
    if not exam: raise HTTPException(404, "Exam not found")
    
    # We need the previous question's metadata to ask the AI for an exact drop-in replacement
    old_q = db.table("questions").select("*").eq("id", body.question_id).maybe_single().execute().data
    if not old_q: raise HTTPException(404, "Old question not found")
    
    subject = db.table("subjects").select("name, organization_id").eq("id", old_q["subject_id"]).maybe_single().execute().data
    topic = db.table("topics").select("name").eq("id", old_q["topic_id"]).maybe_single().execute().data if old_q["topic_id"] else None
    subtopic = db.table("subtopics").select("name").eq("id", old_q["subtopic_id"]).maybe_single().execute().data if old_q["subtopic_id"] else None
    
    new_q = generate_questions_for_gap(
        missing_type=old_q["question_type"],
        missing_marks=old_q["marks"],
        target_difficulty=old_q["difficulty"],
        subject_name=subject["name"] if subject else "General",
        topic_name=topic["name"] if topic else "General",
        subtopic_name=subtopic["name"] if subtopic else None
    )
    if not new_q: raise HTTPException(500, "AI failed to generate replacement.")
    
    # Bypass rapidfuzz validator here? No, let's validate it briefly
    is_valid = validate_generated_question(new_q, old_q["topic_id"])
    if not is_valid: raise HTTPException(400, "AI generated an invalid or duplicative replacement.")
    
    q_payload = {
        "organization_id": old_q["organization_id"],
        "subject_id": old_q["subject_id"],
        "topic_id": old_q["topic_id"],
        "subtopic_id": old_q["subtopic_id"],
        "question_text": new_q["question_text"],
        "question_type": old_q["question_type"], # Lock it
        "marks": old_q["marks"], # Lock it
        "difficulty": old_q["difficulty"],
        "bt_level": new_q["bt_level"],
        "is_generated": True,
        "metadata": {"confidence_score": 92.0},
        "created_by": None
    }
    
    ins_resp = db.table("questions").insert(q_payload).execute()
    new_id = ins_resp.data[0]["id"]
    
    new_q_ref = {
        "id": new_id,
        "selection_score": 100.0,
        "is_ai_replaced": True
    }
    
    for s in exam["sections"]:
        if s["section_id"] == body.section_id:
            for i, q_ref in enumerate(s["questions"]):
                if q_ref["id"] == body.question_id:
                    s["questions"][i] = new_q_ref
                    break
                    
    db.table("generated_exams").update({"sections": exam["sections"]}).eq("id", exam_id).execute()
    return {"status": "success", "new_ref": new_q_ref}

@router.get("/{exam_id}/export")
def export_exam(exam_id: str, format: str = Query("pdf", pattern="^(pdf|docx)$")):
    """Streams a clean PDF or Docx blob of the exam paper."""
    db = get_supabase()
    
    # Needs entire hydrated exam structure
    from app.routes.exams import get_exam
    exam_full = get_exam(exam_id)
    
    # Grab Blueprint for proper name (since it's not strictly attached to hydrated result top-level atm)
    bp_resp = db.table("exam_blueprints").select("name").eq("id", exam_full["blueprint_id"]).maybe_single().execute()
    bp_name = bp_resp.data["name"] if bp_resp.data else "Exam Paper"

    if format == "pdf":
        buffer = generate_exam_pdf(exam_full, bp_name)
        return StreamingResponse(
            buffer, 
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=\"{bp_name.replace(' ', '_')}.pdf\""}
        )
    elif format == "docx":
        buffer = generate_exam_docx(exam_full, bp_name)
        return StreamingResponse(
            buffer, 
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f"attachment; filename=\"{bp_name.replace(' ', '_')}.docx\""}
        )


class FeedbackReq(BaseModel):
    user_id: str
    rating: int  # 1 to 5
    issue_flag: str | None = None

@router.post("/{exam_id}/questions/{question_id}/feedback")
def submit_question_feedback(exam_id: str, question_id: str, body: FeedbackReq):
    """
    Submits feedback loop evaluation for a question.
    Automatically modifies the question's global quality_score heuristic to penalize it in future selections.
    """
    db = get_supabase()
    
    # Check bounds
    if not (1 <= body.rating <= 5):
        raise HTTPException(400, "Rating must be between 1 and 5.")
        
    try:
        # Upsert feedback
        db.table("question_feedback").insert({
            "question_id": question_id,
            "user_id": body.user_id,
            "rating": body.rating,
            "issue_flag": body.issue_flag
        }).execute()
        
        # Recalibrate question quality_score 
        q_resp = db.table("questions").select("quality_score").eq("id", question_id).maybe_single().execute()
        if q_resp.data:
            current_score = q_resp.data.get("quality_score", 100.0)
            
            modifier = 0.0
            if body.rating == 1: modifier = -30.0
            elif body.rating == 2: modifier = -15.0
            elif body.rating == 4: modifier = 5.0
            elif body.rating == 5: modifier = 15.0
            
            if body.issue_flag in ("ambiguous", "incorrect"):
                modifier -= 40.0 # Heavy mechanical penalty
                
            new_score = current_score + modifier
            db.table("questions").update({"quality_score": new_score}).eq("id", question_id).execute()

    except Exception as e:
        # Fails gracefully if uniqueness violated
        print(f"Feedback Insert Warning: {e}")
        pass
        
    return {"status": "success"}
