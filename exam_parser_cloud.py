import json
import os
import re

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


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

def process_document_with_cloud_api(input_data, api_key):
    """
    Parses an arbitrary syllabus or exam template using the OpenAI API.
    Ensure you run: pip install openai
    """
    if OpenAI is None:
        raise ImportError("Please install the OpenAI library first: pip install openai")
        
    # 1. Load Data
    if isinstance(input_data, str) and os.path.isfile(input_data) and input_data.lower().endswith('.pdf'):
        raw_text = extract_text_from_pdf(input_data)
    else:
        raw_text = str(input_data)
        
    cleaned_text = clean_text(raw_text)
    
    # 2. Instruct the Cloud LLM
    print("Sending document instructions to Cloud API...")
    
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

    client = OpenAI(api_key=api_key)

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini", # Extremely cheap, highly capable
            messages=[
                {"role": "system", "content": "You output strict JSON data based on schemas."},
                {"role": "user", "content": prompt}
            ],
            response_format={ "type": "json_object" }, # Forces purely valid JSON parsing
            temperature=0.1
        )
        
        result_string = response.choices[0].message.content
        return json.dumps(json.loads(result_string), indent=2)
        
    except Exception as e:
        print(f"\n[!] API Request failed: {e}")
        return None

def main():
    # Example chaotic unstructured text
    sample_chaotic_text = """
    FINAL EXAMINATION - SEMESTER 2
    Time granted: 180 mins. Maximum allowable points: 100.
    
    Module 1: Students must complete all 3 questions. They earn 5 points each. 
    Topics involved: Data Mining, Trees, Machine Learning.
    
    Module 2: Complete any two questions out of 4 total. (20 points apiece).
    Contains: Genetic Algorithms, Neural Networks. Watch out for 'OR' questions.
    """
    
    # YOU MUST REPLACE THIS WITH YOUR REAL KEY
    MY_API_KEY = "sk-proj-YOUR_API_KEY_HERE"
    
    if MY_API_KEY == "sk-proj-YOUR_API_KEY_HERE":
        print("Please replace MY_API_KEY with your actual OpenAI key in exam_parser_cloud.py")
        return
        
    json_output = process_document_with_cloud_api(sample_chaotic_text, api_key=MY_API_KEY)
    if json_output:
         print(json_output)

if __name__ == "__main__":
    main()
