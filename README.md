# AI Resume Analyzer

A full-stack ATS resume analyzer built with a modular **Python + FastAPI** backend and a zero-framework **vanilla HTML/CSS/JS** frontend. Scores PDF resumes against job descriptions using a **weighted 85/15 hybrid matching engine** (canonical alias-aware skill gap scoring + TF-IDF bigram cosine similarity) so bonus skills never outrank core must-have requirements.

- **Live Web App (Vercel):** https://ai-resume-analyzer-api-frontend.vercel.app/
- **Backend Hosting:** Deployed on Render (Swagger UI available at `/docs`)

![AI Resume Analyzer UI](assets/preview.png)

---

## Key Features

### Backend (FastAPI + NLP Pipeline)
- **In-Memory PDF Parsing:** Reads uploaded `.pdf` files directly in RAM using `io.BytesIO` and `pypdf` without writing temporary files to disk.
- **Canonical Alias Dictionary (`SKILLS_DB`):** Normalizes technical synonyms, plurals, and shorthand (e.g., `postgres` → `PostgreSQL`, `rest apis` → `REST API`, `ml` → `Machine Learning`, `sklearn` → `Scikit-Learn`) before matching and weighting.
- **Weighted Skill Gap Scoring (2x Must-Haves):** Optional comma-separated `must_have_skills` carry **2x weight** while standard JD skills carry **1x weight**.
- **15% TF-IDF Tie-Breaker:** Computes bigram-aware (`ngram_range=(1, 2)`) TF-IDF cosine similarity to break ties between candidates matching similar skill counts.
- **Strict API Guardrails & CORS:** Pydantic response schema (`AnalysisResponse`), `CORSMiddleware` configured for production origins, and clear HTTP error responses (`400` for non-PDF/corrupted/blank inputs; `422` for image-only/scanned PDFs with no extractable text).

### Frontend (Vanilla HTML / CSS / JS)
- **Zero-Framework Footprint:** Built without build tools or heavy dependencies—uses native `FormData`, `fetch`, and safe DOM rendering (`textContent` / `replaceChildren`).
- **Drag-and-Drop PDF Upload:** Client-side `.pdf` validation plus keyboard-accessible file selection.
- **Cold-Start UX Handling:** Automatically displays a status notice if Render's free-tier backend takes ~30–50 seconds to wake from sleep.
- **Visual Match Report:** Animated score progress bars (`Hybrid`, `Weighted Skill`, `TF-IDF Cosine`) and color-coded skill chips for must-haves, matched, missing, and extra skills.

---

## How the Scoring Engine Works

1. **Weighted Skill Gap Score (85%):**

```text
Weighted Skill Score = (Sum of matched JD skill weights / Sum of all JD skill weights) * 100
```

   - `must_have_skills` are normalized through `extract_skills()` (deduplicating aliases) and assigned weight `2`.
   - All remaining JD skills default to weight `1`.
   - Extra resume skills outside the JD are returned in `extra_skills` without inflating the score.

2. **TF-IDF Cosine Similarity (15%):**
   - Cleaned resume and JD texts are vectorized together using English stop-word removal and unigram/bigram extraction (`0–100%`).

3. **Hybrid Final Score:**

```text
Hybrid Score = (0.85 * Weighted Skill Score) + (0.15 * Cosine Similarity)
```

---

## Project Architecture

```text
ai-resume-analyzer-api/
├── api.py                  # FastAPI app, CORSMiddleware, Pydantic schemas, HTTP guardrails
├── matcher.py              # TF-IDF cosine scoring, 85/15 hybrid engine, batch CSV ranker
├── resume_parser.py        # Disk and in-memory (io.BytesIO) PDF text extraction
├── skill_extractor.py      # Canonical SKILLS_DB alias extraction and weighted gap math
├── text_cleaner.py         # Text normalization pipeline before vectorization
├── requirements.txt        # Pinned Python dependencies
├── frontend/
│   ├── index.html          # Semantic upload form and Match Report layout
│   ├── style.css           # Dark-slate UI design system and responsive layout
│   └── app.js              # Drag-and-drop handling, FormData fetch, error/cold-start states
├── assets/
│   └── preview.png         # Match Report UI screenshot
└── .gitignore              # Excludes local datasets, PDFs, venv, and cache files
```

---

