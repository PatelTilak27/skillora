"""
tests/test_app.py — Simple unit tests grown phase by phase.
Run with: pytest -v
"""

import io
from docx import Document

from parser import (
    create_empty_profile,
    extract_skills,
    extract_text_from_file,
    normalize_profile,
    parse_resume_to_profile,
    profile_to_text,
)


def _make_sample_docx_bytes(lines):
    """Helper: create an in-memory .docx file with given paragraphs."""
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Phase 1 Tests: File Validation, Resume Parsing, spaCy Skills & Common Profile
# ---------------------------------------------------------------------------
def test_invalid_file_extension():
    text, err = extract_text_from_file(b"hello world", "resume.txt")
    assert text == ""
    assert err is not None and "Unsupported file type" in err


def test_empty_file():
    text, err = extract_text_from_file(b"", "resume.pdf")
    assert text == ""
    assert err is not None and "empty" in err.lower()


def test_corrupted_pdf():
    text, err = extract_text_from_file(b"not a real pdf binary", "broken.pdf")
    assert text == ""
    assert err is not None and "invalid or corrupted" in err.lower()


def test_corrupted_docx():
    text, err = extract_text_from_file(b"not a real docx zip", "broken.docx")
    assert text == ""
    assert err is not None and "invalid or corrupted" in err.lower()


def test_empty_docx():
    data = _make_sample_docx_bytes(["", "   "])
    text, err = extract_text_from_file(data, "blank.docx")
    assert text == ""
    assert err is not None and "empty" in err.lower()


def test_scanned_pdf_detection():
    # Minimal valid 1-page PDF with NO selectable text (simulates a scanned image PDF)
    minimal_pdf = (
        b"%PDF-1.4\n"
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >> endobj\n"
        b"xref\n0 4\n0000000000 65535 f \n"
        b"0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n"
        b"trailer << /Size 4 /Root 1 0 R >>\nstartxref\n190\n%%EOF"
    )
    text, err = extract_text_from_file(minimal_pdf, "scanned.pdf")
    assert text == ""
    assert err is not None and "scanned" in err.lower()


def test_spacy_skill_extraction_and_aliases():
    sample = (
        "Experienced with python, js, reactjs, ML, NLP, postgres, k8s, "
        "and strong communication skills. Also used C/C++ and Git."
    )
    skills = extract_skills(sample)
    for expected in [
        "Python",
        "JavaScript",
        "React",
        "Machine Learning",
        "Natural Language Processing",
        "PostgreSQL",
        "Kubernetes",
        "Communication",
        "C",
        "C++",
        "Git",
    ]:
        assert expected in skills, f"Expected '{expected}' in {skills}"


def test_parse_valid_docx_resume_to_common_profile():
    lines = [
        "Aarav Patel",
        "aarav.patel@example.com | +91 98765 43210",
        "Education",
        "B.Tech in Computer Science & Engineering, 2026",
        "Skills",
        "Python, SQL, React, Docker, ML, Git",
        "Experience",
        "Software Intern at TechCorp | May 2025 - Jul 2025",
        "- Built REST API using FastAPI and PostgreSQL",
        "Projects",
        "Skillora | Python, Streamlit, spaCy",
        "- Smart job matching and skill gap analysis web app",
        "Certifications",
        "- AWS Certified Cloud Practitioner",
    ]
    data = _make_sample_docx_bytes(lines)
    profile, err = parse_resume_to_profile(data, "aarav_resume.docx")

    assert err is None
    assert profile is not None
    assert profile["source"] == "resume"
    assert profile["name"] == "Aarav Patel"
    assert profile["email"] == "aarav.patel@example.com"
    assert profile["education"] == "B.Tech"
    assert profile["branch"] == "Computer Science & Engineering"
    assert profile["graduation_year"] == "2026"
    assert "Python" in profile["skills"]
    assert "Machine Learning" in profile["skills"]
    assert "FastAPI" in profile["skills"]
    assert len(profile["certifications"]) >= 1

    # Confirm common schema matches manual profile keys exactly
    manual = create_empty_profile("manual")
    assert set(profile.keys()) == set(manual.keys())

    # Confirm PII (name/email/phone) is excluded from profile_to_text()
    anon_text = profile_to_text(profile)
    assert "Aarav Patel" not in anon_text
    assert "aarav.patel@example.com" not in anon_text
    assert "98765" not in anon_text


