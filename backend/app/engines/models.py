"""
Shared data models for the parsing pipeline.

All stages exchange these dataclasses — no stage imports from another stage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TopicExtraction:
    name: str
    subtopics: list[str] = field(default_factory=list)
    confidence: float = 0.0


@dataclass
class QuestionDistribution:
    question_type: str  # mcq | subjective | numerical
    count: int
    marks_each: int | None = None
    confidence: float = 0.0


@dataclass
class DifficultyDistribution:
    easy: float = 0.33
    medium: float = 0.34
    hard: float = 0.33
    confidence: float = 0.0


@dataclass
class ExamConstraints:
    must_include: list[str] = field(default_factory=list)
    must_exclude: list[str] = field(default_factory=list)
    confidence: float = 0.0


@dataclass
class NLPResult:
    """Output of the NLP Extraction stage."""
    topics: list[TopicExtraction]
    question_distribution: list[QuestionDistribution]
    difficulty_distribution: DifficultyDistribution
    constraints: ExamConstraints
    total_marks: int | None
    duration_minutes: int | None
    # Per-field raw confidence before weighting
    field_confidences: dict[str, float] = field(default_factory=dict)


@dataclass
class ParseResult:
    """Final output of the full pipeline, stored in parsed_documents."""
    raw_text: str
    clean_text: str
    topics: list[TopicExtraction]
    question_distribution: list[QuestionDistribution]
    difficulty_distribution: DifficultyDistribution
    constraints: ExamConstraints
    total_marks: int | None
    duration_minutes: int | None
    overall_confidence: float
    field_confidences: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "topics": [
                {"name": t.name, "subtopics": t.subtopics, "confidence": t.confidence}
                for t in self.topics
            ],
            "question_distribution": [
                {
                    "question_type": q.question_type,
                    "count": q.count,
                    "marks_each": q.marks_each,
                    "confidence": q.confidence,
                }
                for q in self.question_distribution
            ],
            "difficulty_distribution": {
                "easy": self.difficulty_distribution.easy,
                "medium": self.difficulty_distribution.medium,
                "hard": self.difficulty_distribution.hard,
                "confidence": self.difficulty_distribution.confidence,
            },
            "constraints": {
                "must_include": self.constraints.must_include,
                "must_exclude": self.constraints.must_exclude,
                "confidence": self.constraints.confidence,
            },
            "total_marks": self.total_marks,
            "duration_minutes": self.duration_minutes,
        }
