"""
analyzer.py — Skillora's Own Rule-Based Scoring, Matching, Gaps & Roadmap Engine.

NO LLM is ever used for scoring or matching! Every score is 100% transparent,
repeatable, and easy to explain in your viva.

Phase 2 (implemented now):
  - Rule-based Resume Score (0–100 points) with documented rubric & tips
  - Skill Category Coverage (for Radar Chart)
  - Matched vs. Missing Skills vs. Target Role Benchmark
  - Experience Timeline parser (handles "May 2025", "2024", "Present", etc.)

Phases 3 & 4 will add right below:
  - Sentence Transformers similarity (all-MiniLM-L6-v2)
  - Match Score = 60% skill overlap + 40% text similarity
  - Prioritized skill gap analyzer + what-if simulator + week-by-week roadmap
"""

from __future__ import annotations

import datetime as dt
import re
from typing import Any, Dict, List, Tuple

from parser import extract_skills, get_skill_category_map, load_skills_catalog, profile_to_text


# ---------------------------------------------------------------------------
# 1. Documented Resume Scoring Rules (Total = 100 Points)
# ---------------------------------------------------------------------------
RESUME_SCORE_RULES = {
    "Skills & Breadth": 25,
    "Experience Depth": 25,
    "Projects & Practical Work": 20,
    "Education & Branch": 15,
    "Certifications": 10,
    "Profile Completeness": 5,
}

ACTION_VERBS = {
    "built", "developed", "designed", "implemented", "created", "led", "managed",
    "optimized", "improved", "reduced", "increased", "automated", "deployed",
    "analyzed", "engineered", "integrated", "launched", "delivered", "achieved",
    "trained", "architected", "streamlined", "tested", "mentored", "collaborated",
}

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def _score_grade(total: float) -> str:
    """Convert numeric score (0–100) into a friendly label."""
    if total >= 85:
        return "Excellent"
    if total >= 70:
        return "Strong"
    if total >= 50:
        return "Good"
    return "Needs Work"


