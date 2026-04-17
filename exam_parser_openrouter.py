import json
import os
import requests
import re

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

def extract_text_from_pdf(file_path):
    if not fitz and not pdfplumber:
        raise ImportError("PyMuPDF (fitz) or pdfplumber is required to process PDF files.")
    
    text = ""
    if fitz:
        try:
            doc = fitz.open(file_path)
            for page in doc:
                text += page.get_text() + "\n"
        except Exception as e:
            print(f"PyMuPDF error: {e}")
    elif pdfplumber:
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            print(f"pdfplumber error: {e}")
            
    return text

def clean_text(text):
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n+', '\n', text)
    return text.strip()

def process_document_with_openrouter(input_data, api_key, model="meta-llama/llama-3-8b-instruct:free"):
    """
    Parses an arbitrary syllabus or exam template using the OpenRouter API.
    Uses the native Requests library (bypassing specific openai pip packages).
    """
    if not api_key or api_key == "YOUR_OPENROUTER_API_KEY":
        print("Please provide a valid API Key.")
        return None

    # 1. Load Data
    if isinstance(input_data, str) and os.path.isfile(input_data) and input_data.lower().endswith('.pdf'):
        raw_text = extract_text_from_pdf(input_data)
    else:
        raw_text = str(input_data)
        
    cleaned_text = clean_text(raw_text)
    
    # 2. Instruct the OpenRouter LLM
    print(f"Sending document format instructions to OpenRouter ({model})...")
    
    prompt = f"""
You are an expert academic parser. Read the provided unordered document text and extract a structured exam blueprint.
Respond ONLY with a valid JSON object strictly adhering to this schema. Fill missing data with null.

SCHEMA:
{{
  "exam": {{
    "duration_minutes": <number or null>,
    "total_marks": <number or null>,
    "instructions": [<array of instruction strings>]
  }},
  "sections": [
    {{
      "section_id": "<e.g. A, B, I, II>",
      "title": "<Section title or name>",
      "type": null,
      "total_questions": <total questions in this section>,
      "attempt": <number of questions to attempt as an int, or "all">,
      "marks_per_question": <number if uniform, OR an object mapping like {{"Q1": 10, "Q2": 15}} if varying marks per question>,
      "difficulty_distribution": null,
      "constraints": {{
        "must_include_topics": [<array of topics discovered>],
        "must_exclude_topics": [],
        "allow_or_questions": <boolean if OR questions exist here>
      }},
      "question_requirements": []
    }}
  ]
}}

DOCUMENT TEXT:
{cleaned_text}
"""

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.1
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        
        data = response.json()
        result_string = data["choices"][0]["message"]["content"]
        
        # Validates and nicely formats the returned JSON
        return json.dumps(json.loads(result_string), indent=2)
        
    except requests.exceptions.HTTPError as http_err:
         print(f"\n[!] OpenRouter API Error: {http_err}")
         print(f"Response data: {response.text}")
         return None
    except Exception as e:
        print(f"\n[!] Unexpected Error: {e}")
        return None

def main():
    # Example chaotic unstructured text to push to OpenRouter
    sample_chaotic_text = """
    FINAL EXAMINATION - SEMESTER 2
    Time granted: 180 mins. Maximum allowable points: 100.
    
    Module 1: Students must complete all 3 questions. They earn 5 points each. 
    Topics involved: Data Mining, Trees, Machine Learning.
    
    Module 2: Complete any two questions out of 4 total. (20 points apiece).
    Contains: Genetic Algorithms, Neural Networks. Watch out for 'OR' questions.
    """
    
    # Provided API Key
    OPENROUTER_API_KEY = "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"
    
    json_output = process_document_with_openrouter(
        sample_chaotic_text, 
        api_key=OPENROUTER_API_KEY,
        model="google/gemma-4-31b-it:free" # A fast, reliable free OpenRouter model for structured extraction
    )
    
    if json_output:
         print(json_output)

if __name__ == "__main__":
    main()
