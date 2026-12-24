"""
services.py — Config (.env), SQLite Database, Password Hashing & External APIs.

Everything external or persistent lives in this ONE simple file:
1. Settings loader (.env via python-dotenv)
2. SQLite database + salted PBKDF2 password hashing + Delete-My-Data privacy tool
3. Adzuna Jobs API (country="in") with fallback to real LinkedIn CSV & sample Indian jobs
4. YouTube Data API v3 for tutorials with labeled fallback links
5. Gemini API (`google-genai` SDK) for WRITTEN ADVICE ONLY — with strict PII stripping!
"""

from __future__ import annotations

import csv
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import requests
from dotenv import load_dotenv

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))

# ---------------------------------------------------------------------------
# 1. Config & Environment Variables (.env)
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "skillora.db"
SAMPLE_DATA_FILE = DATA_DIR / "sample_data.json"
CLEAN_JOBS_CSV = DATA_DIR / "jobs_clean.csv"

load_dotenv(BASE_DIR / ".env")


def get_config() -> Dict[str, str]:
    """Read API keys from .env / environment, or Streamlit Cloud `st.secrets`."""
    def _read(key: str, default: str = "") -> str:
        val = os.getenv(key, "").strip()
        if val:
            return val
        try:
            import streamlit as st

            if hasattr(st, "secrets") and key in st.secrets:
                return str(st.secrets[key]).strip()
        except Exception:
            pass
        return default

    return {
        "ADZUNA_APP_ID": _read("ADZUNA_APP_ID"),
        "ADZUNA_APP_KEY": _read("ADZUNA_APP_KEY"),
        "YOUTUBE_API_KEY": _read("YOUTUBE_API_KEY"),
        "GEMINI_API_KEY": _read("GEMINI_API_KEY"),
        "GEMINI_MODEL": _read("GEMINI_MODEL", "gemini-2.0-flash") or "gemini-2.0-flash",
    }


