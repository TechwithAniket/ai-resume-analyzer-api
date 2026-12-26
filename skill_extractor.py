from pathlib import Path
import re

from resume_parser import extract_text_from_pdf
from text_cleaner import clean_text

# Canonical skill name -> list of aliases to match
SKILLS_DB = {
    # Languages
    "Python": ["python"],
    "C": ["c"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "csharp"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript", "ts"],
    "SQL": ["sql"],
    "R": ["r"],

    # Backend, Web & Databases
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "Flask": ["flask"],
    "Node.js": ["node.js", "nodejs"],
    "React": ["react", "react.js", "reactjs"],
    "Next.js": ["next.js", "nextjs"],
    ".NET": [".net", "dotnet"],
    "REST API": ["rest api", "rest apis", "restful", "restful api", "restful apis"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "MongoDB": ["mongodb", "mongo"],
    "Oracle": ["oracle"],

    # AI & Data
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning", "dl"],
    "NLP": ["nlp", "natural language processing"],
    "Scikit-Learn": ["scikit-learn", "sklearn"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],

    # DevOps, Cloud & IT Infrastructure
    "Git": ["git", "github", "gitlab"],
    "Linux": ["linux", "ubuntu", "centos", "red hat"],
    "Docker": ["docker"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure", "microsoft azure"],
    "Active Directory": ["active directory"],
    "Windows Server": ["windows server"],
    "TCP/IP": ["tcp/ip", "tcp ip"],
    "DNS": ["dns"],
    "DHCP": ["dhcp"],
    "Cisco": ["cisco"],
    "VMware": ["vmware"],
    "Networking": ["networking", "network administration"],
    "Troubleshooting": ["troubleshooting"],
    "Help Desk": ["help desk", "helpdesk"],
}


def extract_skills(text, skills_db=SKILLS_DB):
    """Returns a set of canonical technical skills found in the text."""
    cleaned_text = clean_text(text)

    found_skills = {
        canonical_name
        for canonical_name, aliases in skills_db.items()
        if any(
            re.search(rf"\b{re.escape(clean_text(alias))}\b", cleaned_text)
            for alias in aliases
        )
    }
    return found_skills




def analyze_skill_gap(resume_text, jd_text, skills_db=SKILLS_DB, skill_weights=None):
    """Compares resume skills against JD skills using weighted set math."""
    if skill_weights is None:
        skill_weights = {}

    resume_skills = extract_skills(resume_text, skills_db)
    jd_skills = extract_skills(jd_text, skills_db)

    matched = resume_skills & jd_skills
    missing = jd_skills - resume_skills
    extra = resume_skills - jd_skills

    # Sum weights instead of raw counts (unlisted skills default to weight 1)
    total_weight = sum(skill_weights.get(skill, 1) for skill in jd_skills)
    matched_weight = sum(skill_weights.get(skill, 1) for skill in matched)

    if total_weight == 0:
        skill_score = 0.0
    else:
        skill_score = round((matched_weight / total_weight) * 100, 2)

    return {
        "skill_score": skill_score,
        "matched_skills": sorted(matched),
        "missing_skills": sorted(missing),
        "extra_skills": sorted(extra),
    }

if __name__ == "__main__":
    # 1. Edge-case sanity test (proves \b stops "Java" matching "JavaScript" and "C" matching "Excel")
    trap_text = "Skilled in JavaScript, Excel, C++, and Scikit-Learn."
    print("Trap Test Found:", sorted(extract_skills(trap_text)))
    print("-" * 50)

    # 2. Real Kaggle PDF test against the Backend/AI JD
    sample_jd = """
    Looking for a Backend & AI Software Engineer skilled in Python, SQL, PostgreSQL,
    REST API, FastAPI, Git, Linux, and Machine Learning (scikit-learn, pandas).
    Experience with C++, JavaScript, or AWS is a plus.
    """

    first_pdf = next(Path("data/data/INFORMATION-TECHNOLOGY").glob("*.pdf"))
    pdf_text = extract_text_from_pdf(first_pdf)

    report = analyze_skill_gap(pdf_text, sample_jd)

    print(f"PDF Checked: {first_pdf.name}")
    print(f"Skill Match Score: {report['skill_score']}%")
    print(f"Matched ({len(report['matched_skills'])}): {report['matched_skills']}")
    print(f"Missing ({len(report['missing_skills'])}): {report['missing_skills']}")
    print(f"Extra Candidate Skills: {report['extra_skills']}")