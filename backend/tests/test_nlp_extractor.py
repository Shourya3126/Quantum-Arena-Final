"""
Tests for Stage 4 — NLP Extractor.

Feeds synthetic cleaned text to extract() and asserts structured outputs.
No file I/O, no OCR, no database.
Run with: pytest backend/tests/test_nlp_extractor.py -v
"""

import pytest
from app.engines.nlp_extractor import extract


SAMPLE_EXAM_TEXT = """
University End-Semester Examination

Subject: Physics                Total Marks: 100
Duration: 3 hours

Unit 1: Thermodynamics
Unit 2: Electromagnetism
Unit 3: Quantum Mechanics

Section A – MCQ: 20 questions, 1 mark each
Section B – Subjective: 5 questions, 10 marks each
Section C – Numerical: 3 questions, 10 marks each

Difficulty: Easy 30%, Medium 50%, Hard 20%

Must include: Laws of Thermodynamics, Maxwell's Equations
Exclude: Relativity
"""


class TestTopicExtraction:
    def test_extracts_unit_headings(self):
        result = extract(SAMPLE_EXAM_TEXT)
        names = [t.name for t in result.topics]
        assert any("Thermodynamics" in n for n in names)
        assert any("Electromagnetism" in n for n in names)
        assert any("Quantum" in n for n in names)

    def test_topic_confidence_is_set(self):
        result = extract(SAMPLE_EXAM_TEXT)
        assert all(t.confidence > 0 for t in result.topics)


class TestQuestionDistribution:
    def test_detects_mcq(self):
        result = extract(SAMPLE_EXAM_TEXT)
        types = {q.question_type for q in result.question_distribution}
        assert "mcq" in types

    def test_detects_subjective(self):
        result = extract(SAMPLE_EXAM_TEXT)
        types = {q.question_type for q in result.question_distribution}
        assert "subjective" in types

    def test_mcq_count(self):
        result = extract(SAMPLE_EXAM_TEXT)
        mcq = next(q for q in result.question_distribution if q.question_type == "mcq")
        assert mcq.count == 20

    def test_subjective_marks_each(self):
        result = extract(SAMPLE_EXAM_TEXT)
        subj = next(q for q in result.question_distribution if q.question_type == "subjective")
        assert subj.marks_each == 10


class TestDifficultyDistribution:
    def test_easy_ratio(self):
        result = extract(SAMPLE_EXAM_TEXT)
        assert abs(result.difficulty_distribution.easy - 0.30) < 0.05

    def test_medium_ratio(self):
        result = extract(SAMPLE_EXAM_TEXT)
        assert abs(result.difficulty_distribution.medium - 0.50) < 0.05

    def test_ratios_sum_to_one(self):
        result = extract(SAMPLE_EXAM_TEXT)
        d = result.difficulty_distribution
        total = round(d.easy + d.medium + d.hard, 2)
        assert total == 1.0


class TestConstraintExtraction:
    def test_must_include_found(self):
        result = extract(SAMPLE_EXAM_TEXT)
        combined = " ".join(result.constraints.must_include)
        assert "Thermodynamics" in combined or "Maxwell" in combined

    def test_must_exclude_found(self):
        result = extract(SAMPLE_EXAM_TEXT)
        assert any("Relativity" in x for x in result.constraints.must_exclude)


class TestMetadata:
    def test_total_marks(self):
        result = extract(SAMPLE_EXAM_TEXT)
        assert result.total_marks == 100

    def test_duration_minutes(self):
        result = extract(SAMPLE_EXAM_TEXT)
        assert result.duration_minutes == 180  # 3 hours

    def test_field_confidences_present(self):
        result = extract(SAMPLE_EXAM_TEXT)
        assert "topics" in result.field_confidences
        assert "question_distribution" in result.field_confidences


class TestEdgeCases:
    def test_empty_text_returns_empty_topics(self):
        result = extract("")
        assert result.topics == []
        assert result.question_distribution == []

    def test_no_difficulty_returns_zero_confidence(self):
        result = extract("No difficulty info here.")
        assert result.difficulty_distribution.confidence == 0.0