## API Reference

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/` | Root status response pointing to `/docs` and `/health` |
| `GET` | `/health` | Service health check |
| `POST` | `/analyze` | Scores an uploaded PDF resume against a job description |

### `POST /analyze` Parameters (`multipart/form-data`)

| Field | Type | Required | Description |
|---|---|---|---|
| `resume_pdf` | File (`.pdf`) | Yes | Candidate resume PDF (embedded text) |
| `jd_text` | String | Yes | Raw job description text |
| `must_have_skills` | String | No | Comma-separated core skills weighted `2x` (aliases supported) |

### Sample `200 OK` Response

Tested with a Backend & AI Engineer sample PDF and `must_have_skills`: `python, fastapi, postgres, rest apis, ml, sklearn, pandas`:

```json
{
  "filename": "Sample Backend & AI Engineer Resume.pdf",
  "hybrid_score": 71.21,
  "skill_score": 80,
  "cosine_score": 21.39,
  "weighted_must_haves": [
    "FastAPI",
    "Machine Learning",
    "Pandas",
    "PostgreSQL",
    "Python",
    "REST API",
    "Scikit-Learn"
  ],
  "matched_skills": [
    "AWS",
    "FastAPI",
    "Git",
    "Linux",
    "Pandas",
    "PostgreSQL",
    "Python",
    "REST API",
    "SQL",
    "Scikit-Learn"
  ],
  "missing_skills": [
    "C++",
    "JavaScript",
    "Machine Learning"
  ],
  "extra_skills": [
    "Docker",
    "MySQL",
    "NLP",
    "NumPy"
  ]
}
```

### Error Responses

| Status Code | Condition |
|---|---|
| `400 Bad Request` | Uploaded file is not `.pdf`, file is empty, `jd_text` is blank, or PDF is corrupted/encrypted |
| `422 Unprocessable Entity` | PDF parsed structurally but contains no extractable text (typically a scanned/image-only PDF) |

---

## Local Setup

1. **Install backend dependencies and start FastAPI (Terminal 1):**

```bash
pip install -r requirements.txt
uvicorn api:app --reload
```

   API runs at `http://127.0.0.1:8000` (Swagger UI at `/docs`).

2. **Point `frontend/app.js` to local API (optional for local backend testing):**
   Set `API_BASE_URL` to `"http://127.0.0.1:8000"`.

3. **Serve the frontend over HTTP (Terminal 2):**

```bash
cd frontend
python -m http.server 5500 --bind 127.0.0.1
```

   Open `http://127.0.0.1:5500` in your browser.

---

## Deployment

- **Backend (Render Python 3 Web Service):**
  - **Build Command:** `pip install -r requirements.txt`
  - **Start Command:** `uvicorn api:app --host 0.0.0.0 --port $PORT`
  - *Note:* Render's free tier sleeps after ~15 minutes of inactivity, so the first request after idle takes ~30–50 seconds to wake up.
- **Frontend (Vercel Static Hosting):**
  - Deployed directly from the `frontend/` root directory with Framework Preset set to **Other** (no build step required).

---

## Known v1 Limitations

- **Skill-Taxonomy Blindness:** Matching is strictly lexical right now—listing `Scikit-Learn`, `Pandas`, `NumPy`, and `NLP` will not automatically satisfy `"Machine Learning"` unless that literal phrase appears on the resume.
- **No Semantic Embeddings Yet:** TF-IDF rewards exact token overlap and cannot infer semantic equivalents (e.g., `"cloud deployment"` → `"AWS"`).
- **No OCR Fallback:** Image-only or Canva-flattened PDFs return `422` because `pypdf` extracts embedded text streams only (also a useful check for real-world ATS readability).
- **Batch Ranking API Pending:** Multi-resume CSV ranking (`rank_candidates()`) currently lives inside `matcher.py` rather than an HTTP endpoint.

---

## Roadmap (v2)

- **`POST /rank` Batch Endpoint:** Accept multiple PDF uploads and return a sorted candidate leaderboard over HTTP.
- **Semantic & Taxonomy Matching:** Add parent-skill inference (`Scikit-Learn` / `NLP` supporting `Machine Learning`) or upgrade lexical similarity to dense sentence embeddings.
- **Optional OCR Fallback:** Flag scanned PDFs while offering an optional text-extraction fallback.

---

## Author

**Aniket Sharma**  
B.Tech in Artificial Intelligence & Machine Learning  
Khalsa College of Engineering and Technology (IKGPTU), Amritsar
