"""
Stage 4 — NLP Extraction.

Responsibility: Parse a cleaned text string and extract structured exam
metadata.  Returns an NLPResult.  Never touches raw bytes.

Extraction targets:
  - Topics & subtopics      (regex heading patterns + spaCy NER fallback)
  - Question distribution   (MCQ, Subjective, Numerical counts + marks_each)
  - Difficulty distribution (easy / medium / hard ratios)
  - Exam constraints        (must-include / must-exclude topic lists)
  - Total marks             (regex)
  - Duration in minutes     (regex)

Each extractor is a private function that returns (value, raw_confidence).
Raw confidences are collected here; the Confidence Scoring stage (Stage 5)
combines them into a single overall score.

Testable independently:
    from app.engines.nlp_extractor import extract
    result = extract("Unit 1: Thermodynamics\\nMCQ: 10 questions 1 mark each")
    assert result.topics[0].name == "Thermodynamics"
"""

from __future__ import annotations

import re

from app.engines.models import (
    DifficultyDistribution,
    ExamConstraints,
    NLPResult,
    QuestionDistribution,
    TopicExtraction,
)


# ---------------------------------------------------------------------------
# spaCy model — lazy-loaded on first use to allow startup without spacy installed
# ---------------------------------------------------------------------------

_nlp = None  # type: ignore

def _get_nlp():
    global _nlp
    if _nlp is None:
        try:
            import spacy
            from spacy.language import Language
            try:
                _nlp = spacy.load("en_core_web_sm")
            except OSError:
                import subprocess, sys
                subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"], check=True)
                _nlp = spacy.load("en_core_web_sm")
        except ImportError:
            # spacy not installed — NER fallback disabled, regex-only mode
            _nlp = None
    return _nlp

_SPACY_CHAR_LIMIT = 100_000


# ---------------------------------------------------------------------------
# Compiled regex patterns
# ---------------------------------------------------------------------------

_MARKS_RE = re.compile(r"(\d+)\s*(?:marks?|pts?|points?)", re.IGNORECASE)
_DURATION_RE = re.compile(r"(\d+)\s*(?:hours?|hrs?|minutes?|mins?)", re.IGNORECASE)

_MCQ_RE = re.compile(
    r"(?:mcq|multiple[\s\-]choice|objective)[^:]{0,40}:?\s*(\d+)", re.IGNORECASE
)
_SUBJ_RE = re.compile(
    r"(?:subjective|descriptive|long[\s\-]answer|short[\s\-]answer)[^:]{0,40}:?\s*(\d+)",
    re.IGNORECASE,
)
_NUM_RE = re.compile(
    r"(?:numerical|calculation|numericals|problems?)[^:]{0,40}:?\s*(\d+)",
    re.IGNORECASE,
)

_DIFFICULTY_RE = re.compile(
    r"(easy|medium|hard|simple|difficult|moderate)[^:]{0,40}:?\s*(\d+)?",
    re.IGNORECASE,
)
_DIFFICULTY_MAP = {
    "easy": "easy", "simple": "easy",
    "medium": "medium", "moderate": "medium",
    "hard": "hard", "difficult": "hard",
}

_MUST_INCLUDE_RE = re.compile(
    r"(?:must[\s\-]include|compulsory|mandatory)[^:]{0,40}:([^\n]+)", re.IGNORECASE
)
_MUST_EXCLUDE_RE = re.compile(
    r"(?:exclude|do[\s\-]not[\s\-]include|not[\s\-]in[\s\-]scope)[^:]{0,40}:([^\n]+)",
    re.IGNORECASE,
)

# Topic heading: lines starting with Unit/Chapter/Topic/Section/Module
_HEADING_RE = re.compile(
    r"^(?:unit|chapter|topic|section|module)\s*\d*[:\-.]?\s*(.+)$",
    re.IGNORECASE | re.MULTILINE,
)

# NER labels that typically correspond to academic topic names
_TOPIC_NER_LABELS = {"ORG", "PRODUCT", "WORK_OF_ART", "LAW", "NORP", "FAC"}


# ---------------------------------------------------------------------------
# Private extractors — each returns (extracted_value, raw_confidence: float)
# ---------------------------------------------------------------------------

def _extract_topics(text: str, doc) -> tuple[list[TopicExtraction], float]:
    headings = _HEADING_RE.findall(text)
    topics: list[TopicExtraction] = []

    for h in headings:
        name = h.strip().rstrip(".")
        if 3 <= len(name) <= 80:
            topics.append(TopicExtraction(name=name, confidence=0.85))

    if not topics:
        # NER fallback
        seen: set[str] = set()
        for ent in doc.ents:
            if ent.label_ in _TOPIC_NER_LABELS and ent.text not in seen and len(ent.text) > 3:
                seen.add(ent.text)
                topics.append(TopicExtraction(name=ent.text, confidence=0.50))

    confidence = 0.85 if headings else (0.50 if topics else 0.0)
    return topics, confidence


