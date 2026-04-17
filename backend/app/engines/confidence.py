"""
Stage 5 — Confidence Scoring.

Responsibility: Accept the raw per-field confidences from Stage 2 (OCR) and
Stage 4 (NLP Extraction) and produce:
  - A weighted overall_confidence score (0.0 – 1.0)
  - A FieldConfidenceReport with per-field scores and a human-readable flag

This stage has NO knowledge of file bytes, OCR internals, or NLP patterns.
It receives dicts of floats and returns a typed report.

Confidence levels (used in UI display):
  HIGH   ≥ 0.80  — auto-accept
  MEDIUM 0.50–0.79 — show warning, suggest review
  LOW    < 0.50  — prompt manual edit

Testable independently:
    from app.engines.confidence import score
    report = score(ocr_conf=0.95, nlp_confs={"topics": 0.85, ...})
    assert report.overall >= 0.80
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


# ---------------------------------------------------------------------------
# Field weights — how much each field contributes to the overall score.
# Adjust these to tune the system's sensitivity.
# ---------------------------------------------------------------------------

_FIELD_WEIGHTS: dict[str, float] = {
    "ocr_extraction":        2.0,  # base text quality is highest priority
    "topics":                2.0,  # topics drive everything downstream
    "question_distribution": 2.0,  # essential for blueprint generation
    "difficulty_distribution": 1.0,
    "constraints":           1.0,
    "total_marks":           1.0,
    "duration":              1.0,
}

_TOTAL_WEIGHT: float = sum(_FIELD_WEIGHTS.values())


class ConfidenceLevel(str, Enum):
    HIGH = "high"      # ≥ 0.80 — auto-accept
    MEDIUM = "medium"  # 0.50–0.79 — review suggested
    LOW = "low"        # < 0.50 — manual edit required


def _level(score: float) -> ConfidenceLevel:
    if score >= 0.80:
        return ConfidenceLevel.HIGH
    if score >= 0.50:
        return ConfidenceLevel.MEDIUM
    return ConfidenceLevel.LOW


@dataclass
class FieldScore:
    raw_confidence: float
    level: ConfidenceLevel
    weight: float


@dataclass
class ConfidenceReport:
    """Output of Stage 5 — consumed by the pipeline orchestrator."""
    overall: float
    overall_level: ConfidenceLevel
    fields: dict[str, FieldScore] = field(default_factory=dict)

    @property
    def needs_review(self) -> bool:
        """True if the overall score or any HIGH-weight field is below MEDIUM."""
        if self.overall_level == ConfidenceLevel.LOW:
            return True
        # Flag if any of the three highest-weight fields are LOW
        critical = {"ocr_extraction", "topics", "question_distribution"}
        return any(
            self.fields[f].level == ConfidenceLevel.LOW
            for f in critical
            if f in self.fields
        )

    def to_dict(self) -> dict[str, float]:
        """Flat dict suitable for storing in the DB `field_confidences` column."""
        return {k: v.raw_confidence for k, v in self.fields.items()}


def score(ocr_confidence: float, nlp_field_confidences: dict[str, float]) -> ConfidenceReport:
    """
    Stage 5 entrypoint — combine OCR and NLP raw confidences into a report.

    Args:
        ocr_confidence: Float (0-1) returned by the OCR Engine (Stage 2).
        nlp_field_confidences: Dict of field_name → float returned by
                                NLPResult.field_confidences (Stage 4).

    Returns:
        ConfidenceReport with overall score, level, and per-field breakdown.
    """
    all_confs: dict[str, float] = {"ocr_extraction": ocr_confidence, **nlp_field_confidences}

    fields: dict[str, FieldScore] = {}
    weighted_sum = 0.0

    for field_name, weight in _FIELD_WEIGHTS.items():
        raw = all_confs.get(field_name, 0.0)
        fs = FieldScore(raw_confidence=raw, level=_level(raw), weight=weight)
        fields[field_name] = fs
        weighted_sum += raw * weight

    overall = round(weighted_sum / _TOTAL_WEIGHT, 3)

    return ConfidenceReport(
        overall=overall,
        overall_level=_level(overall),
        fields=fields,
    )
