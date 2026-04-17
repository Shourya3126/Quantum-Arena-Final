import json
import re
import os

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
        raise ImportError("PyMuPDF (fitz) or pdfplumber is required to process PDF files. Run 'pip install PyMuPDF pdfplumber'.")
    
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
    # Remove extra whitespace
    text = re.sub(r'[ \t]+', ' ', text)
    # Normalize line breaks
    text = re.sub(r'\n+', '\n', text)
    # Remove leading/trailing spaces on each line
    text = '\n'.join(line.strip() for line in text.split('\n'))
    return text.strip()

def load_document(input_data):
    # If input is a valid PDF file path
    if isinstance(input_data, str) and os.path.isfile(input_data) and input_data.lower().endswith('.pdf'):
        text = extract_text_from_pdf(input_data)
    else:
        # Assuming input_data is a raw text string
        text = str(input_data)
    
    return clean_text(text)

def parse_sections(text):
    sections = []
    
    # regex to match "Section A", "Part B", "SECTION I", "PART II", etc.
    # also we might have a standalone "I", "II" as sections, but that can be risky unless there's a strong pattern.
    section_pattern = re.compile(r'(?im)^(?:Section|Part)[\s\-]+([A-Z0-9]+)[\.\:]?')
    
    matches = list(section_pattern.finditer(text))
    
    if not matches:
        # Default single section
        sections.append({
            "section_id": "A",
            "title": "Section A",
            "content": text
        })
    else:
        for i, match in enumerate(matches):
            start_pos = match.end()
            end_pos = matches[i+1].start() if i + 1 < len(matches) else len(text)
            
            section_id = match.group(1).upper()
            title = match.group(0).strip()
            content = text[start_pos:end_pos].strip()
            
            sections.append({
                "section_id": section_id,
                "title": title,
                "content": content
            })
            
    return sections

def extract_attempt_logic(section_text):
    word_to_num = {
        'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
        'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10
    }
    
    allPattern = re.compile(r'(?i)attempt\s+all')
    anyPattern = re.compile(r'(?i)(?:answer|attempt)\s+any\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)')
    
    if allPattern.search(section_text):
        return "all"
    
    match = anyPattern.search(section_text)
    if match:
        num_str = match.group(1).lower()
        return word_to_num.get(num_str, int(num_str) if num_str.isdigit() else None)
        
    return None

def extract_marks(section_text):
    
    # "Each question carries 5 marks"
    each_pattern = re.compile(r'(?i)each\s+question\s+carries\s+(\d+)\s+marks?')
    match1 = each_pattern.search(section_text)
    if match1:
        return int(match1.group(1))
        
    # "(5 x 4 = 20)"
    eqn_pattern = re.compile(r'\(\s*\d+\s*[xX*]\s*(\d+)\s*=\s*\d+\s*\)')
    match2 = eqn_pattern.search(section_text)
    if match2:
        return int(match2.group(1))
        
    # [5 Marks] or (5)
    bracket_pattern = re.compile(r'\[\s*(\d+)\s*(?:Marks?)?\s*\]|\(\s*(\d+)\s*(?:Marks?)?\s*\)', re.IGNORECASE)
    match3 = bracket_pattern.search(section_text)
    if match3:
        val = match3.group(1) or match3.group(2)
        if val:
            return int(val)
            
    return None

def extract_question_info(section_text):
    
    # Find lines that look like Q1. or 1. or 1)
    q_pattern = re.compile(r'(?m)^(?:Q\s*\.?|Question\s*)?\d+[\.\)\:]')
    questions = q_pattern.findall(section_text)
    total_q = len(questions) if questions else None
    
    or_pattern = re.compile(r'(?m)^\s*OR\s*$', re.IGNORECASE)
    has_or = bool(or_pattern.search(section_text))
    
    return total_q, has_or

def build_json_output(parsed_data):
    out_sections = []
    
    for sec in parsed_data:
        out_sections.append({
            "section_id": str(sec.get("section_id", "A")),
            "title": sec.get("title", f"Section {sec.get('section_id', 'A')}"),
            "type": None,
            "total_questions": sec.get("total_questions"),
            "attempt": sec.get("attempt"),
            "marks_per_question": sec.get("marks_per_question"),
            "difficulty_distribution": None,
            "constraints": {
                "must_include_topics": [],
                "must_exclude_topics": [],
                "allow_or_questions": sec.get("has_or", False)
            },
            "question_requirements": []
        })

    final_output = {
        "exam": {
            "duration_minutes": None,
            "total_marks": None,
            "instructions": []
        },
        "sections": out_sections
    }
    
    return json.dumps(final_output, indent=2)

def process_document(input_data):
    text = load_document(input_data)
    sections = parse_sections(text)
    
    parsed_sections = []
    for sec in sections:
        content = sec["content"]
        
        total_q, has_or = extract_question_info(content)
        attempt = extract_attempt_logic(content)
        marks = extract_marks(content)
        
        sec_data = {
            "section_id": sec["section_id"],
            "title": sec["title"],
            "total_questions": total_q,
            "attempt": attempt,
            "marks_per_question": marks,
            "has_or": has_or
        }
        parsed_sections.append(sec_data)
        
    return build_json_output(parsed_sections)

def main():
    # 1. Raw text input example
    sample_text = """
    UNIVERSITY EXAM
    Time: 3 Hours
    Max Marks: 100
    
    SECTION A
    Attempt all questions. Each question carries 2 marks.
    1. Define AI.
    2. What is Machine Learning?
    3. Explain neural networks.
    
    SECTION B
    Answer any TWO out of THREE.
    (2 x 10 = 20)
    Q4. Compare structured and unstructured data.
    OR
    Explain databases in detail.
    
    Q5. Discuss classification algorithms.
    Q6. What is a perceptron?
    """
    
    print("------- Raw Text Example -------")
    json_output_text = process_document(sample_text)
    print(json_output_text)
    
    # 2. PDF input example
    # For testing, you would pass a valid PDF path:
    # print("\n------- PDF Input Example -------")
    # json_output_pdf = process_document("sample_exam.pdf")
    # print(json_output_pdf)

if __name__ == "__main__":
    main()
