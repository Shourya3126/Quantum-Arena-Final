"""
Blueprint Builder Engine.

Generates a deterministic blueprint structure from a mapped ParsedDocument or defaults.
Returns the raw dictionaries ready for insertion into supabase.
"""
from __future__ import annotations

import uuid
from typing import Any

from app.db import get_supabase
from app.schemas.blueprint import (
    BlueprintData,
    ConstraintRule,
    DifficultyDistribution,
    SectionConfig,
    SubtopicPriorityRule,
)


def _build_default_sections() -> list[SectionConfig]:
    """Fallback sections if no parsing data exists."""
    return [
        SectionConfig(
            id="sec_a",
            name="Section A",
            description="Multiple Choice Questions",
            question_type="mcq",
            count=10,
            marks_each=1,
            attempt_count=10,
        ),
        SectionConfig(
            id="sec_b",
            name="Section B",
            description="Subjective Questions",
            question_type="subjective",
            count=5,
            marks_each=5,
            attempt_count=5,
        ),
    ]


def _map_parsed_sections(q_dist: list[dict]) -> list[SectionConfig]:
    """Map the parsed QuestionDistribution into SectionConfig."""
    if not q_dist:
        return _build_default_sections()

    sections = []
    # e.g., mapping {question_type: "mcq", count: 20, marks_each: 1} -> SectionConfig
    for idx, dist in enumerate(q_dist):
        letter = chr(65 + idx)
        qt = dist.get("question_type", "mixed")
        
        # Enforce SectionConfig literal types
        if qt not in ("mcq", "subjective", "numerical", "mixed"):
            qt = "mixed"

        count = max(dist.get("count") or 5, 1) # Guard against 0
        marks_each = max(dist.get("marks_each") or 1, 1)
        
        sections.append(
            SectionConfig(
                id=f"sec_{letter.lower()}",
                name=f"Section {letter}",
                description=f"{qt.capitalize()} questions",
                question_type=qt,  # type: ignore
                count=count,
                marks_each=marks_each,
                attempt_count=count,
            )
        )
    return sections


def _map_parsed_constraints(
    parsed_constraints: dict, 
    subject_topics: list[dict],
    subject_subtopics: list[dict]
) -> list[ConstraintRule]:
    """Map parsed must_include/exclude strings to structural ConstraintRules."""
    rules = []
    
    # helper: find best matching topic or subtopic id by name
    def _find_target(target_name: str) -> tuple[str, uuid.UUID] | None:
        target_name_lower = target_name.lower()
        # Check subtopics first for specificity
        for st in subject_subtopics:
            if target_name_lower in st["name"].lower():
                return ("subtopic", uuid.UUID(st["id"]))
        # Fallback to topics
        for t in subject_topics:
            if target_name_lower in t["name"].lower():
                return ("topic", uuid.UUID(t["id"]))
        return None

    # Must Include
    for inc in parsed_constraints.get("must_include", []):
        match = _find_target(inc)
        if match:
            rules.append(
                ConstraintRule(
                    constraint_type="must_include",
                    target_type=match[0], # type: ignore
                    target_id=match[1],
                    reason=f"Parsed from document: {inc}"
                )
            )
            
    # Must Exclude
    for exc in parsed_constraints.get("must_exclude", []):
        match = _find_target(exc)
        if match:
            rules.append(
                ConstraintRule(
                    constraint_type="must_exclude",
                    target_type=match[0], # type: ignore
                    target_id=match[1],
                    reason=f"Parsed from document: {exc}"
                )
            )

    return rules


def generate_blueprint(
    organization_id: str,
    subject_id: str,
    user_id: str,
    parsed_doc: dict | None = None,
    name: str | None = None
) -> dict[str, Any]:
    """
    Core algorithm to generate a determinastic draft blueprint.
    Returns a dictionary with raw data to be persisted to Supabase tables.
    """
    db = get_supabase()

    # Fetch available taxonomy for this subject, explicitly ordered for determinism
    topics = db.table("topics").select("*").eq("subject_id", subject_id).order("name").execute().data or []
    topic_ids = [t["id"] for t in topics]
    
    subtopics = []
    if topic_ids:
        subtopics = db.table("subtopics").select("*").in_("topic_id", topic_ids).order("name").execute().data or []

    # 1. Base Blueprint attributes
    bp_name = name or "New Exam Blueprint"
    diff_dist = DifficultyDistribution(easy=0.33, medium=0.34, hard=0.33)
    sections = _build_default_sections()
    constraints: list[ConstraintRule] = []

    # Overlay parsed doc intelligence if available
    if parsed_doc:
        extracted = parsed_doc.get("extracted_data", {})
        
        # Override Name based on subject and doc
        bp_name = name or f"Generated: {parsed_doc.get('file_name', 'Pattern')}"
        
        # Override Difficulty
        pd_diff = extracted.get("difficulty_distribution")
        if pd_diff:
            diff_dist = DifficultyDistribution(
                easy=pd_diff.get("easy", 0.33),
                medium=pd_diff.get("medium", 0.34),
                hard=pd_diff.get("hard", 0.33),
            )
            
        # Override Sections
        q_dist = extracted.get("question_distribution")
        if q_dist:
            sections = _map_parsed_sections(q_dist)
            
        # Override Constraints
        pd_constraints = extracted.get("constraints")
        if pd_constraints:
            constraints = _map_parsed_constraints(pd_constraints, topics, subtopics)

    # 2. Compute Totals
    total_q = sum(sec.count for sec in sections)
    total_m = sum(sec.count * (sec.marks_each or 1) for sec in sections)

    blueprint_data = BlueprintData(sections=sections)

    # 3. Structural Priorities (Create 1 default priority for every subtopic in the subject)
    priorities = []
    for idx, st in enumerate(subtopics):
        priorities.append(
            SubtopicPriorityRule(
                subtopic_id=uuid.UUID(st["id"]),
                topic_id=uuid.UUID(st["topic_id"]),
                priority_weight=1.0,
                sort_order=idx,
                min_questions=0,
                max_questions=None,
            )
        )

    return {
        "blueprint": {
            "organization_id": organization_id,
            "subject_id": subject_id,
            "created_by": user_id,
            "source_document_id": parsed_doc["id"] if parsed_doc else None,
            "name": bp_name,
            "blueprint_data": blueprint_data.model_dump(mode="json"),
            "total_marks": total_m,
            "total_questions": total_q,
            "difficulty_distribution": diff_dist.model_dump(mode="json"),
            "status": "draft",
            "version": 1,
        },
        "priorities": [p.model_dump(mode="json", exclude={"id", "blueprint_id"}) for p in priorities],
        "constraints": [c.model_dump(mode="json", exclude={"id", "blueprint_id"}) for c in constraints]
    }