def test_normalize_profile_deduplicates_skills():
    prof = normalize_profile({"source": "manual", "skills": ["Python", "python", " SQL ", ""]})
    assert prof["skills"] == ["Python", "SQL"]


# ---------------------------------------------------------------------------
# Data Science Step 1 Tests: Preprocessing Helpers
# ---------------------------------------------------------------------------
def test_preprocessing_helpers():
    from prepare_dataset import bucket_count, classify_job, clean_text, parse_skill_list

    # Cleaning mojibake, HTML tags & whitespace
    dirty = "<p>Weâ€™re hiring&nbsp;a&amp;great  <b>engineer</b>!</p>"
    assert clean_text(dirty) == "We're hiring a&great engineer!"

    # Skill list deduplication & trimming
    assert parse_skill_list("Python, python, SQL, , a, Docker") == ["Python", "SQL", "Docker"]

    # Domain classification
    assert classify_job("Senior Data Scientist - NLP") == "Data Science & AI"
    assert classify_job("Full Stack Software Engineer") == "Software & IT"
    assert classify_job("Registered Nurse - ICU") == "Healthcare"

    # Non-overlapping histogram bins
    ranges = [(1, 5, "1-5"), (6, 10, "6-10"), (11, None, "11+")]
    assert bucket_count(5, ranges) == "1-5"
    assert bucket_count(6, ranges) == "6-10"
    assert bucket_count(25, ranges) == "11+"


# ---------------------------------------------------------------------------
# Phase 2 Tests: Rule-Based Resume Score, Radar & Experience Timeline
# ---------------------------------------------------------------------------
def test_resume_score_empty_vs_strong_profile():
    from analyzer import calculate_resume_score

    empty_res = calculate_resume_score(create_empty_profile("manual"))
    assert empty_res["total_score"] == 0.0
    assert empty_res["grade"] == "Needs Work"
    assert sum(b["max_score"] for b in empty_res["breakdown"]) == 100

    strong_profile = normalize_profile(
        {
            "source": "manual",
            "name": "Riya Mehta",
            "education": "B.Tech",
            "branch": "Computer Science & Engineering",
            "graduation_year": "2026",
            "skills": [
                "Python", "SQL", "React", "Docker", "AWS",
                "Pandas", "Machine Learning", "Git", "Communication", "Teamwork",
            ],
            "experience": [
                {
                    "role": "Software Intern",
                    "company": "Acme Corp",
                    "start": "May 2025",
                    "end": "Jul 2025",
                    "details": "Built REST APIs and reduced query latency by 35% for 10k users.",
                },
                {
                    "role": "Data Intern",
                    "company": "DataLabs",
                    "start": "Jan 2026",
                    "end": "Present",
                    "details": "Developed Power BI dashboards and automated weekly ETL pipelines.",
                },
            ],
            "projects": [
                {"title": "Skillora", "tech": "Python, Streamlit", "description": "Job matcher and skill gap analyzer app with clear scoring."},
                {"title": "Churn Predictor", "tech": "Scikit-learn, Pandas", "description": "ML model predicting telecom customer churn with 89% accuracy."},
            ],
            "certifications": ["AWS Cloud Practitioner", "Google Data Analytics"],
            "preferred_industry": "Information Technology / Software",
            "preferred_role": "Data Scientist",
            "preferred_location": "Bengaluru",
        }
    )
    strong_res = calculate_resume_score(strong_profile)
    assert strong_res["total_score"] == 100.0
    assert strong_res["grade"] == "Excellent"


def test_role_comparison_and_radar():
    from analyzer import compare_skills_to_role, compute_category_radar

    skills = ["Python", "SQL", "Pandas", "NumPy", "Excel", "Communication"]
    comp = compare_skills_to_role(skills, "Data Analyst")
    assert "Python" in comp["matched_skills"]
    assert "Power BI" in comp["missing_skills"]
    assert 0 < comp["overlap_pct"] < 100

    radar = compute_category_radar(skills, "Data Analyst")
    assert len(radar["categories"]) == len(radar["user_scores"]) == len(radar["target_scores"])
    assert all(0 <= v <= 100 for v in radar["user_scores"])


