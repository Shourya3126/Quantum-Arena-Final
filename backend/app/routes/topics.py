"""
Topics router.

GET    /api/topics                — list topics (filter by subject_id)
POST   /api/topics                — create topic
GET    /api/topics/{topic_id}     — get single topic
PATCH  /api/topics/{topic_id}     — update name / weightage
DELETE /api/topics/{topic_id}     — delete (cascades to subtopics)
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from app.db import get_supabase
from app.schemas.taxonomy import TopicCreate, TopicOut, TopicUpdate

router = APIRouter(prefix="/api/topics", tags=["topics"])


@router.get("", response_model=list[TopicOut])
def list_topics(subject_id: str = Query(..., description="Parent subject UUID")):
    db = get_supabase()
    resp = db.table("topics").select("*").eq("subject_id", subject_id).execute()
    return resp.data or []


@router.post("", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(body: TopicCreate):
    db = get_supabase()
    resp = db.table("topics").insert(body.model_dump(mode="json")).execute()
    if not resp.data:
        raise HTTPException(500, "Failed to create topic")
    return resp.data[0]


@router.get("/{topic_id}", response_model=TopicOut)
def get_topic(topic_id: str):
    db = get_supabase()
    resp = db.table("topics").select("*").eq("id", topic_id).maybe_single().execute()
    if not resp.data:
        raise HTTPException(404, "Topic not found")
    return resp.data


@router.patch("/{topic_id}", response_model=TopicOut)
def update_topic(topic_id: str, body: TopicUpdate):
    payload = body.model_dump(exclude_none=True)
    if not payload:
        raise HTTPException(400, "Nothing to update")
    db = get_supabase()
    resp = db.table("topics").update(payload).eq("id", topic_id).execute()
    if not resp.data:
        raise HTTPException(404, "Topic not found")
    return resp.data[0]


@router.delete("/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_topic(topic_id: str):
    db = get_supabase()
    db.table("topics").delete().eq("id", topic_id).execute()