def _extract_question_distribution(text: str) -> tuple[list[QuestionDistribution], float]:
    distributions: list[QuestionDistribution] = []

    for pattern, q_type in [(_MCQ_RE, "mcq"), (_SUBJ_RE, "subjective"), (_NUM_RE, "numerical")]:
        m = pattern.search(text)
        if m:
            count = int(m.group(1))
            # Scan ±80 chars around the match for a marks-per-question value
            window = text[max(0, m.start() - 80): m.end() + 80]
            marks_m = _MARKS_RE.search(window)
            marks_each = int(marks_m.group(1)) if marks_m else None
            distributions.append(
                QuestionDistribution(
                    question_type=q_type, count=count,
                    marks_each=marks_each, confidence=0.82,
                )
            )

    confidence = 0.82 if distributions else 0.0
    return distributions, confidence


def _extract_difficulty(text: str) -> tuple[DifficultyDistribution, float]:
    counts: dict[str, int] = {"easy": 0, "medium": 0, "hard": 0}

    for label, num_str in _DIFFICULTY_RE.findall(text):
        key = _DIFFICULTY_MAP.get(label.lower(), "medium")
        counts[key] += int(num_str) if num_str else 1

    total = sum(counts.values())
    if total:
        return (
            DifficultyDistribution(
                easy=round(counts["easy"] / total, 2),
                medium=round(counts["medium"] / total, 2),
                hard=round(counts["hard"] / total, 2),
                confidence=0.75,
            ),
            0.75,
        )
    return DifficultyDistribution(confidence=0.0), 0.0


def _extract_constraints(text: str) -> tuple[ExamConstraints, float]:
    must_include: list[str] = []
    must_exclude: list[str] = []

    for m in _MUST_INCLUDE_RE.finditer(text):
        must_include.extend(
            item.strip() for item in re.split(r"[,;]", m.group(1)) if item.strip()
        )
    for m in _MUST_EXCLUDE_RE.finditer(text):
        must_exclude.extend(
            item.strip() for item in re.split(r"[,;]", m.group(1)) if item.strip()
        )

    confidence = 0.80 if (must_include or must_exclude) else 0.0
    return ExamConstraints(must_include=must_include, must_exclude=must_exclude, confidence=confidence), confidence


def _extract_total_marks(text: str) -> tuple[int | None, float]:
    # "Total: 100 marks" pattern in first 2000 chars
    m = re.search(r"total[^:]{0,20}:?\s*(\d+)\s*marks?", text[:2000], re.IGNORECASE)
    if m:
        return int(m.group(1)), 0.90
    # Fallback: largest marks value in first 500 chars
    candidates = _MARKS_RE.findall(text[:500])
    if candidates:
        return max(int(x) for x in candidates), 0.55
    return None, 0.0


def _extract_duration(text: str) -> tuple[int | None, float]:
    m = _DURATION_RE.search(text[:2000])
    if m:
        value = int(m.group(1))
        unit = m.group(0).lower()
        if "hour" in unit or "hr" in unit:
            value *= 60
        return value, 0.88
    return None, 0.0


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------

def extract(clean_text: str) -> NLPResult:
    """
    Stage 4 entrypoint — run all extractors on the pre-processed text.

    Args:
        clean_text: Normalised string from Stage 3 (Preprocessor).

    Returns:
        NLPResult with all extracted fields and raw per-field confidences.
    """
    doc = None
    nlp = _get_nlp()
    if nlp is not None:
        doc = nlp(clean_text[:_SPACY_CHAR_LIMIT])

    topics, topics_conf = _extract_topics(clean_text, doc)
    q_dist, qdist_conf = _extract_question_distribution(clean_text)
    difficulty, diff_conf = _extract_difficulty(clean_text)
    constraints, constr_conf = _extract_constraints(clean_text)
    total_marks, marks_conf = _extract_total_marks(clean_text)
    duration, dur_conf = _extract_duration(clean_text)

    return NLPResult(
        topics=topics,
        question_distribution=q_dist,
        difficulty_distribution=difficulty,
        constraints=constraints,
        total_marks=total_marks,
        duration_minutes=duration,
        field_confidences={
            "topics": topics_conf,
            "question_distribution": qdist_conf,
            "difficulty_distribution": diff_conf,
            "constraints": constr_conf,
            "total_marks": marks_conf,
            "duration": dur_conf,
        },
    )
