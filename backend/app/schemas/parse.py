"""
Pydantic schemas for the Parse API.  These are used for request validation
and response serialization.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class TopicOut(BaseModel):
    name: str
    subtopics: list[str] = []
    confidence: float


class QuestionDistributionOut(BaseModel):
    question_type: str
    count: int
    marks_each: int | None = None
    confidence: float


class DifficultyDistributionOut(BaseModel):
    easy: float
    medium: float
    hard: float
    confidence: float


class ConstraintsOut(BaseModel):
    must_include: list[str] = []
    must_exclude: list[str] = []
    confidence: float


class ExtractedDataOut(BaseModel):
    topics: list[TopicOut]
    question_distribution: list[QuestionDistributionOut]
    difficulty_distribution: DifficultyDistributionOut
    constraints: ConstraintsOut
    total_marks: int | None = None
    duration_minutes: int | None = None


class ParsedDocumentOut(BaseModel):
    id: UUID
    file_name: str
    file_type: str
    status: str
    confidence_score: float
    field_confidences: dict[str, float]
    extracted_data: ExtractedDataOut


# ---------------------------------------------------------------------------
# Patch / edit schemas (manual override)
# ---------------------------------------------------------------------------

class TopicPatch(BaseModel):
    name: str | None = None
    subtopics: list[str] | None = None


class QuestionDistributionPatch(BaseModel):
    question_type: str | None = None
    count: int | None = None
    marks_each: int | None = None


class DifficultyDistributionPatch(BaseModel):
    easy: float | None = None
    medium: float | None = None
    hard: float | None = None


class ConstraintsPatch(BaseModel):
    must_include: list[str] | None = None
    must_exclude: list[str] | None = None


class ParsedDocumentPatch(BaseModel):
    """
    Partial patch sent by the user from the manual edit UI.
    Any field that is None is left unchanged.
    Patched fields get their per-field confidence set to 1.0 (human-confirmed).
    """
    topics: list[TopicPatch] | None = None
    question_distribution: list[QuestionDistributionPatch] | None = None
    difficulty_distribution: DifficultyDistributionPatch | None = None
    constraints: ConstraintsPatch | None = None
    total_marks: int | None = None
    duration_minutes: int | None = None
