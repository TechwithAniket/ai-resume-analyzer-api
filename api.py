from typing import Optional
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from resume_parser import extract_text_from_bytes
from skill_extractor import extract_skills
from matcher import evaluate_resume

app = FastAPI(
    title="AI Resume Analyzer API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Safe for now only because allow_credentials=False
    allow_credentials=False,      # Do NOT flip to True while allow_origins is ["*"]
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

class AnalysisResponse(BaseModel):
    filename: str
    hybrid_score: float
    skill_score: float
    cosine_score: float
    weighted_must_haves: list[str]
    matched_skills: list[str]
    missing_skills: list[str]
    extra_skills: list[str]


@app.get("/")
def root():
    return {
        "message": "AI Resume Analyzer API is live",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "Resume Analyzer API is running"}


@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_resume(
    resume_pdf: UploadFile = File(...),
    jd_text: str = Form(...),
    must_have_skills: Optional[str] = Form(default=None),
):
    # Guardrail 1: Reject non-PDF uploads
    filename = resume_pdf.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only .pdf files are supported.",
        )

    # Guardrail 2: Reject blank job descriptions
    if not jd_text.strip():
        raise HTTPException(
            status_code=400,
            detail="Job description (jd_text) cannot be empty.",
        )

    # Read uploaded file bytes into RAM
    pdf_bytes = await resume_pdf.read()
    if not pdf_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded PDF file is empty.",
        )

    # Guardrail 3: Catch corrupted or unreadable PDFs
    try:
        resume_text = extract_text_from_bytes(pdf_bytes)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Could not parse PDF. The file may be corrupted or encrypted.",
        )

    # Guardrail 4: Catch scanned / image-only PDFs with zero extractable text
    if not resume_text.strip():
        raise HTTPException(
            status_code=422,
            detail="No readable text found in this PDF (scanned/image-only PDFs are not supported yet).",
        )

    # Normalize must-have skills using your existing alias-aware extractor
    skill_weights = {}
    if must_have_skills and must_have_skills.strip():
        canonical_core = extract_skills(must_have_skills)
        skill_weights = {skill: 2 for skill in canonical_core}

    # Run your Phase 1-4 ATS engine
    report = evaluate_resume(resume_text, jd_text, skill_weights=skill_weights)

    return {
        "filename": filename,
        "hybrid_score": report["hybrid_score"],
        "skill_score": report["skill_score"],
        "cosine_score": report["cosine_score"],
        "weighted_must_haves": sorted(skill_weights.keys()),
        "matched_skills": report["matched_skills"],
        "missing_skills": report["missing_skills"],
        "extra_skills": report["extra_skills"],
    }
