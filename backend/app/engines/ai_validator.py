"""
AI Validation Engine

Protects the Question Bank from duplicates and malformed AI outputs.
"""

from rapidfuzz import fuzz
from app.db import get_supabase

def validate_generated_question(q_data: dict, topic_id: str) -> bool:
    """
    Validates a newly generated question before enabling insertion.
    Returns True if valid, False if rejected (e.g. duplicate).
    """
    db = get_supabase()
    
    # Check for basic text existence
    text = q_data.get("question_text", "").strip()
    if len(text) < 10:
        print("Validation Failed: Question text too short.")
        return False
        
    # 1. Fetch existing questions to check duplicates
    # For performance, only pull questions in exactly the same topic
    existing_resp = db.table("questions").select("question_text").eq("topic_id", topic_id).execute()
    existing_qs = existing_resp.data or []
    
    # 2. Fuzzy Match Duplication Check
    # If the similarity ratio is > 85%, reject as duplicate
    DUPLICATE_THRESHOLD = 85.0
    
    for eq in existing_qs:
        score = fuzz.ratio(text.lower(), eq["question_text"].lower())
        if score > DUPLICATE_THRESHOLD:
            print(f"Validation Failed: Duplicate question detected (Score {score}).")
            return False
            
    # Additional validations like BT level bounds or difficulty enums 
    # are already enforced implicitly by the Pydantic schema in the generator.
    
    return True
