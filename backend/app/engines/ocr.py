"""
Stage 2 — OCR Engine.

Responsibility: Given a LoadedDocument, extract raw text from its bytes.
Returns (raw_text: str, ocr_confidence: float).

Strategy:
  - Text files: decode directly → confidence 1.0
  - PDF:
      1. Native text extraction via PyMuPDF (digital PDFs) → confidence 0.95
      2. Per-page image render + Tesseract OCR (scanned PDFs) → confidence 0.65
      Pages that have sufficient native text skip OCR; mixed docs get a blended
      confidence weighted by the fraction of pages that required OCR.

Testable independently:
    from app.engines.ocr import extract_raw_text
    from app.engines.loader import LoadedDocument, FileType
    text, conf = extract_raw_text(LoadedDocument(pdf_bytes, FileType.PDF, "f.pdf", len(pdf_bytes)))
"""

from __future__ import annotations

import io

import fitz  # PyMuPDF
import pytesseract
from PIL import Image

from app.engines.loader import FileType, LoadedDocument

# Threshold: pages with fewer than this many characters trigger OCR
_NATIVE_TEXT_MIN_CHARS = 50

# Render resolution multiplier for Tesseract (higher = better quality, slower)
_OCR_ZOOM = 2.0

# Tesseract page segmentation mode — "assume a single uniform block of text"
_TESSERACT_CONFIG = "--psm 6"


class OCRError(RuntimeError):
    """Raised when text cannot be extracted from the document."""


def _extract_pdf(content: bytes) -> tuple[str, float]:
    """
    Extract text from PDF bytes.

    Returns:
        (full_text, ocr_confidence) where ocr_confidence is weighted by the
        fraction of pages that used native vs. OCR extraction.
    """
    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise OCRError(f"Could not open PDF: {exc}") from exc

    pages_text: list[str] = []
    native_pages = 0
    ocr_pages = 0

    for page in doc:
        native = page.get_text("text").strip()

        if len(native) >= _NATIVE_TEXT_MIN_CHARS:
            pages_text.append(native)
            native_pages += 1
        else:
            # Render at high resolution for better OCR accuracy
            mat = fitz.Matrix(_OCR_ZOOM, _OCR_ZOOM)
            pix = page.get_pixmap(matrix=mat)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            try:
                ocr_text = pytesseract.image_to_string(img, config=_TESSERACT_CONFIG)
            except Exception as exc:
                raise OCRError(f"Tesseract failed on page {page.number + 1}: {exc}") from exc
            pages_text.append(ocr_text)
            ocr_pages += 1

    doc.close()

    full_text = "\n\n".join(pages_text)
    total_pages = native_pages + ocr_pages

    if total_pages == 0:
        return "", 0.0

    # Confidence: native pages contribute 0.95, OCR pages contribute 0.65
    confidence = round(
        (native_pages * 0.95 + ocr_pages * 0.65) / total_pages, 3
    )
    return full_text, confidence


def _extract_text(content: bytes) -> tuple[str, float]:
    """Decode plain-text bytes. Confidence is always 1.0."""
    text = content.decode("utf-8", errors="replace")
    return text, 1.0


def extract_raw_text(doc: LoadedDocument) -> tuple[str, float]:
    """
    Stage 2 entrypoint — dispatch to PDF or text extractor.

    Args:
        doc: Validated LoadedDocument from Stage 1.

    Returns:
        (raw_text, ocr_confidence) — raw_text is unprocessed output
        directly from the file or OCR engine.

    Raises:
        OCRError: If PDF cannot be opened or Tesseract fails.
    """
    if doc.file_type == FileType.PDF:
        return _extract_pdf(doc.content)
    return _extract_text(doc.content)
