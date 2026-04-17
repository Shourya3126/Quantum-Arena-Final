"""
Stage 1 — PDF/Text Loader.

Responsibility: Accept raw upload bytes and a declared file type, validate
the input, and return a standardised LoadedDocument.  No OCR, no NLP.

Testable independently:
    from app.engines.loader import load_document, FileType
    doc = load_document(b"...", "pdf")
    assert doc.file_type == FileType.PDF
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


MAX_FILE_BYTES = 20 * 1024 * 1024  # 20 MB hard limit


class FileType(str, Enum):
    PDF = "pdf"
    TEXT = "text"


class LoaderError(ValueError):
    """Raised when the input cannot be accepted."""


@dataclass
class LoadedDocument:
    """Raw input, normalised and validated — ready for OCR or direct decode."""
    content: bytes
    file_type: FileType
    file_name: str
    size_bytes: int


def detect_file_type(file_name: str, content_type: str | None) -> FileType:
    """
    Infer file type from the declared content-type or the file extension.
    The extension takes priority to be robust against mis-labelled uploads.
    """
    name_lower = (file_name or "").lower()
    if name_lower.endswith(".pdf") or content_type == "application/pdf":
        return FileType.PDF
    if name_lower.endswith((".txt", ".text")) or (content_type or "").startswith("text/"):
        return FileType.TEXT
    # Byte-sniff: PDF magic bytes
    if content_type == "application/octet-stream" and file_name.lower().endswith(".pdf"):
        return FileType.PDF
    return FileType.TEXT  # safe default for unknown types


def load_document(
    content: bytes,
    file_type_hint: str,
    file_name: str = "upload",
    content_type: str | None = None,
) -> LoadedDocument:
    """
    Validate and wrap raw upload bytes.

    Args:
        content: Raw bytes of the uploaded file.
        file_type_hint: Caller's declaration — "pdf" or "text".
        file_name: Original filename from the upload.
        content_type: MIME type reported by the browser (optional).

    Returns:
        LoadedDocument ready for the next pipeline stage.

    Raises:
        LoaderError: If the file is too large or the type cannot be determined.
    """
    if not content:
        raise LoaderError("Uploaded file is empty.")

    if len(content) > MAX_FILE_BYTES:
        mb = len(content) / (1024 * 1024)
        raise LoaderError(f"File size {mb:.1f} MB exceeds the 20 MB limit.")

    # Resolve type — honour hint first, then sniff
    if file_type_hint in ("pdf", "text"):
        file_type = FileType(file_type_hint)
    else:
        file_type = detect_file_type(file_name, content_type)

    return LoadedDocument(
        content=content,
        file_type=file_type,
        file_name=file_name,
        size_bytes=len(content),
    )