def load_sample_data() -> Dict[str, Any]:
    """Load data/sample_data.json (fallback Indian jobs + learning resources)."""
    with open(SAMPLE_DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 2. Local Job Dataset Loader (data/jobs_clean.csv — 11,972 real LinkedIn jobs)
# ---------------------------------------------------------------------------
_JOBS_CACHE: List[Dict[str, Any]] | None = None


def load_linkedin_jobs(limit: int = 12000) -> List[Dict[str, Any]]:
    """
    Load preprocessed LinkedIn jobs from `data/jobs_clean.csv`.
    Cached in memory so switching pages/filters is instantaneous.
    """
    global _JOBS_CACHE
    if _JOBS_CACHE is not None:
        return _JOBS_CACHE

    if not CLEAN_JOBS_CSV.exists():
        return []

    jobs: List[Dict[str, Any]] = []
    with open(CLEAN_JOBS_CSV, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if i >= limit:
                break
            skills = [s.strip() for s in (row.get("skills") or "").split("|") if s.strip()]
            jobs.append(
                {
                    "title": row.get("title", ""),
                    "company": row.get("company", ""),
                    "location": row.get("location", ""),
                    "city": row.get("city", ""),
                    "country": row.get("country", ""),
                    "job_level": row.get("job_level", "Unspecified"),
                    "job_type": row.get("job_type", "Unspecified"),
                    "category": row.get("category", "Other"),
                    "skills": skills,
                    "description": row.get("description", ""),
                    "job_link": row.get("job_link", ""),
                    "source": "LinkedIn Dataset",
                }
            )
    _JOBS_CACHE = jobs
    return jobs


# ---------------------------------------------------------------------------
# 3. Adzuna Jobs API (Country: India "in") with Clean Fallback
# ---------------------------------------------------------------------------
def fetch_adzuna_jobs(
    query: str,
    location: str = "",
    max_results: int = 15,
) -> Tuple[List[Dict[str, Any]], bool, str]:
    """
    Fetch live Indian job postings from Adzuna API (`country = "in"`).

    Docs: https://api.adzuna.com/v1/api/jobs/in/search/{page}

    Returns:
        (jobs_list, is_sample, status_message)
    """
    cfg = get_config()
    app_id = cfg["ADZUNA_APP_ID"]
    app_key = cfg["ADZUNA_APP_KEY"]

    # Helper to load sample Indian jobs when key is missing or API fails
    def _fallback(reason: str) -> Tuple[List[Dict[str, Any]], bool, str]:
        sample_jobs = load_sample_data().get("sample_indian_jobs", [])
        out = []
        for j in sample_jobs:
            item = dict(j)
            item["source"] = "Sample Data"
            out.append(item)
        return out, True, reason

    if not app_id or not app_key:
        return _fallback(
            "Adzuna API keys are not set in `.env`. Showing **Sample Indian Job Data** instead."
        )

    try:
        url = "https://api.adzuna.com/v1/api/jobs/in/search/1"
        params = {
            "app_id": app_id,
            "app_key": app_key,
            "what": query or "software developer",
            "results_per_page": min(max(max_results, 1), 30),
            "content-type": "application/json",
        }
        if location and location.strip():
            params["where"] = location.strip()

        resp = requests.get(url, params=params, headers={"Accept": "application/json"}, timeout=12)
        resp.raise_for_status()
        payload = resp.json()

        results = []
        for raw in payload.get("results", []):
            title = raw.get("title", "Untitled Role")
            desc = re.sub(r"<[^>]+>", " ", raw.get("description", "") or "")
            desc = re.sub(r"\s+", " ", desc).strip()
            loc_name = (raw.get("location") or {}).get("display_name", "India")
            comp_name = (raw.get("company") or {}).get("display_name", "Company")
            cat_label = (raw.get("category") or {}).get("label", "General")
            # Infer rough level from title text since Adzuna doesn't always return one
            low_t = title.lower()
            if any(w in low_t for w in ["senior", "lead", "principal", "manager", "sr"]):
                level = "Mid senior"
            else:
                level = "Associate"

            results.append(
                {
                    "title": title,
                    "company": comp_name,
                    "location": loc_name,
                    "city": loc_name.split(",")[0].strip(),
                    "country": "India",
                    "job_level": level,
                    "job_type": "Unspecified",
                    "category": cat_label,
                    "skills": [],  # Extracted with spaCy in analyzer.py!
                    "description": desc,
                    "job_link": raw.get("redirect_url", ""),
                    "source": "Adzuna Live API (India)",
                }
            )

        if not results:
            return _fallback("Adzuna returned 0 jobs for that search. Showing **Sample Indian Job Data**.")
        return results, False, f"Loaded **{len(results)} live jobs** from Adzuna API (India)."

    except Exception as exc:
        return _fallback(f"Adzuna API call failed ({type(exc).__name__}). Showing **Sample Indian Job Data**.")


# ---------------------------------------------------------------------------
# 4. YouTube Data API v3 (Tutorials) with Clean Fallback
# ---------------------------------------------------------------------------
def fetch_youtube_tutorials(skill: str, max_results: int = 3) -> Tuple[List[Dict[str, str]], bool, str]:
    """
    Search YouTube Data API v3 for beginner tutorials for a missing skill.
    Falls back to curated sample tutorial links if key is missing or call fails.
    """
    cfg = get_config()
    api_key = cfg["YOUTUBE_API_KEY"]

    def _fallback(reason: str) -> Tuple[List[Dict[str, str]], bool, str]:
        catalog = load_sample_data().get("learning_resources", {})
        entry = catalog.get(skill, {})
        tutorials = list(entry.get("tutorials", []))
        if not tutorials:
            q = requests.utils.quote(f"{skill} full tutorial for beginners")
            tutorials = [
                {
                    "title": f"{skill} Beginner Tutorial Search",
                    "channel": "YouTube Search (Sample Link)",
                    "url": f"https://www.youtube.com/results?search_query={q}",
                }
            ]
        return tutorials[:max_results], True, reason

    if not api_key:
        return _fallback("YouTube API key not set in `.env` — showing **Sample Tutorial Links**.")

    try:
        from googleapiclient.discovery import build

        youtube = build("youtube", "v3", developerKey=api_key, cache_discovery=False)
        req = youtube.search().list(
            q=f"{skill} tutorial for beginners",
            part="id,snippet",
            type="video",
            maxResults=min(max(max_results, 1), 5),
            relevanceLanguage="en",
        )
        res = req.execute()

        items = []
        for row in res.get("items", []):
            vid_id = row["id"].get("videoId")
            snippet = row.get("snippet", {})
            if not vid_id:
                continue
            items.append(
                {
                    "title": snippet.get("title", skill),
                    "channel": snippet.get("channelTitle", "YouTube"),
                    "url": f"https://www.youtube.com/watch?v={vid_id}",
                }
            )
        if not items:
            return _fallback("No YouTube videos returned — showing **Sample Tutorial Links**.")
        return items, False, "Loaded live tutorials from YouTube Data API v3."

    except Exception as exc:
        return _fallback(f"YouTube API call failed ({type(exc).__name__}) — showing **Sample Tutorial Links**.")


# ---------------------------------------------------------------------------
# 5. Gemini API (Written Advice ONLY — Strict PII Stripping!)
# ---------------------------------------------------------------------------
def sanitize_for_llm(profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove ALL personal identifying information (name, email, phone, raw resume)
    before sending anything to the Gemini API.
    """
    return {
        "education": profile.get("education", ""),
        "branch": profile.get("branch", ""),
        "preferred_industry": profile.get("preferred_industry", ""),
        "preferred_role": profile.get("preferred_role", ""),
        "skills": list(profile.get("skills", [])),
        "project_count": len(profile.get("projects", []) or []),
        "experience_count": len(profile.get("experience", []) or []),
        "certification_count": len(profile.get("certifications", []) or []),
    }


def generate_career_advice(
    profile: Dict[str, Any],
    missing_skills: List[str],
    target_role: str,
) -> Tuple[str, bool, str]:
    """
    Ask Gemini (`google-genai` SDK) for short, practical WRITTEN career advice.
    IMPORTANT:
      - Gemini is NEVER used to compute scores or match percentages!
      - Names, email addresses, and phone numbers are NEVER sent!
    """
    cfg = get_config()
    api_key = cfg["GEMINI_API_KEY"]
    safe_profile = sanitize_for_llm(profile)
    top_missing = missing_skills[:8]

    def _fallback(reason: str) -> Tuple[str, bool, str]:
        focus = ", ".join(top_missing[:4]) if top_missing else "deepening your current portfolio"
        advice = (
            f"**Action Plan for {target_role} (Sample Advice):**\n\n"
            f"1. **Focus on your top missing skills first:** Prioritize **{focus}** — "
            "these show up most frequently in job descriptions for your target role.\n"
            "2. **Build 1–2 portfolio projects:** Combine your existing strengths "
            f"({', '.join(safe_profile['skills'][:4]) or 'core fundamentals'}) with one missing skill "
            "to show practical proof on GitHub.\n"
            "3. **Quantify your resume bullets:** Describe outcomes using numbers "
            "(for example, *'reduced query time by 30%'* or *'analyzed 12,000 rows'*).\n"
            "4. **Keep applying early:** Apply to roles matching **60%+** while continuing your weekly roadmap."
        )
        return advice, True, reason

    if not api_key:
        return _fallback("Gemini API key not set in `.env` — showing **Sample Written Advice**.")

    prompt = (
        "You are a concise, encouraging career mentor for a final-year undergraduate student.\n"
        "Give practical written advice ONLY (do NOT invent any numeric match score).\n"
        "Keep it under 180 words with 4 short bullet points covering:\n"
        "1) How to tackle the top missing skills,\n"
        "2) One realistic portfolio project idea,\n"
        "3) One resume improvement tip,\n"
        "4) One interview preparation tip.\n\n"
        f"Target Role: {target_role}\n"
        f"Anonymized Profile: {json.dumps(safe_profile)}\n"
        f"Priority Missing Skills: {', '.join(top_missing) or 'None'}"
    )

    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=cfg["GEMINI_MODEL"],
            contents=prompt,
        )
        text = (getattr(response, "text", "") or "").strip()
        if not text:
            return _fallback("Gemini returned an empty response — showing **Sample Written Advice**.")
        return text, False, f"Generated using Gemini (`{cfg['GEMINI_MODEL']}`) — no name or contact info was sent."

    except Exception as exc:
        return _fallback(f"Gemini API call failed ({type(exc).__name__}) — showing **Sample Written Advice**.")


# ---------------------------------------------------------------------------
# 6. SQLite Database & Salted Password Hashing (PBKDF2-HMAC-SHA256)
# ---------------------------------------------------------------------------
def _get_conn() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create SQLite tables automatically if they don't exist yet."""
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                user_id INTEGER PRIMARY KEY,
                profile_json TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute("PRAGMA foreign_keys = ON")


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Hash a password using random salt + PBKDF2-HMAC-SHA256 (stdlib, secure)."""
    if salt is None:
        salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored `salt$digest` string in constant time."""
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return hmac.compare_digest(actual, expected)


def signup_user(username: str, password: str) -> Tuple[bool, str, int | None]:
    """Register a new user with a hashed password."""
    init_db()
    clean_user = (username or "").strip().lower()
    if len(clean_user) < 3:
        return False, "Username must be at least 3 characters.", None
    if len(password or "") < 6:
        return False, "Password must be at least 6 characters.", None

    pw_hash = hash_password(password)
    try:
        with _get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (clean_user, pw_hash),
            )
            return True, "Account created! You can now use Skillora.", int(cur.lastrowid)
    except sqlite3.IntegrityError:
        return False, "That username is already taken. Please pick another.", None


def login_user(username: str, password: str) -> Tuple[bool, str, int | None]:
    """Authenticate an existing user by comparing salted password hashes."""
    init_db()
    clean_user = (username or "").strip().lower()
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (clean_user,),
        ).fetchone()
    if not row or not verify_password(password or "", row["password_hash"]):
        return False, "Invalid username or password.", None
    return True, "Welcome back!", int(row["id"])


def save_user_profile(user_id: int, profile: Dict[str, Any]) -> None:
    """Save or update a logged-in user's common profile JSON in SQLite."""
    init_db()
    # Don't bloat SQLite with huge raw PDF text unless needed; store core profile JSON cleanly
    payload = json.dumps(profile)
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO profiles (user_id, profile_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                profile_json = excluded.profile_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, payload),
        )


