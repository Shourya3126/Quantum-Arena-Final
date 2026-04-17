"""
Subjects router.

GET    /api/subjects                         — list subjects for current org
POST   /api/subjects                         — create subject
GET    /api/subjects/{subject_id}            — get single subject
PATCH  /api/subjects/{subject_id}            — update subject name
DELETE /api/subjects/{subject_id}            — delete (cascades to topics)
GET    /api/subjects/{subject_id}/tree       — full Subject→Topic→Subtopic tree
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from app.db import get_supabase
from app.schemas.taxonomy import (
    SubjectCreate, SubjectOut, SubjectUpdate,
    SubjectNode, TopicNode, SubtopicNode,
)

router = APIRouter(prefix="/api/subjects", tags=["subjects"])


@router.get("", response_model=list[SubjectOut])
def list_subjects(organization_id: str = Query(..., description="Filter by org UUID")):
    db = get_supabase()
    resp = db.table("subjects").select("*").eq("organization_id", organization_id).execute()
    return resp.data or []


@router.post("", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
def create_subject(body: SubjectCreate):
    db = get_supabase()
    resp = db.table("subjects").insert(body.model_dump(mode="json")).execute()
    if not resp.data:
        raise HTTPException(500, "Failed to create subject")
    return resp.data[0]


@router.get("/{subject_id}", response_model=SubjectOut)
def get_subject(subject_id: str):
    db = get_supabase()
    resp = db.table("subjects").select("*").eq("id", subject_id).maybe_single().execute()
    if not resp.data:
        raise HTTPException(404, "Subject not found")
    return resp.data


@router.patch("/{subject_id}", response_model=SubjectOut)
def update_subject(subject_id: str, body: SubjectUpdate):
    payload = body.model_dump(exclude_none=True)
    if not payload:
        raise HTTPException(400, "Nothing to update")
    db = get_supabase()
    resp = db.table("subjects").update(payload).eq("id", subject_id).execute()
    if not resp.data:
        raise HTTPException(404, "Subject not found")
    return resp.data[0]


@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(subject_id: str):
    db = get_supabase()
    db.table("subjects").delete().eq("id", subject_id).execute()


@router.get("/{subject_id}/tree", response_model=SubjectNode)
def get_subject_tree(subject_id: str):
    """Return the full Subject → Topic → Subtopic hierarchy in one call."""
    db = get_supabase()

    subj = db.table("subjects").select("*").eq("id", subject_id).maybe_single().execute()
    if not subj.data:
        raise HTTPException(404, "Subject not found")

    topics_resp = db.table("topics").select("*").eq("subject_id", subject_id).execute()
    topic_rows = topics_resp.data or []

    topic_ids = [t["id"] for t in topic_rows]
    subtopic_map: dict[str, list] = {tid: [] for tid in topic_ids}

    if topic_ids:
        for tid in topic_ids:
            subs = db.table("subtopics").select("*").eq("topic_id", tid).execute()
            subtopic_map[tid] = subs.data or []

    topic_nodes = [
        TopicNode(
            id=t["id"],
            name=t["name"],
            weightage=t["weightage"],
            subtopics=[
                SubtopicNode(
                    id=s["id"],
                    name=s["name"],
                )
                for s in subtopic_map.get(t["id"], [])
            ],
        )
        for t in topic_rows
    ]

    return SubjectNode(id=subj.data["id"], name=subj.data["name"], topics=topic_nodes)
