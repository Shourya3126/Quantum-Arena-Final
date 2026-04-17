"""
Tests for taxonomy schemas — validates Pydantic model constraints.
No I/O, no database.
Run with: pytest backend/tests/test_taxonomy_schemas.py -v
"""
import pytest
from uuid import uuid4
from pydantic import ValidationError
from app.schemas.taxonomy import (
    SubjectCreate, TopicCreate, SubtopicCreate,
    QuestionCreate, QuestionUpdate,
)

ORG = uuid4()
SUBJECT = uuid4()
TOPIC = uuid4()
SUBTOPIC = uuid4()
USER = uuid4()


class TestSubjectCreate:
    def test_valid(self):
        s = SubjectCreate(name="Physics", organization_id=ORG)
        assert s.name == "Physics"

    def test_empty_name_rejected(self):
        with pytest.raises(ValidationError):
            SubjectCreate(name="", organization_id=ORG)


class TestTopicCreate:
    def test_valid_default_weightage(self):
        t = TopicCreate(name="Thermodynamics", subject_id=SUBJECT)
        assert t.weightage == 1

    def test_weightage_bounds(self):
        with pytest.raises(ValidationError):
            TopicCreate(name="T", subject_id=SUBJECT, weightage=0)
        with pytest.raises(ValidationError):
            TopicCreate(name="T", subject_id=SUBJECT, weightage=11)


class TestQuestionCreate:
    def _valid(self):
        return QuestionCreate(
            subject_id=SUBJECT,
            topic_id=TOPIC,
            organization_id=ORG,
            created_by=USER,
            question_text="What is entropy?",
            question_type="mcq",
            marks=2,
            difficulty="medium",
            bt_level=2,
        )

    def test_valid_creates_ok(self):
        q = self._valid()
        assert q.question_type == "mcq"
        assert q.bt_level == 2

    def test_invalid_question_type(self):
        with pytest.raises(ValidationError):
            QuestionCreate(
                subject_id=SUBJECT, topic_id=TOPIC, organization_id=ORG,
                created_by=USER, question_text="Q?", question_type="essay",
                marks=5, difficulty="easy", bt_level=1,
            )

    def test_bt_level_out_of_range(self):
        with pytest.raises(ValidationError):
            QuestionCreate(
                subject_id=SUBJECT, topic_id=TOPIC, organization_id=ORG,
                created_by=USER, question_text="Q?", question_type="mcq",
                marks=2, difficulty="easy", bt_level=7,  # max is 6
            )

    def test_marks_bounds(self):
        with pytest.raises(ValidationError):
            QuestionCreate(
                subject_id=SUBJECT, topic_id=TOPIC, organization_id=ORG,
                created_by=USER, question_text="Q?", question_type="mcq",
                marks=0, difficulty="easy", bt_level=1,
            )

    def test_tags_default_empty(self):
        q = self._valid()
        assert q.tags == []

    def test_tags_provided(self):
        q = self._valid()
        q2 = q.model_copy(update={"tags": ["entropy", "thermodynamics"]})
        assert "entropy" in q2.tags


class TestQuestionUpdate:
    def test_all_optional(self):
        u = QuestionUpdate()
        assert u.question_text is None
        assert u.difficulty is None

    def test_invalid_difficulty(self):
        with pytest.raises(ValidationError):
            QuestionUpdate(difficulty="extreme")  # type: ignore
