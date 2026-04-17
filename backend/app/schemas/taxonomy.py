"""
Pydantic schemas for Subjects, Topics, Subtopics, Questions, and Tags.
"""
from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


# ─────────────────────────────────────────────
# SUBJECTS
# ─────────────────────────────────────────────

class SubjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    organization_id: UUID


class SubjectUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)


class SubjectOut(BaseModel):
    id: UUID
    name: str
    organization_id: UUID


# ─────────────────────────────────────────────
# TOPICS
# ─────────────────────────────────────────────

class TopicCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    subject_id: UUID
    weightage: int = Field(1, ge=1, le=10)


class TopicUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)
    weightage: int | None = Field(None, ge=1, le=10)


class TopicOut(BaseModel):
    id: UUID
    name: str
    subject_id: UUID
    weightage: int


# ─────────────────────────────────────────────
# SUBTOPICS
# ─────────────────────────────────────────────

class SubtopicCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    topic_id: UUID


class SubtopicUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)


class SubtopicOut(BaseModel):
    id: UUID
    name: str
    topic_id: UUID


# ─────────────────────────────────────────────
# TAGS
# ─────────────────────────────────────────────

class TagOut(BaseModel):
    id: UUID
    name: str


# ─────────────────────────────────────────────
# QUESTIONS
# ─────────────────────────────────────────────

QuestionType = Literal["mcq", "subjective", "numerical"]
DifficultyLevel = Literal["easy", "medium", "hard"]


class QuestionCreate(BaseModel):
    subject_id: UUID
    topic_id: UUID
    subtopic_id: UUID | None = None
    organization_id: UUID
    created_by: UUID

    question_text: str = Field(..., min_length=5)
    question_type: QuestionType
    marks: int = Field(..., ge=1, le=100)
    difficulty: DifficultyLevel
    bt_level: int = Field(..., ge=1, le=6, description="Bloom's Taxonomy level 1–6")

    tags: list[str] = Field(default_factory=list, description="Tag names — created if absent")


class QuestionUpdate(BaseModel):
    question_text: str | None = Field(None, min_length=5)
    question_type: QuestionType | None = None
    marks: int | None = Field(None, ge=1, le=100)
    difficulty: DifficultyLevel | None = None
    bt_level: int | None = Field(None, ge=1, le=6)
    tags: list[str] | None = None  # None = no change; [] = remove all tags


class QuestionOut(BaseModel):
    id: UUID
    subject_id: UUID
    topic_id: UUID
    subtopic_id: UUID | None
    organization_id: UUID
    created_by: UUID | None

    question_text: str
    question_type: QuestionType
    marks: int
    difficulty: DifficultyLevel
    bt_level: int
    times_asked: int
    is_generated: bool

    tags: list[TagOut] = []


# ─────────────────────────────────────────────
# TAXONOMY TREE (for sidebar tree view)
# ─────────────────────────────────────────────

class SubtopicNode(BaseModel):
    id: UUID
    name: str


class TopicNode(BaseModel):
    id: UUID
    name: str
    weightage: int
    subtopics: list[SubtopicNode] = []


class SubjectNode(BaseModel):
    id: UUID
    name: str
    topics: list[TopicNode] = []
