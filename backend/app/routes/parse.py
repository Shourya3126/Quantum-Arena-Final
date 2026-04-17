"""
Parse router — handles document upload, retrieval, manual editing, and confirmation.

POST   /api/parse/upload          — upload PDF or text file, run OCR+NLP, store result
GET    /api/parse/{doc_id}         — retrieve parsed document with extracted_data
PATCH  /api/parse/{doc_id}         — manual override of any extracted field
POST   /api/parse/{doc_id}/confirm — mark document as reviewed/confirmed
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.db import get_supabase
from app.engines import pipeline  # Stage orchestrator
from app.engines.pipeline import PipelineError
from app.schemas.parse import ParsedDocumentOut, ParsedDocumentPatch

router = APIRouter(prefix="/api/parse", tags=["parse"])

ALLOWED_TYPES = {"application/pdf", "text/plain", "application/octet-stream"}
MAX_FILE_SIZE_MB = 20


# ---------------------------------------------------------------------------
# Upload & parse
# ---------------------------------------------------------------------------

@router.post("/upload", response_model=ParsedDocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_and_parse(
    file: Annotated[UploadFile, File(description="PDF or plain-text exam pattern")],
    organization_id: Annotated[str, Form(description="UUID of the organization")],
    uploaded_by: Annotated[str, Form(description="UUID of the uploading user")],
):
    """
    Upload a PDF or text file.  Runs OCR (scanned PDFs) + NLP extraction,
    assigns confidence scores, and stores the result in `parsed_documents`.
    """
    # --- Run pipeline (Stages 1-5) ---
    content = await file.read()
    try:
        result = pipeline.run(
            content=content,
            file_type="pdf" if (file.content_type == "application/pdf" or
                                (file.filename or "").lower().endswith(".pdf")) else "text",
            file_name=file.filename or "upload",
            content_type=file.content_type,
        )
    except PipelineError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(500, f"Unexpected error: {exc}") from exc

    file_type = "pdf" if (file.filename or "").lower().endswith(".pdf") else "text"

    # --- Persist to Supabase ---
    db = get_supabase()
    row = {
        "id": str(uuid.uuid4()),
        "organization_id": organization_id,
        "uploaded_by": uploaded_by,
        "file_name": file.filename or "upload",
        "file_type": file_type,
        "raw_text": result.raw_text[:50_000],  # cap stored raw text
        "extracted_data": result.to_dict(),
        "confidence_score": result.overall_confidence,
        "field_confidences": result.field_confidences,
        "status": "parsed",
    }
    resp = db.table("parsed_documents").insert(row).execute()
    if not resp.data:
        raise HTTPException(500, "Failed to store parsed document")

    stored = resp.data[0]
    return _row_to_out(stored)


# ---------------------------------------------------------------------------
# Retrieve
# ---------------------------------------------------------------------------

@router.get("/{doc_id}", response_model=ParsedDocumentOut)
async def get_parsed_document(doc_id: str):
    db = get_supabase()
    resp = db.table("parsed_documents").select("*").eq("id", doc_id).maybe_single().execute()
    if not resp.data:
        raise HTTPException(404, "Document not found")
    return _row_to_out(resp.data)


# ---------------------------------------------------------------------------
# Manual edit (fallback when confidence is low)
# ---------------------------------------------------------------------------

@router.patch("/{doc_id}", response_model=ParsedDocumentOut)
async def patch_parsed_document(doc_id: str, patch: ParsedDocumentPatch):
    """
    User manually corrects any extracted field.
    Patched fields get their confidence bumped to 1.0 (human-confirmed).
    """
    db = get_supabase()
    resp = db.table("parsed_documents").select("*").eq("id", doc_id).maybe_single().execute()
    if not resp.data:
        raise HTTPException(404, "Document not found")

    current = resp.data
    extracted: dict = current["extracted_data"]
    field_confs: dict = current.get("field_confidences", {})

    patch_dict = patch.model_dump(exclude_none=True)

    if "topics" in patch_dict:
        extracted["topics"] = [
            {**t, "confidence": 1.0} for t in patch_dict["topics"]
        ]
        field_confs["topics"] = 1.0

    if "question_distribution" in patch_dict:
        extracted["question_distribution"] = [
            {**q, "confidence": 1.0} for q in patch_dict["question_distribution"]
        ]
        field_confs["question_distribution"] = 1.0

    if "difficulty_distribution" in patch_dict:
        extracted["difficulty_distribution"] = {
            **extracted.get("difficulty_distribution", {}),
            **patch_dict["difficulty_distribution"],
            "confidence": 1.0,
        }
        field_confs["difficulty_distribution"] = 1.0

    if "constraints" in patch_dict:
        extracted["constraints"] = {
            **extracted.get("constraints", {}),
            **patch_dict["constraints"],
            "confidence": 1.0,
        }
        field_confs["constraints"] = 1.0

    if "total_marks" in patch_dict:
        extracted["total_marks"] = patch_dict["total_marks"]
        field_confs["total_marks"] = 1.0

    if "duration_minutes" in patch_dict:
        extracted["duration_minutes"] = patch_dict["duration_minutes"]
        field_confs["duration"] = 1.0

    # Recalculate overall confidence
    weights = {"ocr_extraction": 2, "topics": 2, "question_distribution": 2,
               "difficulty_distribution": 1, "constraints": 1, "total_marks": 1, "duration": 1}
    ws = sum(field_confs.get(k, 0) * w for k, w in weights.items())
    wt = sum(weights.values())
    new_confidence = round(ws / wt, 3)

    update_payload = {
        "extracted_data": extracted,
        "field_confidences": field_confs,
        "confidence_score": new_confidence,
    }
    upd = db.table("parsed_documents").update(update_payload).eq("id", doc_id).execute()
    return _row_to_out(upd.data[0])


# ---------------------------------------------------------------------------
# Confirm / lock
# ---------------------------------------------------------------------------

@router.post("/{doc_id}/confirm", response_model=ParsedDocumentOut)
async def confirm_parsed_document(doc_id: str, reviewed_by: str):
    """Mark a document as reviewed. Locks it for blueprint generation."""
    db = get_supabase()
    resp = db.table("parsed_documents").select("*").eq("id", doc_id).maybe_single().execute()
    if not resp.data:
        raise HTTPException(404, "Document not found")

    from datetime import datetime, timezone
    upd = db.table("parsed_documents").update({
        "status": "reviewed",
        "reviewed_by": reviewed_by,
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", doc_id).execute()
    return _row_to_out(upd.data[0])


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _row_to_out(row: dict) -> ParsedDocumentOut:
    from app.schemas.parse import (
        ExtractedDataOut, TopicOut, QuestionDistributionOut,
        DifficultyDistributionOut, ConstraintsOut,
    )
    ed = row["extracted_data"]
    return ParsedDocumentOut(
        id=row["id"],
        file_name=row["file_name"],
        file_type=row["file_type"],
        status=row["status"],
        confidence_score=row["confidence_score"],
        field_confidences=row.get("field_confidences", {}),
        extracted_data=ExtractedDataOut(
            topics=[TopicOut(**t) for t in ed.get("topics", [])],
            question_distribution=[QuestionDistributionOut(**q) for q in ed.get("question_distribution", [])],
            difficulty_distribution=DifficultyDistributionOut(**ed.get("difficulty_distribution", {"easy": 0.33, "medium": 0.34, "hard": 0.33, "confidence": 0})),
            constraints=ConstraintsOut(**ed.get("constraints", {"must_include": [], "must_exclude": [], "confidence": 0})),
            total_marks=ed.get("total_marks"),
            duration_minutes=ed.get("duration_minutes"),
        ),
    )