def test_experience_timeline_parsing():
    from analyzer import build_experience_timeline

    tl = build_experience_timeline(
        [
            {"role": "Intern", "company": "XYZ", "start": "May 2025", "end": "Jul 2025", "details": "Worked on Python"},
            {"role": "Volunteer", "company": "Club", "start": "", "end": "", "details": "Organized hackathon"},
        ]
    )
    assert len(tl) == 2
    assert tl[0]["has_dates"] is True
    assert tl[0]["duration_months"] >= 2
    assert tl[1]["has_dates"] is False


# ---------------------------------------------------------------------------
# Phase 3 Tests: 60/40 Match Score, Skill Overlap & Fallback APIs
# ---------------------------------------------------------------------------
def test_match_score_formula_exact_60_40():
    from analyzer import calculate_match_score, compare_job_skills

    assert calculate_match_score(100, 100) == 100.0
    assert calculate_match_score(50, 100) == 70.0   # 0.6*50 + 0.4*100 = 30 + 40
    assert calculate_match_score(80, 25) == 58.0    # 0.6*80 + 0.4*25  = 48 + 10
    assert calculate_match_score(50, 100, skill_weight=0.5) == 75.0  # custom weight from Settings

    comp = compare_job_skills(["Python", "Communication"], ["Python", "Communication Skills", "SQL", "Docker"])
    assert len(comp["matched_skills"]) == 2
    assert len(comp["missing_skills"]) == 2
    assert comp["skill_overlap_pct"] == 50.0


def test_match_jobs_and_pasted_jd():
    from analyzer import compare_with_pasted_jd, match_jobs

    profile = normalize_profile(
        {
            "source": "manual",
            "skills": ["Python", "SQL", "Pandas", "Excel"],
            "preferred_role": "Data Analyst",
            "experience": [{"role": "Data Intern", "company": "ABC", "start": "2025", "end": "2025", "details": "Analyzed data using SQL and Python Pandas"}],
        }
    )
    jobs = [
        {
            "title": "Data Analyst",
            "company": "TestCo",
            "location": "Pune",
            "skills": ["Python", "SQL", "Pandas", "Power BI"],
            "description": "Analyze data using Python, SQL, Pandas, and build Power BI dashboards.",
        },
        {
            "title": "Registered Nurse",
            "company": "HealthCo",
            "location": "Delhi",
            "skills": ["Patient Care", "Nursing", "Clinical Documentation"],
            "description": "Provide hospital patient care and manage clinical nursing charts.",
        },
    ]
    ranked, engine = match_jobs(profile, jobs)
    assert len(ranked) == 2
    assert ranked[0]["title"] == "Data Analyst"
    assert ranked[0]["match_score"] > ranked[1]["match_score"]
    assert engine != ""

    jd_res = compare_with_pasted_jd(profile, "Hiring Data Analyst with Python, SQL, Tableau and Excel skills.")
    assert "Python" in jd_res["matched_skills"]
    assert "Tableau" in jd_res["missing_skills"]


# ---------------------------------------------------------------------------
# Phase 4 Tests: Gap Priority, What-If Simulator, Roadmap & PII Scrubbing
# ---------------------------------------------------------------------------
def test_gaps_simulator_and_roadmap():
    from analyzer import analyze_skill_gaps, generate_learning_roadmap, simulate_what_if
    from services import load_sample_data

    bundle = load_sample_data()
    profile = normalize_profile(
        {
            "source": "manual",
            "skills": ["Python", "SQL"],
            "preferred_role": "Data Analyst",
            "preferred_industry": "Data Science & AI",
        }
    )
    gaps = analyze_skill_gaps(profile, "Data Analyst", bundle["learning_resources"], bundle["sample_indian_jobs"])
    assert len(gaps) > 0
    assert gaps[0]["priority"] == "High"

    added = [gaps[0]["skill"], gaps[1]["skill"]]
    sim = simulate_what_if(profile, added, "Data Analyst", bundle["sample_indian_jobs"])
    assert sim["role_overlap_after"] > sim["role_overlap_before"]

    roadmap = generate_learning_roadmap(gaps[:4], hours_per_week=10)
    assert len(roadmap) >= 2
    assert all(w["hours"] <= 10 for w in roadmap)


