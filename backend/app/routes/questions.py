"""
Questions router.

GET    /api/questions              — list with filters (topic_id, difficulty, bt_level, tag, q_type)
POST   /api/questions              — create question (with tag upsert)
GET    /api/questions/{q_id}       — get single question with tags
PATCH  /api/questions/{q_id}       — update question fields / tags
DELETE /api/questions/{q_id}       — delete question

Tag handling:
  - Tags are upserted into the `tags` table by name.
  - question_tags join rows are replaced on every tag update.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from app.db import get_supabase
from app.schemas.taxonomy import QuestionCreate, QuestionOut, QuestionUpdate, TagOut

router = APIRouter(prefix="/api/questions", tags=["questions"])


# ─────────────────────────────────────────────
# Tag helpers
# ─────────────────────────────────────────────

def _upsert_tags(db, tag_names: list[str]) -> list[dict]:
    """Ensure each tag name exists; return list of tag rows."""
    if not tag_names:
        return []
    results = []
    for name in tag_names:
        name = name.strip().lower()
        if not name:
            continue
        existing = db.table("tags").select("*").eq("name", name).maybe_single().execute()
        if existing.data:
            results.append(existing.data)
        else:
            created = db.table("tags").insert({"name": name}).execute()
            if created.data:
                results.append(created.data[0])
    return results


def _set_question_tags(db, question_id: str, tag_rows: list[dict]):
    """Replace all tag associations for a question."""
    db.table("question_tags").delete().eq("question_id", question_id).execute()
    if tag_rows:
        joins = [{"question_id": question_id, "tag_id": t["id"]} for t in tag_rows]
        db.table("question_tags").insert(joins).execute()


def _fetch_tags_for_question(db, question_id: str) -> list[TagOut]:
    resp = db.table("question_tags").select("tag_id, tags(id, name)").eq("question_id", question_id).execute()
    return [TagOut(id=row["tags"]["id"], name=row["tags"]["name"]) for row in (resp.data or [])]


def _row_to_out(row: dict, tags: list[TagOut]) -> QuestionOut:
    return QuestionOut(
        id=row["id"],
        subject_id=row["subject_id"],
        topic_id=row["topic_id"],
        subtopic_id=row.get("subtopic_id"),
        organization_id=row["organization_id"],
        created_by=row.get("created_by"),
        question_text=row["question_text"],
        question_type=row["question_type"],
        marks=row["marks"],
        difficulty=row["difficulty"],
        bt_level=row["bt_level"],
        times_asked=row.get("times_asked", 0),
        is_generated=row.get("is_generated", False),
        tags=tags,
    )


# ─────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────

@router.get("", response_model=list[QuestionOut])
def list_questions(
    organization_id: str = Query(...),
    topic_id: str | None = Query(None),
    subtopic_id: str | None = Query(None),
    difficulty: str | None = Query(None, pattern="^(easy|medium|hard)$"),
    bt_level: int | None = Query(None, ge=1, le=6),
    question_type: str | None = Query(None, pattern="^(mcq|subjective|numerical)$"),
    tag: str | None = Query(None, description="Filter by a single tag name"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    db = get_supabase()
    q = (
        db.table("questions")
        .select("*")
        .eq("organization_id", organization_id)
    )
    if topic_id:
        q = q.eq("topic_id", topic_id)
    if subtopic_id:
        q = q.eq("subtopic_id", subtopic_id)
    if difficulty:
        q = q.eq("difficulty", difficulty)
    if bt_level:
        q = q.eq("bt_level", bt_level)
    if question_type:
        q = q.eq("question_type", question_type)

    rows = q.range(offset, offset + limit - 1).execute().data or []

    # Tag filter: if requested, keep only rows whose question is in question_tags for that name
    if tag:
        tag_resp = db.table("tags").select("id").eq("name", tag.lower()).maybe_single().execute()
        if not tag_resp.data:
            return []
        tag_id = tag_resp.data["id"]
        tagged_qids = {
            r["question_id"]
            for r in (db.table("question_tags").select("question_id").eq("tag_id", tag_id).execute().data or [])
        }
        rows = [r for r in rows if r["id"] in tagged_qids]

    return [_row_to_out(row, _fetch_tags_for_question(db, row["id"])) for row in rows]


@router.post("", response_model=QuestionOut, status_code=status.HTTP_201_CREATED)
def create_question(body: QuestionCreate):
    db = get_supabase()
    payload = body.model_dump(mode="json", exclude={"tags"})
    payload["times_asked"] = 0
    payload["is_generated"] = False

    resp = db.table("questions").insert(payload).execute()
    if not resp.data:
        raise HTTPException(500, "Failed to create question")

    row = resp.data[0]
    tag_rows = _upsert_tags(db, body.tags)
    _set_question_tags(db, row["id"], tag_rows)
    tags = [TagOut(id=t["id"], name=t["name"]) for t in tag_rows]
    return _row_to_out(row, tags)


@router.get("/{question_id}", response_model=QuestionOut)
def get_question(question_id: str):
    db = get_supabase()
    resp = db.table("questions").select("*").eq("id", question_id).maybe_single().execute()
    if not resp.data:
        raise HTTPException(404, "Question not found")
    tags = _fetch_tags_for_question(db, question_id)
    return _row_to_out(resp.data, tags)


@router.patch("/{question_id}", response_model=QuestionOut)
def update_question(question_id: str, body: QuestionUpdate):
    db = get_supabase()

    # Check exists
    existing = db.table("questions").select("*").eq("id", question_id).maybe_single().execute()
    if not existing.data:
        raise HTTPException(404, "Question not found")

    payload = body.model_dump(exclude_none=True, exclude={"tags"})
    if payload:
        db.table("questions").update(payload).eq("id", question_id).execute()

    # Handle tag replacement
    if body.tags is not None:
        tag_rows = _upsert_tags(db, body.tags)
        _set_question_tags(db, question_id, tag_rows)

    # Fetch fresh row
    fresh = db.table("questions").select("*").eq("id", question_id).maybe_single().execute()
    tags = _fetch_tags_for_question(db, question_id)
    return _row_to_out(fresh.data, tags)


@router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(question_id: str):
    db = get_supabase()
    # question_tags cascade on delete via FK, so just delete parent
    db.table("questions").delete().eq("id", question_id).execute()
