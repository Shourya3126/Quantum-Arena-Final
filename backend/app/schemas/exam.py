"""
Pydantic schemas for the Generated Exams.
"""
from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.taxonomy import QuestionOut


class ExamQuestionRef(BaseModel):
    id: UUID
    selection_score: float
    is_ai_replaced: bool = False


class ExamGenerateReq(BaseModel):
    blueprint_id: UUID


class ExamSectionData(BaseModel):
    section_id: str
    questions: list[ExamQuestionRef]


class ExamOut(BaseModel):
    id: UUID
    organization_id: UUID
    blueprint_id: UUID
    status: Literal["draft", "finalized", "archived"]
    sections: list[ExamSectionData]


class ExamQuestionHydrated(QuestionOut):
    """Extends the basic QuestionOut to include section-specific exam metrics"""
    selection_score: float | None = None
    is_ai_replaced: bool = False
    metadata: dict | None = None


class ExamSectionHydrated(BaseModel):
    section_id: str
    questions: list[ExamQuestionHydrated]


class ExamFullOut(ExamOut):
    """Includes the fully hydrated question objects grouped by section."""
    hydrated_sections: list[ExamSectionHydrated]
