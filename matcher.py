
from pathlib import Path
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from resume_parser import extract_text_from_pdf
from text_cleaner import clean_text
from skill_extractor import analyze_skill_gap


def calculate_hybrid_score(skill_score, cosine_score, skill_weight=0.85, cosine_weight=0.15):
    """Combines exact skill overlap (85%) with TF-IDF context tie-breaker (15%)."""
    return round((skill_weight * skill_score) + (cosine_weight * cosine_score), 2)


def calculate_cosine_score(resume_text, jd_text):
    """Scores raw TF-IDF Cosine Similarity between one resume and one JD (0% to 100%)."""
    clean_resume = clean_text(resume_text)
    clean_jd = clean_text(jd_text)

    vectorizer = TfidfVectorizer(
        stop_words="english",
        token_pattern=r"(?u)\b\w+\b",
        ngram_range=(1, 2)
    )

    tfidf_matrix = vectorizer.fit_transform([clean_resume, clean_jd])

    similarity = cosine_similarity(
        tfidf_matrix.getrow(0),
        tfidf_matrix.getrow(1)
    )[0, 0]

    return round(float(similarity) * 100, 2)

def evaluate_resume(resume_text, jd_text, skill_weights=None):
    """Full 1-to-1 ATS report combining weighted skill gap and cosine similarity."""
    cosine_score = calculate_cosine_score(resume_text, jd_text)
    gap = analyze_skill_gap(resume_text, jd_text, skill_weights=skill_weights)
    hybrid_score = calculate_hybrid_score(gap["skill_score"], cosine_score)

    return {
        "hybrid_score": hybrid_score,
        "skill_score": gap["skill_score"],
        "cosine_score": cosine_score,
        "matched_skills": gap["matched_skills"],
        "missing_skills": gap["missing_skills"],
        "extra_skills": gap["extra_skills"],
    }


def rank_candidates(
    csv_path,
    jd_text,
    category="INFORMATION-TECHNOLOGY",
    top_n=5,
    skill_weights=None
):
    """Ranks Kaggle CSV resumes using the weighted 85/15 Hybrid Score."""
    df = pd.read_csv(csv_path)

    if category:
        df = df[df["Category"] == category].copy()
    else:
        df = df.copy()

    raw_resumes = df["Resume_str"].fillna("")
    df["clean_resume"] = raw_resumes.apply(clean_text)
    clean_jd = clean_text(jd_text)

    # 1. Batch TF-IDF Cosine Similarity
    vectorizer = TfidfVectorizer(
        stop_words="english",
        token_pattern=r"(?u)\b\w+\b",
        ngram_range=(1, 2)
    )
    all_docs = [clean_jd] + df["clean_resume"].tolist()
    tfidf_matrix = vectorizer.fit_transform(all_docs)

    jd_vector = tfidf_matrix.getrow(0)
    all_scores = cosine_similarity(tfidf_matrix, jd_vector).flatten()
    df["cosine_score"] = (all_scores[1:] * 100).round(2)

    # 2. Weighted Skill Gap Score for each candidate
    gap_reports = [
        analyze_skill_gap(text, jd_text, skill_weights=skill_weights)
        for text in raw_resumes
    ]
    df["skill_score"] = [r["skill_score"] for r in gap_reports]
    df["matched_skills"] = [", ".join(r["matched_skills"]) for r in gap_reports]

    # 3. Option B Hybrid Score (85% Weighted Skill + 15% Cosine)
    df["hybrid_score"] = [
        calculate_hybrid_score(s, c)
        for s, c in zip(df["skill_score"], df["cosine_score"])
    ]

    return df.sort_values(by="hybrid_score", ascending=False)[
        ["ID", "skill_score", "cosine_score", "hybrid_score", "matched_skills"]
    ].head(top_n)

if __name__ == "__main__":
    sample_jd = """
    Looking for a Backend & AI Software Engineer skilled in Python, SQL, PostgreSQL,
    REST APIs, FastAPI, Git, Linux, and Machine Learning (scikit-learn, pandas).
    Experience with C++, JavaScript, or cloud deployment is a plus.
    """

    # Must-haves get 2x weight; nice-to-haves (C++, JavaScript, Git, Linux, SQL) default to 1x
    core_weights = {
        "Python": 2,
        "FastAPI": 2,
        "PostgreSQL": 2,
        "REST API": 2,
        "Machine Learning": 2,
        "Scikit-Learn": 2,
        "Pandas": 2,
    }

    it_folder = Path("data/data/INFORMATION-TECHNOLOGY")
    first_pdf = next(it_folder.glob("*.pdf"))
    pdf_text = extract_text_from_pdf(first_pdf)
    report = evaluate_resume(pdf_text, sample_jd, skill_weights=core_weights)

    print(f"PDF Checked: {first_pdf.name}")
    print(
        f"Hybrid Score: {report['hybrid_score']}% "
        f"(Skill: {report['skill_score']}% | Cosine: {report['cosine_score']}%)"
    )
    print(f"Matched ({len(report['matched_skills'])}): {report['matched_skills']}")
    print(f"Missing ({len(report['missing_skills'])}): {report['missing_skills']}\n")

    print("Top 5 IT Candidates (Weighted 85/15 Hybrid Score):")
    top_candidates = rank_candidates(
        "Resume/Resume.csv",
        sample_jd,
        skill_weights=core_weights
    )
    print(top_candidates.to_string(index=False))