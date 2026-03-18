# 📚 PDF Study Kit Generator

A FastAPI web application that transforms PDF documents into comprehensive study materials using OpenAI's language models.

## Overview

Upload any PDF and get back a structured study kit containing an overview, section summaries, key terms, flashcards, and a quiz — all generated automatically from the document's content.

## Features

- **Section Summaries** — 3–5 structured sections with bullet-point breakdowns
- **Key Terms** — 8–12 vocabulary terms with definitions
- **Flashcards** — 10–15 Q&A cards for active recall
- **Quiz** — 5 multiple-choice questions + 2 short-answer questions with ideal answers
- **Overview** — 5-bullet executive summary of the document

## Tech Stack

- **Backend:** FastAPI + Pydantic
- **PDF Parsing:** pypdf
- **AI:** OpenAI API (`gpt-5-mini-2025-08-07` by default)
- **Templating:** Jinja2

## Requirements

- Python 3.9+
- An OpenAI API key

## Installation
```bash
pip install fastapi uvicorn pypdf openai pydantic jinja2 python-multipart
```

## Configuration

Set your OpenAI API key and (optionally) a custom model via environment variables:
```bash
export OPENAI_API_KEY=your-key-here
export OPENAI_MODEL=gpt-5-mini-2025-08-07   # optional, this is the default
```

> ⚠️ The app will raise a `RuntimeError` at startup if `OPENAI_API_KEY` is not set.

## Running the App
```bash
uvicorn main:app --reload
```

Then open [http://localhost:8000](http://localhost:8000) in your browser.

## Project Structure
```
.
├── main.py              # FastAPI app, routes, and AI logic
└── templates/
    └── index.html       # Upload UI (Jinja2 template)
```

## API

### `POST /api/study-kit`

Upload a PDF file and receive a structured study kit.

**Request:** `multipart/form-data` with a `file` field (PDF only)

**Response:**
```json
{
  "title": "string",
  "overview": ["string"],
  "sections": [{ "heading": "string", "summary": ["string"] }],
  "key_terms": [{ "term": "string", "definition": "string" }],
  "flashcards": [{ "q": "string", "a": "string" }],
  "quiz": {
    "mcq": [{ "q": "string", "choices": ["string", "..."], "answer_index": 0, "explanation": "string" }],
    "short_answer": [{ "q": "string", "ideal_answer": "string" }]
  }
}
```

**Error cases:**
- `400` — File is not a PDF
- `422` — No text could be extracted (e.g., scanned/image-only PDF)
- `502` — Model did not return valid JSON

## Limitations

- Text is clamped to 30,000 characters to stay within model context limits
- Scanned PDFs (image-based) are not supported — OCR is not implemented
- Only PDF uploads are accepted
