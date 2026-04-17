"""
Tests for Stage 1 — Loader.

Run with: pytest backend/tests/test_loader.py -v
"""

import pytest
from app.engines.loader import (
    FileType,
    LoadedDocument,
    LoaderError,
    detect_file_type,
    load_document,
)


class TestDetectFileType:
    def test_pdf_extension_wins(self):
        assert detect_file_type("exam.pdf", "application/octet-stream") == FileType.PDF

    def test_pdf_mimetype(self):
        assert detect_file_type("file", "application/pdf") == FileType.PDF

    def test_txt_extension(self):
        assert detect_file_type("syllabus.txt", None) == FileType.TEXT

    def test_text_mimetype(self):
        assert detect_file_type("data", "text/plain") == FileType.TEXT

    def test_unknown_defaults_to_text(self):
        assert detect_file_type("unknown_file", None) == FileType.TEXT


class TestLoadDocument:
    def test_valid_text_upload(self):
        content = b"Hello exam pattern"
        doc = load_document(content, "text", "pattern.txt")
        assert isinstance(doc, LoadedDocument)
        assert doc.file_type == FileType.TEXT
        assert doc.size_bytes == len(content)

    def test_valid_pdf_hint(self):
        content = b"%PDF-1.4 fake pdf content"
        doc = load_document(content, "pdf", "exam.pdf")
        assert doc.file_type == FileType.PDF

    def test_empty_content_raises(self):
        with pytest.raises(LoaderError, match="empty"):
            load_document(b"", "text")

    def test_oversized_content_raises(self):
        big = b"x" * (21 * 1024 * 1024)  # 21 MB
        with pytest.raises(LoaderError, match="exceeds"):
            load_document(big, "text")

    def test_unknown_type_hint_falls_back_to_sniff(self):
        content = b"some text"
        doc = load_document(content, "unknown_type", "file.txt")
        assert doc.file_type == FileType.TEXT
