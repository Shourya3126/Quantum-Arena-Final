# 🎓 AI-Powered University Exam Paper Generator

## 📌 Overview

This project is an **AI-assisted exam paper generation system** designed to help universities and educators create high-quality, syllabus-aligned question papers efficiently.

It combines:

* Structured **question bank retrieval**
* Controlled **AI-based question generation**
* Strong **validation mechanisms**
* Full **human-in-the-loop control**

The system ensures that generated papers are:

* Academically valid
* Difficulty-balanced
* Customizable
* Reproducible

---

## 🚀 Key Features

### 1. Smart Exam Blueprint Extraction

* Upload exam pattern (PDF or text)
* Automatically extract:

  * Topics
  * Question types
  * Marks distribution
  * Difficulty levels

---

### 2. Editable Blueprint UI (Human-in-the-loop)

* Modify:

  * Number of questions
  * Difficulty distribution
  * Topic weightage
  * Question types
* Add constraints:

  * Must include / Must exclude
  * OR questions

---

### 3. Intelligent Question Selection Engine

* Retrieves questions from database using:

  * Difficulty matching
  * Bloom’s Taxonomy level
  * Topic priority
  * Past frequency

#### Scoring Formula (Example)

```
Score = w1*(Unasked Bonus)
      + w2*(Difficulty Match)
      + w3*(BT Level Match)
      + w4*(Topic Priority)
```

---

### 4. AI-Based Question Generation (Fallback Layer)

When database lacks sufficient questions:

* Generates new questions using LLM
* Ensures:

  * Structured format (JSON)
  * Controlled prompts
  * Academic alignment

Supports:

* Text questions
* Graphs (via Python matplotlib code)
* Diagrams (via structured prompts)

---

### 5. Validation Layer (Critical Component)

Every question passes through:

* Duplicate detection
* Difficulty verification
* Syllabus alignment check
* LLM-based validation

Outputs:

* Confidence score
* Quality flags

---

### 6. Exam Paper Assembly

* Formats paper into:

  * Sections (A, B, C…)
  * OR logic
  * Marks distribution
* Applies university templates

---

### 7. Review & Editing Interface

* Edit questions
* Delete / replace
* Regenerate specific questions

---

### 8. Export Options

* PDF
* Word document
* Google Forms (for MCQs)

---

### 9. Feedback & Learning System

* Teachers can rate questions
* Student performance data improves:

  * Difficulty calibration
  * Future selection accuracy

---

## 🏗️ System Architecture

### Core Layers:

1. Input Layer (PDF/Text upload)
2. Parsing Engine (OCR + NLP)
3. Blueprint Engine
4. Question Selection Engine
5. AI Generation Layer
6. Validation Layer
7. Assembly Engine
8. Output Layer
9. Feedback Loop

---

## 🧠 LLM Layer Responsibilities

The LLM is used in a **controlled and constrained manner**:

### 1. Question Generation

* Generates questions when DB is insufficient
* Uses structured prompts
* Outputs strict JSON

### 2. Asset Instructions

* Graphs → matplotlib code
* Diagrams → structured descriptions

### 3. Validation

* Checks correctness
* Validates difficulty level
* Flags ambiguity

⚠️ Important:
The LLM does **not decide logic** — it executes instructions defined by the system.

---

## 🗂️ Database Design

```
Subject
 └── Topic
      └── Subtopic
            └── Questions
```

### Question Metadata:

* Difficulty level
* Bloom’s Taxonomy level
* Times asked
* Marks
* Tags (concept/formula/etc.)
* Course outcome mapping

---

## ⚙️ Tech Stack (Suggested)

### Backend

* Python / Node.js
* FastAPI / Express

### AI/ML

* LLM APIs (OpenAI / open-source)
* NLP parsing (spaCy / transformers)

### Database

* PostgreSQL / MongoDB

### Frontend

* React.js

### Document Processing

* Tesseract OCR
* PDF parsers

---

## 🔁 Workflow Summary

1. Teacher uploads exam pattern
2. System extracts blueprint
3. Teacher customizes structure
4. System retrieves questions from DB
5. Missing questions → generated via AI
6. Validation layer ensures quality
7. Paper is assembled
8. Teacher reviews and edits
9. Export final paper
10. Feedback improves system over time

---

## ⚠️ Challenges & Solutions

### 1. PDF Parsing Issues

**Problem:** Unstructured formats
**Solution:** Hybrid OCR + rule-based parsing + manual override UI

---

### 2. LLM Reliability

**Problem:** Inconsistent outputs
**Solution:**

* Strict prompt templates
* JSON schema enforcement
* Validation layer

---

### 3. Question Quality Control

**Problem:** Incorrect or vague questions
**Solution:**

* Secondary LLM validation
* Confidence scoring
* Human review layer

---

### 4. Image Generation Complexity

**Problem:** Unreliable visuals
**Solution:**

* Use code-based graphs (matplotlib)
* Structured diagram prompts
* Avoid uncontrolled scraping

---

### 5. Repetition of Questions

**Problem:** Duplicate or repeated questions
**Solution:**

* Frequency tracking
* Anti-repetition filters

---

## 📈 Future Improvements

* Adaptive difficulty using student performance data
* Multi-language exam generation
* Voice-based question input
* Integration with LMS platforms
* Auto answer key + evaluation system

---

## 🎯 Use Cases

* Universities (semester exams)
* Colleges (internal assessments)
* Coaching institutes
* Online test platforms

---

## 🤝 Contribution

Contributions are welcome!
Feel free to open issues or submit pull requests.

---

## 📄 License

This project is licensed under the MIT License.

---

## 💡 One-Line Summary

> An intelligent, AI-assisted system that generates high-quality, customizable, and validated exam papers using a hybrid of structured retrieval and controlled generation.

---
