"""
Stage 3 — Text Preprocessor.

Responsibility: Clean and normalise raw OCR/text output so that the NLP
Extraction stage works on a consistent, signal-rich string.

Operations applied (in order):
  1. Unicode normalisation (NFKC — collapses ligatures, homoglyphs)
  2. Remove non-printable / control characters (keep newlines and tabs)
  3. Fix common OCR artefacts (ligature splits, hyphenation, repeated chars)
  4. Collapse consecutive blank lines → single blank line
  5. Strip leading/trailing whitespace per line
  6. Normalise bullet / list markers to "•"
  7. Strip document-level leading/trailing whitespace

The function is stateless and pure — output is deterministic for the same input.

Testable independently:
    from app.engines.preprocessor import preprocess
    clean = preprocess(raw_ocr_text)
"""

from __future__ import annotations

import re
import unicodedata


# ---------------------------------------------------------------------------
# Compiled patterns (compiled once at import time for performance)
# ---------------------------------------------------------------------------

# Non-printable control characters, excluding \\n, \\r, \\t
_CTRL_CHARS = re.compile(r"[^\S\n\r\t]|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# Hyphenated line-breaks from PDF text extraction  → merge words
#   "thermo-\ndynamics" → "thermodynamics"
_HYPHEN_LINEBREAK = re.compile(r"-\n(\S)")

# Soft-hyphen character (U+00AD) used in some PDFs
_SOFT_HYPHEN = re.compile("\u00ad")

# Three or more consecutive blank lines → single blank line
_MULTI_BLANK = re.compile(r"\n{3,}")

# Common OCR ligature splits (fi, fl, ffi, ffl often become "f i", "f l", etc.)
_LIGATURE_SPLIT = re.compile(r"\b(f)\s+(i|l|fi|fl|f|b)\b")

# Bullet / list markers → unified bullet
_BULLET_MARKERS = re.compile(r"^[\s]*[•●◦▸▪▸\-\*]\s+", re.MULTILINE)

# Runs of repeated punctuation artefacts (e.g. "......." or "--------")
_REPEATED_PUNCT = re.compile(r"([.\-_=]{4,})")

# Multiple spaces within a line → single space
_MULTI_SPACE = re.compile(r"[^\S\n]{2,}")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def preprocess(raw_text: str) -> str:
    """
    Clean and normalise raw text from the OCR stage.

    Args:
        raw_text: Unprocessed string from Stage 2 (OCR Engine).

    Returns:
        Cleaned, normalised string ready for NLP extraction.
    """
    if not raw_text:
        return ""

    text = raw_text

    # 1. Unicode NFKC normalisation
    text = unicodedata.normalize("NFKC", text)

    # 2. Remove soft hyphens
    text = _SOFT_HYPHEN.sub("", text)

    # 3. Merge hyphenated line-breaks
    text = _HYPHEN_LINEBREAK.sub(r"\1", text)

    # 4. Remove control characters (keep \\n, \\r, \\t)
    text = _CTRL_CHARS.sub(" ", text)

    # 5. Fix common OCR ligature splits (e.g. "f i" → "fi")
    text = _LIGATURE_SPLIT.sub(r"\1\2", text)

    # 6. Collapse repeated separator artefacts ("------" → "—")
    text = _REPEATED_PUNCT.sub("—", text)

    # 7. Normalise bullet markers
    text = _BULLET_MARKERS.sub("• ", text)

    # 8. Collapse multiple spaces within a line
    text = _MULTI_SPACE.sub(" ", text)

    # 9. Strip trailing spaces from every line
    text = "\n".join(line.rstrip() for line in text.splitlines())

    # 10. Collapse 3+ consecutive blank lines → one blank line
    text = _MULTI_BLANK.sub("\n\n", text)

    # 11. Final strip
    return text.strip()
