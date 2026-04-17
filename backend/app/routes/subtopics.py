"""
Subtopics router.

GET    /api/subtopics                     — list subtopics (filter by topic_id)
POST   /api/subtopics                     — create subtopic
GET    /api/subtopics/{subtopic_id}       — get single subtopic
PATCH  /api/subtopics/{subtopic_id}       — update name
DELETE /api/subtopics/{subtopic_id}       — delete
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from app.db import get_supabase
from app.schemas.taxonomy import SubtopicCreate, SubtopicOut, SubtopicUpdate

router = APIRouter(prefix="/api/subtopics", tags=["subtopics"])


@router.get("", response_model=list[SubtopicOut])
def list_subtopics(topic_id: str = Query(..., description="Parent topic UUID")):
    db = get_supabase()
    resp = db.table("subtopics").select("*").eq("topic_id", topic_id).execute()
    return resp.data or []


@router.post("", response_model=SubtopicOut, status_code=status.HTTP_201_CREATED)
def create_subtopic(body: SubtopicCreate):
    db = get_supabase()
    payload = body.model_dump(mode="json")
    resp = db.table("subtopics").insert(payload).execute()
    if not resp.data:
        raise HTTPException(500, "Failed to create subtopic")
    return resp.data[0]


@router.get("/{subtopic_id}", response_model=SubtopicOut)
def get_subtopic(subtopic_id: str):
    db = get_supabase()
    resp = db.table("subtopics").select("*").eq("id", subtopic_id).maybe_single().execute()
    if not resp.data:
        raise HTTPException(404, "Subtopic not found")
    return resp.data


@router.patch("/{subtopic_id}", response_model=SubtopicOut)
def update_subtopic(subtopic_id: str, body: SubtopicUpdate):
    payload = body.model_dump(exclude_none=True)
    if not payload:
        raise HTTPException(400, "Nothing to update")
    db = get_supabase()
    resp = db.table("subtopics").update(payload).eq("id", subtopic_id).execute()
    if not resp.data:
        raise HTTPException(404, "Subtopic not found")
    return resp.data[0]


@router.delete("/{subtopic_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subtopic(subtopic_id: str):
    db = get_supabase()
    db.table("subtopics").delete().eq("id", subtopic_id).execute()
