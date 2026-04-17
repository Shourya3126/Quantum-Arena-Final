"""
Pydantic schemas for the Blueprint Engine.
"""
from __future__ import annotations

from typing import Literal, Any
from uuid import UUID

from pydantic import BaseModel, Field


# ---------------------------------------------------------
# Nested JSON structures for exam_blueprints table
# ---------------------------------------------------------

class SectionConfig(BaseModel):
    id: str = Field(description="Unique string ID for the section (e.g. sec_a)")
    name: str = Field(description="Display name, e.g. 'Section A'")
    description: str | None = None
    
    # If mixed, questions can be of any type, else restricted
    question_type: Literal["mcq", "subjective", "numerical", "mixed"]
    
    # Required question count logic
    count: int = Field(..., ge=1)
    marks_each: int | None = Field(None, ge=1)
    
    # Logic for options: e.g. Attempt 5 out of 7
    # If attempt_count < count, it implies choice
    attempt_count: int | None = None


class BlueprintData(BaseModel):
    """Stored in exam_blueprints.blueprint_data"""
    sections: list[SectionConfig] = Field(default_factory=list)


class DifficultyDistribution(BaseModel):
    easy: float = Field(0.33, ge=0.0, le=1.0)
    medium: float = Field(0.34, ge=0.0, le=1.0)
    hard: float = Field(0.33, ge=0.0, le=1.0)


# ---------------------------------------------------------
# Relational Table Schemas
# ---------------------------------------------------------

class SubtopicPriorityRule(BaseModel):
    """Direct map to subtopic_priorities table row"""
    id: UUID | None = None
    subtopic_id: UUID
    topic_id: UUID
    priority_weight: float = Field(1.0, ge=0.0, le=5.0)
    sort_order: int = 0
    min_questions: int = 0
    max_questions: int | None = None


class ConstraintRule(BaseModel):
    """Direct map to blueprint_constraints table row"""
    id: UUID | None = None
    constraint_type: Literal["must_include", "must_exclude", "prefer", "avoid"]
    target_type: Literal["topic", "subtopic", "tag", "question"]
    target_id: UUID
    reason: str | None = None


# ---------------------------------------------------------
# API Request/Response Schemas
# ---------------------------------------------------------

class BlueprintGenerateReq(BaseModel):
    """Payload to trigger blueprint generation"""
    subject_id: UUID
    source_document_id: UUID | None = None
    name: str | None = None


class BlueprintUpdateReq(BaseModel):
    """Payload to save blueprint editor state"""
    name: str | None = None
    blueprint_data: BlueprintData | None = None
    difficulty_distribution: DifficultyDistribution | None = None
    total_marks: int | None = None
    total_questions: int | None = None
    
    # Used for bulk-updating relations
    priorities: list[SubtopicPriorityRule] | None = None
    constraints: list[ConstraintRule] | None = None
    
    status: Literal["draft", "finalized", "archived"] | None = None


class BlueprintOut(BaseModel):
    """Slim return of exam_blueprint row"""
    id: UUID
    organization_id: UUID
    subject_id: UUID
    name: str
    blueprint_data: BlueprintData
    total_marks: int
    total_questions: int
    difficulty_distribution: DifficultyDistribution | None
    status: str
    version: int


class BlueprintFullOut(BlueprintOut):
    """Full hydrated blueprint with subtopic priorities and constraints"""
    priorities: list[SubtopicPriorityRule]
    constraints: list[ConstraintRule]
