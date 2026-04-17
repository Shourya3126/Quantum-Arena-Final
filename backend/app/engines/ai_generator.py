"""
AI Generator Engine

Calls OpenRouter to generate questions explicitly filling blueprint gaps.
"""

import os
import json
import httpx
from pydantic import BaseModel, ValidationError

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "google/gemini-2.5-flash")

class GeneratedQuestionFormat(BaseModel):
    question_text: str
    question_type: str
    difficulty: str
    bt_level: int
    marks: int
    tags: list[str]

def generate_questions_for_gap(
    missing_type: str, 
    missing_marks: int | None, 
    target_difficulty: str,
    subject_name: str,
    topic_name: str,
    subtopic_name: str | None
) -> dict | None:
    """
    Call OpenRouter exactly once to generate 1 question fitting the exact gap.
    Returns the parsed validated dictionary or None if generation failed.
    """
    if not OPENROUTER_API_KEY:
        print("Missing OPENROUTER_API_KEY, cannot generate fallback questions.")
        return None

    # Construct strict prompt
    sys_prompt = (
        "You are an expert exam question generator for university level papers. "
        "You MUST return your response as a raw JSON object matching this schema exactly:\n"
        "{\n"
        '  "question_text": "string",\n'
        '  "question_type": "string (mcq, subjective, numerical)",\n'
        '  "difficulty": "string (easy, medium, hard)",\n'
        '  "bt_level": "integer (1-6)",\n'
        '  "marks": "integer",\n'
        '  "tags": ["array of strings"]\n'
        "}\n\n"
        "Do NOT output markdown blocks. Just the raw JSON object."
    )
    
    sub_context = f"Subtopic: {subtopic_name}" if subtopic_name else ""
    
    user_prompt = (
        f"Generate exactly 1 question with these constraints:\n"
        f"Subject: {subject_name}\n"
        f"Topic: {topic_name}\n"
        f"{sub_context}\n"
        f"Question Type: {missing_type}\n"
        f"Difficulty: {target_difficulty}\n"
        f"Marks: {missing_marks or 'Appropriate for difficulty/type'}\n\n"
        f"Return ONLY the valid JSON object."
    )

    try:
        req_body = {
            "model": OPENROUTER_MODEL,
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "response_format": {"type": "json_object"}
        }
        
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8000"
        }
        
        with httpx.Client(timeout=30.0) as client:
            resp = client.post("https://openrouter.ai/api/v1/chat/completions", json=req_body, headers=headers)
            resp.raise_for_status()
            
            data = resp.json()
            raw_text = data["choices"][0]["message"]["content"]
            
            # Simple cleanup in case model ignored instruction
            raw_text = raw_text.strip()
            if raw_text.startswith("```json"):
                raw_text = raw_text[7:]
            if raw_text.startswith("```"):
                raw_text = raw_text[3:]
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3]
                
            parsed = json.loads(raw_text.strip())
            
            # Validate schema
            ValidatedQ = GeneratedQuestionFormat(**parsed)
            # Override to ensure constraints were followed strictly
            if missing_type != "mixed":
                parsed["question_type"] = missing_type
            if missing_marks is not None:
                parsed["marks"] = missing_marks
            parsed["difficulty"] = target_difficulty
                
            return parsed
            
    except Exception as e:
        print(f"AI Generation Failed: {e}")
        return None
