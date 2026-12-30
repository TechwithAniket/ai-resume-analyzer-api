# AI Resume Analyzer API

A modular Python and FastAPI backend that scores PDF resumes against job descriptions using a **weighted 85/15 hybrid matching engine** (canonical alias-aware skill gap scoring + TF-IDF cosine similarity). Built to solve a real weakness of flat keyword counters: bonus skills should not outrank core must-have requirements.

Deployed as a web service on Render with interactive Swagger UI documentation at `/docs`.

---

## Key Features

- **In-Memory PDF Parsing:** Reads uploaded `.pdf` files directly in RAM using `io.BytesIO` and `pypdf` without writing temporary files to disk.
- **Canonical Alias Dictionary (`SKILLS_DB`):** Normalizes technical synonyms, plurals, and shorthand (for example, `postgres` to `PostgreSQL`, `rest apis` to `REST API`, `ml` to `Machine Learning`, and `sklearn` to `Scikit-Learn`) before matching and weighting.
- **Weighted Skill Gap Scoring:** Allows callers to pass comma-separated `must_have_skills` that automatically receive **2x weight** while standard JD skills carry **1x weight**, ensuring core stack requirements drive the ranking.
- **15% TF-IDF Tie-Breaker:** Computes bigram-aware (`ngram_range=(1, 2)`) TF-IDF cosine similarity to break deadlocks between candidates who match identical skill counts.
- **API Input Guardrails:** Strict Pydantic response schema (`AnalysisResponse`) plus clean HTTP error handling (`400` for non-PDFs, blank inputs, or unreadable files; `422` for valid image-only/scanned PDFs with no extractable text).

---

## How the Scoring Engine Works

1. **Weighted Skill Gap Score (85%):**

```text
Weighted Skill Score = (Sum of matched JD skill weights / Sum of all JD skill weights) * 100
```

   - Skills passed in `must_have_skills` are normalized through `extract_skills()` (so aliases and duplicates are safely deduplicated) and assigned weight `2`.
   - All remaining skills extracted from the job description default to weight `1`.
   - Non-JD extra skills found on the resume are reported in `extra_skills` and do not inflate the score.

2. **TF-IDF Cosine Similarity (15%):**
   - Cleaned resume and JD texts are vectorized together with English stop-word removal and unigram/bigram extraction, returning similarity as a percentage (`0–100`).

3. **Hybrid Final Score:**

```text
Hybrid Score = (0.85 * Weighted Skill Score) + (0.15 * Cosine Similarity)
```

---

## Project Architecture

```text
ai-resume-analyzer-api/
├── api.py              # FastAPI app, Pydantic schemas, validation guardrails, routes
├── matcher.py          # TF-IDF cosine scoring, 85/15 hybrid engine, batch CSV ranker
├── resume_parser.py    # Disk and in-memory (io.BytesIO) PDF text extraction
├── skill_extractor.py  # Canonical SKILLS_DB alias extraction and weighted set-math gap logic
├── text_cleaner.py     # Text normalization pipeline before vectorization
├── requirements.txt    # Pinned core runtime dependencies
└── .gitignore          # Excludes local datasets, PDFs, venv, and cache files
```

| Module | Responsibility |
|---|---|
| `resume_parser.py` | Shared `_extract_pages()` helper feeding both `extract_text_from_pdf()` (local scripts) and `extract_text_from_bytes()` (HTTP uploads). |
| `text_cleaner.py` | Prepares raw resume and JD strings for consistent TF-IDF tokenization. |
| `skill_extractor.py` | Maps raw text variants to canonical skills and computes `matched_skills`, `missing_skills`, `extra_skills`, and `skill_score`. |
| `matcher.py` | Runs 1-to-1 evaluation (`evaluate_resume()`) and multi-candidate CSV ranking (`rank_candidates()`). |
| `api.py` | Exposes HTTP endpoints, handles `multipart/form-data` uploads, and enforces error guardrails. |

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
| `resume_pdf` | File (`.pdf`) | Yes | Candidate resume PDF |
| `jd_text` | String | Yes | Raw job description text |
| `must_have_skills` | String | No | Comma-separated core skills weighted `2x` (aliases supported, e.g., `python, fastapi, postgres, rest apis, ml, sklearn, pandas`) |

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
| `422 Unprocessable Entity` | PDF parsed structurally but contains no readable text (typically a scanned/image-only PDF) |

---

## Local Setup

1. Clone this repository from GitHub and move into the project directory:

```bash
cd ai-resume-analyzer-api
```

2. Create and activate a virtual environment (recommended), then install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the FastAPI server with Uvicorn:

```bash
uvicorn api:app --reload
```

4. Open `http://127.0.0.1:8000/docs` to upload a PDF and test `POST /analyze` interactively.

---

## Deployment (Render)

Configured as a **Python 3 Web Service** with:

- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn api:app --host 0.0.0.0 --port $PORT`

*Note: On Render's free tier, the service typically sleeps after ~15 minutes of inactivity, so the first request after a break usually takes ~30–50 seconds to wake up.*

---

## Known v1 Limitations

- **Skill-Taxonomy Blindness:** Because matching relies on explicit canonical keywords rather than semantic hierarchy, a candidate listing `Scikit-Learn`, `Pandas`, `NumPy`, and `NLP` still loses credit if the literal phrase `"Machine Learning"` does not appear in the resume (visible in the sample output above).
- **Lexical Similarity Only:** TF-IDF cosine similarity rewards exact token overlap and cannot infer semantic equivalents (such as `"cloud deployment"` matching `"AWS"` or `"Azure"`).
- **No OCR Support:** Image-only or scanned PDFs return `422` because `pypdf` extracts embedded text streams only.
- **Echoed Non-JD Must-Haves:** `weighted_must_haves` reflects all normalized skills entered in `must_have_skills` even if a term does not appear in `jd_text` (though scoring remains unaffected because gap calculation iterates strictly over JD skills).
- **Batch Ranking API Pending:** Multi-resume leaderboard ranking currently lives inside `matcher.py` (`rank_candidates()`) rather than an HTTP route.

---

## Roadmap (v2)

- **Minimal Web Frontend:** Clean drag-and-drop PDF upload UI with score breakdowns and CORS enabled in `api.py`.
- **`POST /rank` Endpoint:** Accept multiple PDF uploads and return a sorted candidate leaderboard over HTTP.
- **Semantic & Taxonomy Matching:** Add parent-skill inference (`Scikit-Learn` / `NLP` supporting `Machine Learning`) or upgrade cosine similarity to dense sentence embeddings.

---

## Author

**Aniket Sharma**  
B.Tech in Artificial Intelligence & Machine Learning  
Khalsa College of Engineering and Technology (IKGPTU), Amritsar