def test_privacy_sanitizer_removes_pii():
    from services import sanitize_for_llm

    prof = normalize_profile(
        {
            "source": "resume",
            "name": "Secret Student",
            "email": "secret@example.com",
            "phone": "+91 99999 88888",
            "education": "B.Tech",
            "branch": "CSE",
            "skills": ["Python", "SQL"],
            "raw_text": "Confidential phone 99999 88888",
        }
    )
    safe = sanitize_for_llm(prof)
    blob = str(safe)
    assert "Secret Student" not in blob
    assert "secret@example.com" not in blob
    assert "99999" not in blob
    assert "Python" in safe["skills"]


# ---------------------------------------------------------------------------
# Phase 5 Tests: Salted Password Hashing, SQLite CRUD & PDF Exports
# ---------------------------------------------------------------------------
def test_password_hashing_and_sqlite_roundtrip(tmp_path, monkeypatch):
    import services

    monkeypatch.setattr(services, "DB_PATH", tmp_path / "test_skillora.db")
    monkeypatch.setattr(services, "DATA_DIR", tmp_path)

    # Password hash uses random salt -> two hashes of same pw differ
    h1 = services.hash_password("pass1234")
    h2 = services.hash_password("pass1234")
    assert h1 != h2
    assert services.verify_password("pass1234", h1) is True
    assert services.verify_password("wrong", h1) is False

    ok, _msg, uid = services.signup_user("student1", "secret123")
    assert ok is True and uid is not None

    ok_dup, _msg, _uid = services.signup_user("student1", "secret123")
    assert ok_dup is False

    ok_login, _msg, login_uid = services.login_user("student1", "secret123")
    assert ok_login is True and login_uid == uid

    prof = normalize_profile({"source": "manual", "name": "Test User", "skills": ["Python"]})
    services.save_user_profile(uid, prof)
    loaded = services.load_user_profile(uid)
    assert loaded["name"] == "Test User"

    services.delete_user_data(uid)
    assert services.load_user_profile(uid) is None
    ok_after, _msg, _uid = services.login_user("student1", "secret123")
    assert ok_after is False


def test_pdf_generation_report_and_resume():
    from analyzer import (
        analyze_skill_gaps,
        calculate_resume_score,
        compare_skills_to_role,
        compute_category_radar,
        generate_learning_roadmap,
    )
    from pdf_export import generate_analysis_report_pdf, generate_resume_pdf
    from services import load_sample_data

    profile = normalize_profile(
        {
            "source": "manual",
            "name": "Aarav Patel",
            "email": "aarav@example.com",
            "phone": "+91 98765 43210",
            "education": "B.Tech",
            "branch": "CSE",
            "graduation_year": "2026",
            "skills": ["Python", "SQL", "Pandas", "Git"],
            "experience": [{"role": "Intern", "company": "TechCo", "start": "May 2025", "end": "Jul 2025", "details": "Built SQL reports reducing delay by 20%."}],
            "projects": [{"title": "Skillora", "tech": "Python, Streamlit", "description": "Job match and skill gap analyzer."}],
            "certifications": ["AWS Cloud Practitioner"],
            "preferred_industry": "Data Science & AI",
            "preferred_role": "Data Analyst",
            "preferred_location": "Bengaluru",
        }
    )

    resume_bytes = generate_resume_pdf(profile)
    assert resume_bytes.startswith(b"%PDF")
    assert len(resume_bytes) > 1000

    score_res = calculate_resume_score(profile)
    role_comp = compare_skills_to_role(profile["skills"], "Data Analyst")
    radar = compute_category_radar(profile["skills"], "Data Analyst")
    bundle = load_sample_data()
    gaps = analyze_skill_gaps(profile, "Data Analyst", bundle["learning_resources"], bundle["sample_indian_jobs"])
    roadmap = generate_learning_roadmap(gaps[:3], 8)

    report_bytes, engine = generate_analysis_report_pdf(
        profile, score_res, role_comp, radar, bundle["sample_indian_jobs"][:3], gaps, roadmap, "Focus on SQL and Power BI."
    )
    assert report_bytes.startswith(b"%PDF")
    assert len(report_bytes) > 5000
    assert engine in {"Plotly + Kaleido", "Matplotlib (Fallback)"}
