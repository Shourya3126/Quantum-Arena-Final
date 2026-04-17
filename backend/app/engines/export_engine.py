"""
Export Engine.

Compiles hydrated exams into perfectly formatted, non-metadata PDF or DOCX files.
"""
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors

from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH


def generate_exam_pdf(exam_dict: dict, blueprint_name: str) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=50, bottomMargin=50)
    
    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    section_style = ParagraphStyle(
        'SectionHeading', 
        parent=styles['Heading2'], 
        spaceBefore=20, 
        spaceAfter=10
    )
    body_style = styles["BodyText"]
    
    flowables = []
    
    # Header
    flowables.append(Paragraph(blueprint_name.upper(), title_style))
    flowables.append(Spacer(1, 20))
    
    # Sections
    sections = exam_dict.get("hydrated_sections", [])
    for sIdx, sec in enumerate(sections):
        letter = chr(65 + sIdx)
        flowables.append(Paragraph(f"SECTION {letter}", section_style))
        
        # We can't rely purely on exact blueprint names since it's an isolated dict here,
        # but the simple label SECTION A works for clean export.
        
        questions = sec.get("questions", [])
        for qIdx, q in enumerate(questions):
            text = q.get("question_text", "Missing Question Text")
            marks = q.get("marks", 0)
            
            # Using a Table for neat left alignment of question, right alignment of marks.
            # Columns: [Number, Text, Marks]
            q_num = Paragraph(f"<b>{qIdx + 1}.</b>", body_style)
            q_text = Paragraph(text, body_style)
            q_marks = Paragraph(f"<b>[{marks}]</b>", body_style)
            
            # Create a 3-column table: Number, Question, Marks
            t = Table(
                [[q_num, q_text, q_marks]], 
                colWidths=[30, 440, 45]
            )
            
            t.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('ALIGN', (2,0), (2,0), 'RIGHT'),
                ('LEFTPADDING', (0,0), (-1,-1), 0),
                ('RIGHTPADDING', (0,0), (-1,-1), 0),
                ('BOTTOMPADDING', (0,0), (-1,-1), 10),
            ]))
            
            flowables.append(t)
            flowables.append(Spacer(1, 10))
            
    doc.build(flowables)
    buffer.seek(0)
    return buffer


def generate_exam_docx(exam_dict: dict, blueprint_name: str) -> BytesIO:
    doc = Document()
    
    # Main Header
    heading = doc.add_heading(blueprint_name.upper(), 0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph() # Spacer
    
    sections = exam_dict.get("hydrated_sections", [])
    for sIdx, sec in enumerate(sections):
        letter = chr(65 + sIdx)
        doc.add_heading(f"SECTION {letter}", level=1)
        
        questions = sec.get("questions", [])
        
        for qIdx, q in enumerate(questions):
            text = q.get("question_text", "Missing Question Text")
            marks = q.get("marks", 0)
            
            # Using a two-column invisible table in Word allows right-aligning marks cleanly
            table = doc.add_table(rows=1, cols=2)
            table.autofit = False
            # Column 0: approx 5.5 inches for text. Column 1: approx 0.5 inches for marks.
            # docx table column widths can be tricky to set identically across clients, 
            # but a 90/10 split looks clean.
            table.columns[0].width = Inches(5.5)
            table.columns[1].width = Inches(0.5)
            
            row = table.rows[0]
            
            # Left cell: "1. Question text"
            left_p = row.cells[0].paragraphs[0]
            left_p.add_run(f"{qIdx + 1}. ").bold = True
            left_p.add_run(text)
            
            # Right cell: "[5]"
            right_p = row.cells[1].paragraphs[0]
            marks_run = right_p.add_run(f"[{marks}]")
            marks_run.bold = True
            right_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            
            doc.add_paragraph() # Add slight space between rows

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
