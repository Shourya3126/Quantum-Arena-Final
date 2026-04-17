"""
Pipeline Orchestrator.

Wires the five independent stages into a single public call:

  Stage 1 — Loader        (app.engines.loader)
  Stage 2 — OCR Engine    (app.engines.ocr)
  Stage 3 — Preprocessor  (app.engines.preprocessor)
  Stage 4 — NLP Extractor (app.engines.nlp_extractor)
  Stage 5 — Confidence    (app.engines.confidence)

This module has NO domain logic of its own — it only coordinates.
Each stage can be imported and tested in isolation.

Usage:
    from app.engines.pipeline import run
    result = run(pdf_bytes, file_type="pdf", file_name="exam.pdf")
"""

from __future__ import annotations

from app.engines.confidence import score as compute_confidence
from app.engines.loader import LoaderError, load_document
from app.engines.models import ParseResult
from app.engines.nlp_extractor import extract as nlp_extract
from app.engines.ocr import OCRError, extract_raw_text
from app.engines.preprocessor import preprocess


class PipelineError(RuntimeError):
    """Raised when any pipeline stage fails unrecoverably."""


def run(
    content: bytes,
    file_type: str,
    file_name: str = "upload",
    content_type: str | None = None,
) -> ParseResult:
    """
    Execute the full parsing pipeline end-to-end.

    Args:
        content:      Raw file bytes from the HTTP upload.
        file_type:    Caller's declared type — "pdf" or "text".
        file_name:    Original filename (used for type detection fallback).
        content_type: MIME type from the HTTP Content-Type header (optional).

    Returns:
        ParseResult containing all structured fields, raw text, cleaned text,
        overall confidence, and per-field confidence breakdown.

    Raises:
        PipelineError: Wraps LoaderError or OCRError with a user-friendly message.
    """

    # ------------------------------------------------------------------
    # Stage 1 — Load & Validate
    # ------------------------------------------------------------------
    try:
        loaded_doc = load_document(
            content=content,
            file_type_hint=file_type,
            file_name=file_name,
            content_type=content_type,
        )
    except LoaderError as exc:
        raise PipelineError(f"Input validation failed: {exc}") from exc

    # ------------------------------------------------------------------
    # Stage 2 — OCR / Text Extraction
    # ------------------------------------------------------------------
    try:
        raw_text, ocr_confidence = extract_raw_text(loaded_doc)
    except OCRError as exc:
        raise PipelineError(f"Text extraction failed: {exc}") from exc

    if not raw_text.strip():
        raise PipelineError("No text could be extracted from the uploaded file.")

    # ------------------------------------------------------------------
    # Stage 3 — Preprocessing
    # ------------------------------------------------------------------
    clean_text = preprocess(raw_text)

    # ------------------------------------------------------------------
    # Stage 4 — NLP Extraction
    # ------------------------------------------------------------------
    nlp_result = nlp_extract(clean_text)

    # ------------------------------------------------------------------
    # Stage 5 — Confidence Scoring
    # ------------------------------------------------------------------
    conf_report = compute_confidence(
        ocr_confidence=ocr_confidence,
        nlp_field_confidences=nlp_result.field_confidences,
    )

    # ------------------------------------------------------------------
    # Assemble final ParseResult
    # ------------------------------------------------------------------
    return ParseResult(
        raw_text=raw_text,
        clean_text=clean_text,
        topics=nlp_result.topics,
        question_distribution=nlp_result.question_distribution,
        difficulty_distribution=nlp_result.difficulty_distribution,
        constraints=nlp_result.constraints,
        total_marks=nlp_result.total_marks,
        duration_minutes=nlp_result.duration_minutes,
        overall_confidence=conf_report.overall,
        field_confidences=conf_report.to_dict(),
    )
