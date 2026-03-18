import os
import io
import json
from typing import List, Dict, Any

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from pydantic import BaseModel, Field
from pypdf import PdfReader
from openai import OpenAI

app = FastAPI()
templates = Jinja2Templates(directory="templates")

api_key = ""
if not api_key:
    # Fail fast so you don't debug "None key" later
    raise RuntimeError("Missing OPENAI_API_KEY environment variable")

client = OpenAI(api_key=api_key)
MODEL = os.environ.get("OPENAI_MODEL", "gpt-5-mini-2025-08-07")


class Section(BaseModel):
    heading: str
    summary: List[str]


class KeyTerm(BaseModel):
    term: str
    definition: str


class Flashcard(BaseModel):
    q: str
    a: str


class MCQ(BaseModel):
    q: str
    choices: List[str] = Field(min_length=4, max_length=4)
    answer_index: int
    explanation: str


class Quiz(BaseModel):
    mcq: List[MCQ]
    short_answer: List[Dict[str, str]]


class StudyKit(BaseModel):
    title: str
    overview: List[str]
    sections: List[Section]
    key_terms: List[KeyTerm]
    flashcards: List[Flashcard]
    quiz: Quiz


def extract_pdf_text(pdf_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    parts: List[str] = []
    for page in reader.pages:
        txt = page.extract_text() or ""
        txt = txt.replace("\x00", "").strip()
        if txt:
            parts.append(txt)
    return "\n".join(parts).strip()


def clamp_text(text: str, max_chars: int = 30_000) -> str:
    text = (text or "").strip()
    return text[:max_chars] if len(text) > max_chars else text


def extract_json_object(raw: str) -> Any:
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    return json.loads(raw[start : end + 1])


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/study-kit")
async def create_study_kit(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF supported")

    pdf_bytes = await file.read()
    text = clamp_text(extract_pdf_text(pdf_bytes))

    if not text:
        raise HTTPException(
            status_code=422,
            detail="No text extracted (PDF may be scanned; OCR not implemented).",
        )

    system = """
You are a study assistant. Using ONLY the provided PDF text, create a study kit.

Return STRICT JSON only with this exact shape:
{
  "title": string,
  "overview": string[],
  "sections": [{"heading": string, "summary": string[]}],
  "key_terms": [{"term": string, "definition": string}],
  "flashcards": [{"q": string, "a": string}],
  "quiz": {
    "mcq": [{"q": string, "choices": [string,string,string,string], "answer_index": 0|1|2|3, "explanation": string}],
    "short_answer": [{"q": string, "ideal_answer": string}]
  }
}

Constraints:
- overview: 5 bullets
- sections: 3–5 sections
- key_terms: 8–12 items
- flashcards: 10–15 cards
- quiz: 5 MCQ + 2 short answer
- No markdown. No extra keys. No commentary.
""".strip()

    resp = client.responses.create(
        model=MODEL,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": f"PDF_TEXT:\n{text}"},
        ],
    )

    raw = getattr(resp, "output_text", None)
    if not raw:
        raw = json.dumps(resp.model_dump(), ensure_ascii=False)

    obj = extract_json_object(raw)
    if obj is None:
        return JSONResponse(
            status_code=502,
            content={"error": "Model did not return JSON", "raw": raw[:2000]},
        )

    # Validate shape
    kit = StudyKit.model_validate(obj)
    return kit.model_dump()