def calculate_resume_score(profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculate a transparent 0–100 Resume Score using simple documented rules.

    Breakdown (100 points total):
      1. Skills & Breadth (25 pts):
         - Up to 15 pts for number of skills (1.5 pts each, capped at 10 skills)
         - Up to 10 pts for category diversity (2.5 pts per category, capped at 4)
      2. Experience Depth (25 pts):
         - Up to 12 pts for entries (6 pts each, max 2)
         - Up to 7 pts for clear role summaries / details
         - Up to 6 pts for action verbs or measurable numbers/percentages
      3. Projects & Practical Work (20 pts):
         - Up to 10 pts for project entries (5 pts each, max 2)
         - Up to 5 pts for listing technologies used
         - Up to 5 pts for clear project descriptions
      4. Education & Branch (15 pts):
         - Degree (7 pts) + Branch (5 pts) + Graduation Year (3 pts)
      5. Certifications (10 pts):
         - 5 pts each, capped at 2 certifications
      6. Profile Completeness (5 pts):
         - Preferred Industry (2 pts) + Target Role (2 pts) + Location (1 pt)
    """
    catalog = load_skills_catalog()
    cat_map = get_skill_category_map(catalog)

    skills: List[str] = profile.get("skills", []) or []
    experience: List[Dict[str, str]] = profile.get("experience", []) or []
    projects: List[Dict[str, str]] = profile.get("projects", []) or []
    certifications: List[str] = profile.get("certifications", []) or []

    # --- 1. Skills & Breadth (25 pts) ---
    skill_count_pts = min(len(skills) * 1.5, 15.0)
    unique_cats = {cat_map.get(s.lower(), "Other") for s in skills}
    cat_diversity_pts = min(len(unique_cats) * 2.5, 10.0)
    skills_score = round(skill_count_pts + cat_diversity_pts, 1)
    if len(skills) < 6:
        skills_tip = "Add more relevant skills (aim for 8–12 across 3–4 categories)."
    elif len(unique_cats) < 4:
        skills_tip = "Great count! Add skills from another category (e.g., Cloud, DB, or Soft Skills)."
    else:
        skills_tip = "Strong skill count and broad category coverage!"

    # --- 2. Experience Depth (25 pts) ---
    exp_count_pts = min(len(experience) * 6.0, 12.0)
    detailed_exp = [e for e in experience if len((e.get("details") or "").split()) >= 5]
    exp_detail_pts = min(len(detailed_exp) * 3.5, 7.0)

    exp_blob = " ".join((e.get("details") or "") for e in experience).lower()
    has_numbers = bool(re.search(r"\b\d+(\.\d+)?\s*(%|x|\+|k|m|hrs?|hours?|days?|users?|clients?)\b", exp_blob))
    has_action_verb = any(re.search(rf"\b{v}\b", exp_blob) for v in ACTION_VERBS)
    exp_impact_pts = (3.0 if has_numbers else 0.0) + (3.0 if has_action_verb else 0.0)
    exp_score = round(exp_count_pts + exp_detail_pts + exp_impact_pts, 1)
    if not experience:
        exp_tip = "Add internships, part-time roles, freelance work, or college club leadership."
    elif not has_numbers or not has_action_verb:
        exp_tip = "Use action verbs (built, led, reduced) and numbers (e.g., '30% faster')."
    else:
        exp_tip = "Solid experience with clear action verbs and measurable impact!"

    # --- 3. Projects & Practical Work (20 pts) ---
    proj_count_pts = min(len(projects) * 5.0, 10.0)
    proj_tech_pts = 5.0 if sum(1 for p in projects if (p.get("tech") or "").strip()) >= 2 else (
        2.5 if any((p.get("tech") or "").strip() for p in projects) else 0.0
    )
    proj_desc_pts = 5.0 if sum(1 for p in projects if len((p.get("description") or "").split()) >= 6) >= 2 else (
        2.5 if any(len((p.get("description") or "").split()) >= 6 for p in projects) else 0.0
    )
    proj_score = round(proj_count_pts + proj_tech_pts + proj_desc_pts, 1)
    if len(projects) < 2:
        proj_tip = "Add at least 2 strong projects with tech stack and short outcome description."
    elif proj_tech_pts < 5 or proj_desc_pts < 5:
        proj_tip = "Include technologies used and a 1–2 line summary for every project."
    else:
        proj_tip = "Excellent hands-on project portfolio!"

    # --- 4. Education & Branch (15 pts) ---
    edu_pts = 7.0 if (profile.get("education") or "").strip() else 0.0
    branch_pts = 5.0 if (profile.get("branch") or "").strip() else 0.0
    year_pts = 3.0 if (profile.get("graduation_year") or "").strip() else 0.0
    edu_score = round(edu_pts + branch_pts + year_pts, 1)
    edu_tip = (
        "Education section is complete!"
        if edu_score == 15
        else "Fill in your degree, branch/major, and graduation year."
    )

    # --- 5. Certifications (10 pts) ---
    cert_score = round(min(len(certifications) * 5.0, 10.0), 1)
    cert_tip = (
        "Strong certification support!"
        if cert_score == 10
        else "Add 1–2 recognized certifications (e.g., AWS, Google, Coursera, NPTEL)."
    )

    # --- 6. Profile Completeness (5 pts) ---
    comp_score = round(
        (2.0 if (profile.get("preferred_industry") or "").strip() else 0.0)
        + (2.0 if (profile.get("preferred_role") or "").strip() else 0.0)
        + (1.0 if (profile.get("preferred_location") or "").strip() else 0.0),
        1,
    )
    comp_tip = (
        "Career preferences are complete!"
        if comp_score == 5
        else "Set your preferred industry, target role, and preferred location."
    )

    breakdown = [
        {"section": "Skills & Breadth", "score": skills_score, "max_score": 25, "tip": skills_tip},
        {"section": "Experience Depth", "score": exp_score, "max_score": 25, "tip": exp_tip},
        {"section": "Projects & Practical Work", "score": proj_score, "max_score": 20, "tip": proj_tip},
        {"section": "Education & Branch", "score": edu_score, "max_score": 15, "tip": edu_tip},
        {"section": "Certifications", "score": cert_score, "max_score": 10, "tip": cert_tip},
        {"section": "Profile Completeness", "score": comp_score, "max_score": 5, "tip": comp_tip},
    ]

    total = round(sum(item["score"] for item in breakdown), 1)
    return {
        "total_score": total,
        "max_score": 100,
        "grade": _score_grade(total),
        "breakdown": breakdown,
        "categories_covered": sorted(unique_cats),
    }


# ---------------------------------------------------------------------------
# 2. Matched vs. Missing Skills & Radar Chart Data (vs. Target Role)
# ---------------------------------------------------------------------------
def compare_skills_to_role(user_skills: List[str], target_role: str) -> Dict[str, Any]:
    """
    Compare a student's skills against the benchmark list for `target_role`
    (from data/skills.json). Case-insensitive comparison.
    """
    catalog = load_skills_catalog()
    benchmarks = catalog.get("role_benchmarks", {})
    required_skills = benchmarks.get(target_role, [])

    user_lower = {s.strip().lower() for s in user_skills if s and s.strip()}
    matched = [req for req in required_skills if req.lower() in user_lower]
    missing = [req for req in required_skills if req.lower() not in user_lower]

    overlap_pct = round((len(matched) / len(required_skills)) * 100, 1) if required_skills else 0.0

    # Extra skills user has beyond the role benchmark
    req_lower = {r.lower() for r in required_skills}
    bonus = [s for s in user_skills if s.strip().lower() not in req_lower]

    return {
        "target_role": target_role,
        "required_skills": required_skills,
        "matched_skills": matched,
        "missing_skills": missing,
        "bonus_skills": bonus,
        "overlap_pct": overlap_pct,
    }


def compute_category_radar(user_skills: List[str], target_role: str) -> Dict[str, List]:
    """
    Compute 0–100% category scores for the Plotly Skill Radar Chart:
    - Shows the student's skill strength in key categories
    - Shows the Target Role's required coverage for side-by-side comparison
    """
    catalog = load_skills_catalog()
    cat_map = get_skill_category_map(catalog)
    role_skills = catalog.get("role_benchmarks", {}).get(target_role, [])

    # Focus radar on the categories relevant to the target role + user's skills
    user_cat_counts: Dict[str, int] = {}
    for sk in user_skills:
        cat = cat_map.get(sk.lower(), "Other")
        if cat != "Other":
            user_cat_counts[cat] = user_cat_counts.get(cat, 0) + 1

    role_cat_counts: Dict[str, int] = {}
    for sk in role_skills:
        cat = cat_map.get(sk.lower(), "Other")
        if cat != "Other":
            role_cat_counts[cat] = role_cat_counts.get(cat, 0) + 1

    # Always show a clean 5–7 axis radar (never empty or cramped)
    all_relevant = list(dict.fromkeys(list(role_cat_counts.keys()) + list(user_cat_counts.keys())))
    default_axes = [
        "Programming Languages",
        "Web & App Development",
        "Data Science & AI",
        "Databases",
        "Cloud & DevOps",
        "Soft Skills",
    ]
    for axis in default_axes:
        if len(all_relevant) >= 6:
            break
        if axis not in all_relevant:
            all_relevant.append(axis)
    axes = all_relevant[:7]

    user_lower = {s.lower() for s in user_skills}
    user_scores: List[float] = []
    target_scores: List[float] = []

    for cat in axes:
        req_in_cat = [sk for sk in role_skills if cat_map.get(sk.lower()) == cat]
        if req_in_cat:
            # Score is % of role-expected skills in this category the student has
            hit = sum(1 for sk in req_in_cat if sk.lower() in user_lower)
            user_scores.append(round((hit / len(req_in_cat)) * 100, 1))
            target_scores.append(100.0)
        else:
            # Bonus category not strictly required by target role: scale 3 skills = 100%
            bonus_hits = user_cat_counts.get(cat, 0)
            user_scores.append(round(min(bonus_hits / 3.0, 1.0) * 100, 1))
            target_scores.append(35.0)  # Gentle baseline indicator

    # Short readable labels for radar axes
    short_labels = {
        "Programming Languages": "Languages",
        "Web & App Development": "Web / App",
        "Data Science & AI": "Data & AI",
        "Cloud & DevOps": "Cloud & DevOps",
        "Cybersecurity & Networking": "Security",
        "Design & Product": "Design",
        "Business, Finance & Marketing": "Business",
        "Core Engineering": "Core Engg.",
    }
    return {
        "categories": [short_labels.get(c, c) for c in axes],
        "user_scores": user_scores,
        "target_scores": target_scores,
    }


# ---------------------------------------------------------------------------
# 3. Experience Timeline Parser (for Plotly Gantt / Timeline Chart)
# ---------------------------------------------------------------------------
def _parse_single_date(raw: str, is_end: bool = False) -> Tuple[dt.date | None, bool]:
    """
    Parse flexible date strings like 'May 2025', '2024', 'Present', 'Current'.
    Returns (date_obj_or_None, is_approximate).
    """
    if not raw or not raw.strip():
        return None, True
    text = raw.strip().lower()
    if text in {"present", "current", "now", "ongoing", "till date"}:
        return dt.date.today(), False

    # Try "Month YYYY" (e.g., "May 2025", "Sept 2024")
    m = re.search(r"([a-z]+)\s*,?\s*(\d{4})", text)
    if m and m.group(1) in MONTH_MAP:
        month = MONTH_MAP[m.group(1)]
        year = int(m.group(2))
        day = 28 if is_end else 1
        return dt.date(year, month, day), False

    # Try "MM/YYYY" or "YYYY-MM"
    m2 = re.search(r"(\d{1,2})[/\-](\d{4})", text)
    if m2:
        month, year = int(m2.group(1)), int(m2.group(2))
        if 1 <= month <= 12:
            return dt.date(year, month, 28 if is_end else 1), False

    m3 = re.search(r"(\d{4})[/\-](\d{1,2})", text)
    if m3:
        year, month = int(m3.group(1)), int(m3.group(2))
        if 1 <= month <= 12:
            return dt.date(year, month, 28 if is_end else 1), False

    # Try plain year "2024"
    m4 = re.search(r"\b(19\d{2}|20\d{2})\b", text)
    if m4:
        year = int(m4.group(1))
        return dt.date(year, 12 if is_end else 1, 28 if is_end else 1), True

    return None, True


def build_experience_timeline(experience: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """
    Convert profile experience entries into dated records ready for Plotly
    `px.timeline()`. Entries missing valid dates still get returned with
    `has_dates=False` so the UI can display them cleanly as cards.
    """
    records: List[Dict[str, Any]] = []
    for idx, exp in enumerate(experience or []):
        role = (exp.get("role") or "").strip() or f"Experience #{idx + 1}"
        company = (exp.get("company") or "").strip() or "Organization"
        start_raw = (exp.get("start") or "").strip()
        end_raw = (exp.get("end") or "").strip()
        details = (exp.get("details") or "").strip()

        start_dt, _ = _parse_single_date(start_raw, is_end=False)
        end_dt, _ = _parse_single_date(end_raw, is_end=True)

        if start_dt and not end_dt:
            end_dt = dt.date.today() if end_raw.lower() in {"", "present", "current"} else start_dt + dt.timedelta(days=90)
        if start_dt and end_dt and end_dt <= start_dt:
            end_dt = start_dt + dt.timedelta(days=60)

        duration_months = 0
        if start_dt and end_dt:
            duration_months = max(1, round((end_dt - start_dt).days / 30.4))

        records.append(
            {
                "label": f"{role} @ {company}",
                "role": role,
                "company": company,
                "start_label": start_raw or "N/A",
                "end_label": end_raw or "N/A",
                "start_date": start_dt,
                "end_date": end_dt,
                "duration_months": duration_months,
                "details": details,
                "has_dates": bool(start_dt and end_dt),
            }
        )
    return records


# ---------------------------------------------------------------------------
# 4. PHASE 3: Text Similarity + 60/40 Explainable Match Score
# ---------------------------------------------------------------------------
MATCH_SKILL_WEIGHT = 0.60
MATCH_TEXT_WEIGHT = 0.40

_ST_MODEL = None
_ST_TRIED = False


def _get_sentence_model():
    """
    Lazily load SentenceTransformer('all-MiniLM-L6-v2').
    Returns None if sentence-transformers/torch isn't installed or fails to load,
    allowing clean fallback to scikit-learn TF-IDF cosine similarity.
    """
    global _ST_MODEL, _ST_TRIED
    if _ST_TRIED:
        return _ST_MODEL
    _ST_TRIED = True
    try:
        from sentence_transformers import SentenceTransformer

        _ST_MODEL = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    except Exception:
        _ST_MODEL = None
    return _ST_MODEL


def compute_text_similarities(profile_text: str, job_texts: List[str]) -> Tuple[List[float], str]:
    """
    Compute 0–100% text similarity between a user profile and a list of jobs.

    Primary engine: Sentence Transformers (`all-MiniLM-L6-v2`, `.similarity()`).
    Fallback engine: scikit-learn TF-IDF cosine similarity (labeled clearly in UI).
    """
    if not job_texts:
        return [], "None"
    clean_prof = (profile_text or "").strip()
    if not clean_prof:
        return [0.0] * len(job_texts), "Empty Profile"

    model = _get_sentence_model()
    if model is not None:
        prof_emb = model.encode([clean_prof])
        job_embs = model.encode(job_texts)
        sim_matrix = model.similarity(prof_emb, job_embs)
        scores = []
        for val in sim_matrix[0]:
            pct = max(0.0, min(1.0, float(val))) * 100.0
            scores.append(round(pct, 1))
        return scores, "Sentence Transformers (all-MiniLM-L6-v2)"

    # Clean, explainable fallback when torch / sentence-transformers is unavailable
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    corpus = [clean_prof] + [t or "" for t in job_texts]
    vec = TfidfVectorizer(stop_words="english", max_features=4000, ngram_range=(1, 2))
    matrix = vec.fit_transform(corpus)
    sims = cosine_similarity(matrix[0:1], matrix[1:])[0]
    scores = [round(max(0.0, min(1.0, float(s))) * 100.0, 1) for s in sims]
    return scores, "TF-IDF Cosine Similarity (Fallback — Sentence Transformers unavailable)"


def _normalize_skill_token(skill: str) -> str:
    """Normalize common raw LinkedIn dataset variations (e.g., 'Communication Skills' -> 'communication')."""
    s = (skill or "").strip().lower()
    s = re.sub(r"\s+skills?$", "", s)
    s = s.replace("problemsolving", "problem solving")
    s = s.replace("reactjs", "react").replace("nodejs", "node.js").replace("powerbi", "power bi")
    s = s.replace("python3", "python").replace("html5", "html").replace("css3", "css")
    return s.strip()


def compare_job_skills(user_skills: List[str], job_skills: List[str]) -> Dict[str, Any]:
    """Compare user skills against a single job's required skills (case- & alias-insensitive)."""
    user_norm = {_normalize_skill_token(s) for s in user_skills if s and s.strip()}
    user_raw_low = {s.strip().lower() for s in user_skills if s and s.strip()}

    seen = set()
    matched: List[str] = []
    missing: List[str] = []

    for req in job_skills:
        clean_req = (req or "").strip()
        if not clean_req:
            continue
        key = _normalize_skill_token(clean_req)
        if key in seen:
            continue
        seen.add(key)

        if key in user_norm or clean_req.lower() in user_raw_low:
            matched.append(clean_req)
        else:
            missing.append(clean_req)

    total_req = len(matched) + len(missing)
    overlap_pct = round((len(matched) / total_req) * 100.0, 1) if total_req > 0 else 0.0
    return {
        "matched_skills": matched,
        "missing_skills": missing,
        "skill_overlap_pct": overlap_pct,
    }


def calculate_match_score(
    skill_overlap_pct: float,
    text_similarity_pct: float,
    skill_weight: float = MATCH_SKILL_WEIGHT,
) -> float:
    """Skillora match formula (default: 60% skill overlap + 40% text similarity)."""
    sw = max(0.0, min(1.0, float(skill_weight)))
    tw = 1.0 - sw
    score = (sw * skill_overlap_pct) + (tw * text_similarity_pct)
    return round(max(0.0, min(100.0, score)), 1)


def match_jobs(
    profile: Dict[str, Any],
    jobs: List[Dict[str, Any]],
    max_jobs_to_score: int = 120,
    skill_weight: float = MATCH_SKILL_WEIGHT,
) -> Tuple[List[Dict[str, Any]], str]:
    """
    Score & rank a list of jobs against `profile` using:
        Match Score = skill_weight * Skill Overlap + (1 - skill_weight) * Text Similarity
    (Defaults to 60% Skill Overlap + 40% Text Similarity.)
    """
    if not jobs:
        return [], "None"

    sw = max(0.0, min(1.0, float(skill_weight)))
    tw = 1.0 - sw
    sw_pct = round(sw * 100)
    tw_pct = 100 - sw_pct

    subset = jobs[:max_jobs_to_score]
    user_skills = profile.get("skills", []) or []
    prof_text = profile_to_text(profile)

    # Ensure every job has a skill list (Adzuna jobs come without one -> extract with spaCy!)
    prepared_skills: List[List[str]] = []
    job_texts: List[str] = []
    for job in subset:
        desc = (job.get("description") or "").strip()
        raw_skills = list(job.get("skills") or [])
        if not raw_skills and desc:
            raw_skills = extract_skills(f"{job.get('title', '')} {desc}")
        # Cap giant LinkedIn skill lists at 20 core items so overlap stays realistic & readable
        prepared_skills.append(raw_skills[:20])
        job_texts.append(f"{job.get('title', '')}. Skills: {', '.join(raw_skills[:20])}. {desc}")

    sim_scores, engine_label = compute_text_similarities(prof_text, job_texts)

    results: List[Dict[str, Any]] = []
    for job, req_skills, text_sim in zip(subset, prepared_skills, sim_scores):
        sk_comp = compare_job_skills(user_skills, req_skills)
        skill_pct = sk_comp["skill_overlap_pct"]
        final_score = calculate_match_score(skill_pct, text_sim, skill_weight=sw)

        matched_n = len(sk_comp["matched_skills"])
        total_n = matched_n + len(sk_comp["missing_skills"])
        explanation = (
            f"Skill overlap is {skill_pct}% ({matched_n}/{total_n} skills matched, weighted {sw_pct}% = "
            f"{round(sw * skill_pct, 1)} pts). "
            f"Text similarity is {text_sim}% (weighted {tw_pct}% = {round(tw * text_sim, 1)} pts)."
        )

        item = dict(job)
        item.update(
            {
                "required_skills": req_skills,
                "matched_skills": sk_comp["matched_skills"],
                "missing_skills": sk_comp["missing_skills"],
                "skill_overlap_pct": skill_pct,
                "text_similarity_pct": text_sim,
                "skill_points": round(sw * skill_pct, 1),
                "text_points": round(tw * text_sim, 1),
                "match_score": final_score,
                "explanation": explanation,
                "similarity_engine": engine_label,
            }
        )
        results.append(item)

    results.sort(key=lambda r: r["match_score"], reverse=True)
    return results, engine_label


def compare_with_pasted_jd(
    profile: Dict[str, Any],
    jd_text: str,
    skill_weight: float = MATCH_SKILL_WEIGHT,
) -> Dict[str, Any]:
    """Compare the user's common profile against ANY pasted job description."""
    clean_jd = (jd_text or "").strip()
    extracted_skills = extract_skills(clean_jd)
    pseudo_job = {
        "title": "Pasted Job Description",
        "company": "Custom Input",
        "location": "",
        "description": clean_jd,
        "skills": extracted_skills,
    }
    ranked, engine = match_jobs(profile, [pseudo_job], max_jobs_to_score=1, skill_weight=skill_weight)
    result = ranked[0]
    result["similarity_engine"] = engine
    return result


# ---------------------------------------------------------------------------
# 5. PHASE 4: Prioritized Skill Gaps, What-If Simulator & Learning Roadmap
# ---------------------------------------------------------------------------
INDUSTRY_TIPS = {
    "Data Science & AI": "Build end-to-end notebooks with clean EDA, metrics, and a live Streamlit demo.",
    "Information Technology / Software": "Focus on clean GitHub repos, REST APIs, unit tests, and Dockerized deployments.",
    "Cloud & DevOps": "Practice hands-on labs (free-tier AWS/GCP, Docker, GitHub Actions) and document architectures.",
    "Cybersecurity": "Practice CTFs (TryHackMe/HackTheBox) and document vulnerability reports cleanly.",
    "Design & Product": "Publish 2–3 Figma case studies showing user research, wireframes, and final UI.",
    "Finance & FinTech": "Pair Excel financial modeling with SQL and Power BI dashboards using real market data.",
    "Marketing & E-Commerce": "Run mock SEO/GA4 audits and showcase measurable campaign metrics.",
    "Core Engineering & Manufacturing": "Combine CAD/embedded prototypes with short demo videos and design reports.",
}


def analyze_skill_gaps(
    profile: Dict[str, Any],
    target_role: str,
    learning_catalog: Dict[str, Any],
    matched_jobs: List[Dict[str, Any]] | None = None,
) -> List[Dict[str, Any]]:
    """
    Rank missing skills in PRIORITY ORDER using:
      - Frequency in matched jobs (if available)
      - Whether the skill is part of the Target Role benchmark (+weight)
    Attach category, estimated hours, certification, project idea, and industry tip.
    """
    catalog = load_skills_catalog()
    cat_map = get_skill_category_map(catalog)
    role_comp = compare_skills_to_role(profile.get("skills", []), target_role)
    industry = profile.get("preferred_industry") or "Information Technology / Software"
    industry_tip = INDUSTRY_TIPS.get(
        industry,
        "Pair this skill with one practical mini-project on GitHub to prove hands-on ability.",
    )

    freq: Dict[str, int] = {}
    display_name: Dict[str, str] = {}
    in_benchmark = set()

    # Role benchmark missing skills always get high baseline priority
    for sk in role_comp["missing_skills"]:
        norm = _normalize_skill_token(sk)
        in_benchmark.add(norm)
        display_name[norm] = sk
        freq[norm] = freq.get(norm, 0) + 3

    # Also count missing skills from top matched jobs
    user_norm = {_normalize_skill_token(s) for s in profile.get("skills", [])}
    for job in (matched_jobs or [])[:25]:
        for sk in job.get("missing_skills", []):
            norm = _normalize_skill_token(sk)
            if norm in user_norm or len(sk) < 2:
                continue
            # Skip generic diploma strings from raw LinkedIn dataset
            if any(skip in norm for skip in ["bachelor", "master", "high school", "degree", "valid driver"]):
                continue
            display_name.setdefault(norm, sk)
            freq[norm] = freq.get(norm, 0) + 1

    ranked = sorted(freq.items(), key=lambda kv: (kv[0] in in_benchmark, kv[1]), reverse=True)

    gap_items: List[Dict[str, Any]] = []
    for rank, (norm, score) in enumerate(ranked[:15], start=1):
        name = display_name[norm]
        # Match learning resource case-insensitively
        res = next(
            (v for k, v in learning_catalog.items() if _normalize_skill_token(k) == norm),
            {},
        )
        priority = "High" if (norm in in_benchmark and rank <= 5) else ("Medium" if rank <= 10 else "Low")
        est_hours = int(res.get("hours", 12))
        gap_items.append(
            {
                "rank": rank,
                "skill": name,
                "priority": priority,
                "demand_score": score,
                "in_role_benchmark": norm in in_benchmark,
                "category": cat_map.get(name.lower(), "General"),
                "estimated_hours": est_hours,
                "certification": res.get("certification", f"Verified beginner certification in {name} (Coursera / NPTEL / Udemy)"),
                "project_idea": res.get("project", f"Build a focused mini-project applying {name} to solve a real student or business problem."),
                "industry_tip": industry_tip,
            }
        )
    return gap_items


def simulate_what_if(
    profile: Dict[str, Any],
    added_skills: List[str],
    target_role: str,
    sample_jobs: List[Dict[str, Any]],
    skill_weight: float = MATCH_SKILL_WEIGHT,
) -> Dict[str, Any]:
    """
    What-If Simulator: compare BEFORE vs AFTER scores if the student learns `added_skills`.
    Uses the active Skill/Text match weights — 100% deterministic, no LLM.
    """
    base_skills = list(profile.get("skills", []) or [])
    new_skills = list(dict.fromkeys(base_skills + list(added_skills)))

    sim_profile = dict(profile)
    sim_profile["skills"] = new_skills

    before_role = compare_skills_to_role(base_skills, target_role)
    after_role = compare_skills_to_role(new_skills, target_role)

    # Compare match scores across up to 8 sample jobs (fast interactive slider!)
    jobs_subset = sample_jobs[:8]
    before_jobs, engine = match_jobs(profile, jobs_subset, max_jobs_to_score=len(jobs_subset), skill_weight=skill_weight)
    after_jobs, _ = match_jobs(sim_profile, jobs_subset, max_jobs_to_score=len(jobs_subset), skill_weight=skill_weight)

    after_by_title = {(j["title"], j["company"]): j for j in after_jobs}
    job_deltas = []
    for bj in before_jobs:
        aj = after_by_title.get((bj["title"], bj["company"]), bj)
        job_deltas.append(
            {
                "job": f"{bj['title'][:38]}",
                "company": bj["company"],
                "before": bj["match_score"],
                "after": aj["match_score"],
                "gain": round(aj["match_score"] - bj["match_score"], 1),
            }
        )

    avg_before = round(sum(d["before"] for d in job_deltas) / len(job_deltas), 1) if job_deltas else 0.0
    avg_after = round(sum(d["after"] for d in job_deltas) / len(job_deltas), 1) if job_deltas else 0.0

    return {
        "role_overlap_before": before_role["overlap_pct"],
        "role_overlap_after": after_role["overlap_pct"],
        "role_gain": round(after_role["overlap_pct"] - before_role["overlap_pct"], 1),
        "avg_job_match_before": avg_before,
        "avg_job_match_after": avg_after,
        "avg_job_gain": round(avg_after - avg_before, 1),
        "job_deltas": job_deltas,
        "similarity_engine": engine,
    }


def generate_learning_roadmap(
    gap_items: List[Dict[str, Any]],
    hours_per_week: int = 8,
) -> List[Dict[str, Any]]:
    """
    Pack prioritized gap skills into a realistic week-by-week learning roadmap
    based on the student's available study hours per week.
    """
    hours_per_week = max(2, int(hours_per_week))
    if not gap_items:
        return []

    weeks: List[Dict[str, Any]] = []
    week_num = 1
    hours_left_in_week = hours_per_week
    current_tasks: List[str] = []
    current_skills: List[str] = []
    current_hours = 0

    for item in gap_items:
        skill = item["skill"]
        remaining = int(item.get("estimated_hours", 12))
        started = False

        while remaining > 0:
            chunk = min(remaining, hours_left_in_week)
            if not started:
                label = f"**{skill}** ({chunk} hrs — fundamentals & core practice)"
                started = True
            elif remaining <= chunk:
                label = f"**{skill}** ({chunk} hrs — mini-project: {item['project_idea'][:60]}...)"
            else:
                label = f"**{skill}** ({chunk} hrs — hands-on exercises)"

            current_tasks.append(label)
            if skill not in current_skills:
                current_skills.append(skill)
            current_hours += chunk
            remaining -= chunk
            hours_left_in_week -= chunk

            if hours_left_in_week == 0:
                weeks.append(
                    {
                        "week": week_num,
                        "skills": list(current_skills),
                        "hours": current_hours,
                        "tasks": list(current_tasks),
                        "milestone": f"Complete practice & notes for {', '.join(current_skills)}",
                    }
                )
                week_num += 1
                hours_left_in_week = hours_per_week
                current_tasks = []
                current_skills = []
                current_hours = 0

    if current_tasks:
        weeks.append(
            {
                "week": week_num,
                "skills": list(current_skills),
                "hours": current_hours,
                "tasks": list(current_tasks),
                "milestone": f"Wrap up {', '.join(current_skills)} & push mini-project to GitHub",
            }
        )

    return weeks

