"""
Exam Blueprints Router.

Manages blueprint generation, retrieval, and full editor saves.
"""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status

from app.db import get_supabase
from app.engines.blueprint_builder import generate_blueprint
from app.schemas.blueprint import (
    BlueprintFullOut,
    BlueprintGenerateReq,
    BlueprintOut,
    BlueprintUpdateReq,
)

router = APIRouter(prefix="/api/blueprints", tags=["blueprints"])


# ---------------------------------------------------------
# Generation
# ---------------------------------------------------------
@router.post("/generate", response_model=BlueprintOut, status_code=status.HTTP_201_CREATED)
def generate_draft_blueprint(
    body: BlueprintGenerateReq,
    organization_id: str = Query(..., description="Organization UUID"),
    user_id: str = Query(..., description="User UUID"),
):
    """
    Generate a new blueprint skeleton.
    If source_document_id is provided, intelligence is mapped into sections/constraints.
    """
    db = get_supabase()
    parsed_doc = None

    if body.source_document_id:
        doc_resp = db.table("parsed_documents").select("*").eq("id", str(body.source_document_id)).maybe_single().execute()
        if doc_resp.data:
            parsed_doc = doc_resp.data

    # Generate payload
    raw_ds = generate_blueprint(
        organization_id=organization_id,
        subject_id=str(body.subject_id),
        user_id=user_id,
        parsed_doc=parsed_doc,
        name=body.name
    )

    # Persist Transaction Simulation
    bp_insert = db.table("exam_blueprints").insert(raw_ds["blueprint"]).execute()
    if not bp_insert.data:
        raise HTTPException(500, "Failed to create blueprint root")
    
    bp_row = bp_insert.data[0]
    bp_id = bp_row["id"]

    if raw_ds["priorities"]:
        priorities = [{"blueprint_id": bp_id, **p} for p in raw_ds["priorities"]]
        db.table("subtopic_priorities").insert(priorities).execute()

    if raw_ds["constraints"]:
        constraints = [{"blueprint_id": bp_id, **c} for c in raw_ds["constraints"]]
        db.table("blueprint_constraints").insert(constraints).execute()

    return bp_row


# ---------------------------------------------------------
# Retrieval
# ---------------------------------------------------------
@router.get("/{blueprint_id}", response_model=BlueprintFullOut)
def get_blueprint(blueprint_id: str):
    """Retrieve full hydrated blueprint with relations."""
    db = get_supabase()
    
    bp_resp = db.table("exam_blueprints").select("*").eq("id", blueprint_id).maybe_single().execute()
    if not bp_resp.data:
        raise HTTPException(404, "Blueprint not found")
        
    p_resp = db.table("subtopic_priorities").select("*").eq("blueprint_id", blueprint_id).order("sort_order").execute()
    c_resp = db.table("blueprint_constraints").select("*").eq("blueprint_id", blueprint_id).execute()

    return {
        **bp_resp.data,
        "difficulty_distribution": bp_resp.data.get("difficulty_distribution") or {"easy": 0.33, "medium": 0.34, "hard": 0.33},
        "priorities": p_resp.data or [],
        "constraints": c_resp.data or []
    }


# ---------------------------------------------------------
# Update
# ---------------------------------------------------------
@router.put("/{blueprint_id}/editor", response_model=BlueprintOut)
def update_blueprint_editor(blueprint_id: str, body: BlueprintUpdateReq):
    """
    Save the editor state: standard configurations, priorities, and constraints.
    Replaces existing priorities and constraints to handle bulk UI updates easily.
    """
    db = get_supabase()
    
    # Check exists
    bp = db.table("exam_blueprints").select("id").eq("id", blueprint_id).maybe_single().execute()
    if not bp.data:
        raise HTTPException(404, "Blueprint not found")

    # Update root blueprint
    bp_payload = {}
    if body.name is not None: bp_payload["name"] = body.name
    if body.status is not None: bp_payload["status"] = body.status
    if body.total_marks is not None: bp_payload["total_marks"] = body.total_marks
    if body.total_questions is not None: bp_payload["total_questions"] = body.total_questions
    if body.blueprint_data is not None: bp_payload["blueprint_data"] = body.blueprint_data.model_dump(mode="json")
    if body.difficulty_distribution is not None: bp_payload["difficulty_distribution"] = body.difficulty_distribution.model_dump(mode="json")

    if bp_payload:
        db.table("exam_blueprints").update(bp_payload).eq("id", blueprint_id).execute()

    # Bulk replace priorities
    if body.priorities is not None:
        db.table("subtopic_priorities").delete().eq("blueprint_id", blueprint_id).execute()
        if body.priorities:
            p_payload = [
                {**p.model_dump(mode="json", exclude={"id", "blueprint_id"}), "blueprint_id": blueprint_id}
                for p in body.priorities
            ]
            db.table("subtopic_priorities").insert(p_payload).execute()

    # Bulk replace constraints
    if body.constraints is not None:
        db.table("blueprint_constraints").delete().eq("blueprint_id", blueprint_id).execute()
        if body.constraints:
            c_payload = [
                {**c.model_dump(mode="json", exclude={"id", "blueprint_id"}), "blueprint_id": blueprint_id}
                for c in body.constraints
            ]
            db.table("blueprint_constraints").insert(c_payload).execute()

    # Return refreshed root
    fresh = db.table("exam_blueprints").select("*").eq("id", blueprint_id).maybe_single().execute()
    return fresh.data