def load_user_profile(user_id: int) -> Dict[str, Any] | None:
    """Load a logged-in user's saved profile from SQLite (or None)."""
    init_db()
    with _get_conn() as conn:
        row = conn.execute("SELECT profile_json FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        return None
    return json.loads(row["profile_json"])


def delete_user_data(user_id: int) -> None:
    """Permanently delete a user's saved profile AND account from SQLite."""
    init_db()
    with _get_conn() as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("DELETE FROM profiles WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))


def get_storage_summary() -> Dict[str, Any]:
    """Plain-language summary displayed on the Privacy page."""
    return {
        "local_sqlite_file": str(DB_PATH.relative_to(BASE_DIR)),
        "stored_locally": [
            "Username & salted PBKDF2-SHA256 password hash (never plain text)",
            "Your common user profile JSON (education, branch, skills, experience, projects, certifications, preferences)",
            "Optional name, email & phone (only stored locally so you can generate your resume PDF)",
        ],
        "sent_to_external_apis": [
            "Adzuna API (if key set): job search keyword & city only (no profile/name/email)",
            "YouTube Data API (if key set): missing skill name only (e.g., 'Docker tutorial')",
            "Gemini API (if key set): anonymized education, branch, skills, role & missing skills ONLY — NO name, email, phone, or raw resume",
        ],
    }
