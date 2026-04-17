"""
Tests for Stage 5 — Confidence Scoring.

Purely numeric — no I/O, no models.
Run with: pytest backend/tests/test_confidence.py -v
"""

import pytest
from app.engines.confidence import (
    ConfidenceLevel,
    ConfidenceReport,
    score,
)


class TestConfidenceLevels:
    def test_high_confidence(self):
        report = score(
            ocr_confidence=0.95,
            nlp_field_confidences={
                "topics": 0.85,
                "question_distribution": 0.82,
                "difficulty_distribution": 0.75,
                "constraints": 0.80,
                "total_marks": 0.90,
                "duration": 0.88,
            },
        )
        assert report.overall_level == ConfidenceLevel.HIGH
        assert report.overall >= 0.80

    def test_medium_confidence(self):
        report = score(
            ocr_confidence=0.65,
            nlp_field_confidences={
                "topics": 0.50,
                "question_distribution": 0.50,
                "difficulty_distribution": 0.0,
                "constraints": 0.0,
                "total_marks": 0.55,
                "duration": 0.0,
            },
        )
        assert report.overall_level in (ConfidenceLevel.MEDIUM, ConfidenceLevel.LOW)

    def test_low_confidence_when_ocr_fails(self):
        report = score(
            ocr_confidence=0.0,
            nlp_field_confidences={
                "topics": 0.0,
                "question_distribution": 0.0,
                "difficulty_distribution": 0.0,
                "constraints": 0.0,
                "total_marks": 0.0,
                "duration": 0.0,
            },
        )
        assert report.overall == 0.0
        assert report.overall_level == ConfidenceLevel.LOW

    def test_perfect_confidence(self):
        report = score(
            ocr_confidence=1.0,
            nlp_field_confidences={
                "topics": 1.0,
                "question_distribution": 1.0,
                "difficulty_distribution": 1.0,
                "constraints": 1.0,
                "total_marks": 1.0,
                "duration": 1.0,
            },
        )
        assert report.overall == 1.0
        assert report.overall_level == ConfidenceLevel.HIGH


class TestNeedsReview:
    def test_low_overall_needs_review(self):
        report = score(0.30, {"topics": 0.30, "question_distribution": 0.30,
                               "difficulty_distribution": 0.0, "constraints": 0.0,
                               "total_marks": 0.0, "duration": 0.0})
        assert report.needs_review is True

    def test_high_overall_does_not_need_review(self):
        report = score(0.95, {"topics": 0.90, "question_distribution": 0.90,
                               "difficulty_distribution": 0.85, "constraints": 0.80,
                               "total_marks": 0.90, "duration": 0.88})
        assert report.needs_review is False


class TestToDict:
    def test_to_dict_includes_all_fields(self):
        report = score(0.80, {"topics": 0.85, "question_distribution": 0.82,
                               "difficulty_distribution": 0.75, "constraints": 0.0,
                               "total_marks": 0.90, "duration": 0.88})
        d = report.to_dict()
        assert "ocr_extraction" in d
        assert "topics" in d
        assert isinstance(d["topics"], float)
