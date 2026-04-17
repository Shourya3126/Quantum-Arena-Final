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
    # Try PyMuPDF first
    if fitz:
        try:
            doc = fitz.open(file_path)
            for page in doc:
                text += page.get_text() + "\n"
        except Exception as e:
            print(f"PyMuPDF error: {e}")
    # Fallback to pdfplumber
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

def process_document_with_ollama(input_data, model_name="llama3.2"):
    """
    Parses an arbitrary syllabus or exam template using a local Ollama LLM.
    Requires Ollama to be running on localhost:11434.
    """
    # 1. Load data
    if isinstance(input_data, str) and os.path.isfile(input_data) and input_data.lower().endswith('.pdf'):
        raw_text = extract_text_from_pdf(input_data)
    else:
        raw_text = str(input_data)
        
    cleaned_text = clean_text(raw_text)
    
    # 2. Instruct Ollama
    print(f"Sending dynamic document to local Ollama ({model_name})...")
    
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
      "marks_per_question": <marks per question>,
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

    url = "http://localhost:11434/api/generate"
    payload = {
        "model": model_name,
        "prompt": prompt,
        "format": "json",  # Forces strict JSON structure output
        "stream": False,
        "options": {
             "temperature": 0.1 # Low temperature for analytical consistency
        }
    }

    # 3. Call Local API API
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        
        # Parse return logic
        result_string = data.get("response", "")
        return json.dumps(json.loads(result_string), indent=2)
        
    except requests.exceptions.ConnectionError:
        print("\n[!] ERROR: Cannot connect to Ollama.")
        print("Please ensure Ollama is installed and actively running on your machine.")
        return None
    except Exception as e:
        print(f"\n[!] Unexpected Error during LLM Generation: {e}")
        return None

def main():
    # Example demonstrating unstructured erratic text mapping magically parsing!
    sample_chaotic_text = """
    FINAL EXAMINATION - SEMESTER 2
    Time granted: 180 mins. Maximum allowable points: 100.
    
    Module 1: Students must complete all 3 questions. They earn 5 points each. 
    Topics involved: Data Mining, Trees, Machine Learning.
    
    Module 2: Complete any two questions out of 4 total. (20 points apiece).
    Contains: Genetic Algorithms, Neural Networks. Watch out for 'OR' questions.
    """
    
    json_output = process_document_with_ollama(sample_chaotic_text, model_name="llama3.2")
    if json_output:
         print(json_output)

if __name__ == "__main__":
    main()
