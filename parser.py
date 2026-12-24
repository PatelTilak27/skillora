"""
parser.py — Resume Parsing, spaCy Skill Extraction & Common User Profile.

What this file does (easy to explain in viva!):
1. Defines ONE common User Profile dictionary used by both:
   - Manual form entry
   - Uploaded PDF / DOCX resumes
2. Extracts text from PDF (using pdfplumber) and DOCX (using python-docx).
3. Catches bad files gracefully: wrong extension, empty file, corrupted file,
   password-protected PDF, and scanned (image-only) PDFs.
4. Extracts skills using spaCy's PhraseMatcher (case-insensitive, attr="LOWER")
   and normalizes aliases (e.g., "ml" -> "Machine Learning", "js" -> "JavaScript").
5. Uses simple regex + section-header rules to pre-fill Name, Email, Phone,
   Education, Branch, Experience, Projects, and Certifications in the form.
"""

from __future__ import annotations

import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pdfplumber
from docx import Document
import spacy
from spacy.matcher import PhraseMatcher


# ---------------------------------------------------------------------------
# 1. Paths & Constants
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
SKILLS_FILE = BASE_DIR / "data" / "skills.json"

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE_MB = 10
# If a PDF averages fewer than 30 readable characters per page, it is likely scanned.
MIN_CHARS_PER_PDF_PAGE = 30
# Short skill tokens (1–2 letters) that need careful boundary checking so we don't
# falsely match letters inside ordinary words or initials.
SHORT_AMBIGUOUS_SKILLS = {"c", "r", "go"}

# Cached spaCy objects so we build the PhraseMatcher only once per session.
_NLP = None
_MATCHER = None
_SKILL_LOOKUP: Dict[str, str] = {}
_SKILLS_CATALOG_CACHE: Dict[str, Any] | None = None


# ---------------------------------------------------------------------------
# 2. Common User Profile Schema
# ---------------------------------------------------------------------------
def create_empty_profile(source: str = "manual") -> Dict[str, Any]:
    """Return a clean empty user profile with all expected keys."""
    return {
        "source": source,  # "manual" or "resume"
        "name": "",
        "email": "",
        "phone": "",
        "education": "",
        "branch": "",
        "graduation_year": "",
        "skills": [],
        "experience": [],       # List of dicts: {role, company, start, end, details}
        "projects": [],         # List of dicts: {title, tech, description}
        "certifications": [],   # List of strings
        "preferred_industry": "",
        "preferred_role": "",
        "preferred_location": "",
        "raw_text": "",
    }


def normalize_profile(data: Dict[str, Any] | None) -> Dict[str, Any]:
    """
    Guarantee every field exists and has the right type.
    Both manual form submissions and parsed resumes pass through this function.
    """
    profile = create_empty_profile(source=str((data or {}).get("source", "manual")))
    if not data:
        return profile

    text_fields = [
        "name", "email", "phone", "education", "branch", "graduation_year",
        "preferred_industry", "preferred_role", "preferred_location", "raw_text",
    ]
    for field in text_fields:
        profile[field] = str(data.get(field, "") or "").strip()

    # Keep source strictly as "resume" or "manual"
    profile["source"] = "resume" if data.get("source") == "resume" else "manual"

    # Deduplicate skills while keeping their order
    seen_skills = set()
    clean_skills: List[str] = []
    for skill in data.get("skills", []) or []:
        label = str(skill).strip()
        if label and label.lower() not in seen_skills:
            seen_skills.add(label.lower())
            clean_skills.append(label)
    profile["skills"] = clean_skills

    # Normalize experience items
    clean_exp: List[Dict[str, str]] = []
    for item in data.get("experience", []) or []:
        if not isinstance(item, dict):
            continue
        entry = {
            "role": str(item.get("role", "")).strip(),
            "company": str(item.get("company", "")).strip(),
            "start": str(item.get("start", "")).strip(),
            "end": str(item.get("end", "")).strip(),
            "details": str(item.get("details", "")).strip(),
        }
        if any(entry.values()):
            clean_exp.append(entry)
    profile["experience"] = clean_exp

    # Normalize project items
    clean_proj: List[Dict[str, str]] = []
    for item in data.get("projects", []) or []:
        if not isinstance(item, dict):
            continue
        entry = {
            "title": str(item.get("title", "")).strip(),
            "tech": str(item.get("tech", "")).strip(),
            "description": str(item.get("description", "")).strip(),
        }
        if any(entry.values()):
            clean_proj.append(entry)
    profile["projects"] = clean_proj

    # Normalize certifications
    seen_certs = set()
    clean_certs: List[str] = []
    for cert in data.get("certifications", []) or []:
        label = str(cert).strip()
        if label and label.lower() not in seen_certs:
            seen_certs.add(label.lower())
            clean_certs.append(label)
    profile["certifications"] = clean_certs

    return profile


def profile_to_text(profile: Dict[str, Any]) -> str:
    """
    Build a clean, anonymised text summary of the profile for matching & scoring.
    Notice: Name, email, and phone are NOT included here so matching stays unbiased
    and private.
    """
    parts: List[str] = []
    if profile.get("preferred_role"):
        parts.append(f"Target Role: {profile['preferred_role']}")
    if profile.get("preferred_industry"):
        parts.append(f"Industry: {profile['preferred_industry']}")
    if profile.get("education") or profile.get("branch"):
        parts.append(f"Education: {profile.get('education', '')} {profile.get('branch', '')}".strip())
    if profile.get("skills"):
        parts.append("Skills: " + ", ".join(profile["skills"]))
    for exp in profile.get("experience", []):
        parts.append(f"Experience: {exp.get('role', '')} at {exp.get('company', '')}. {exp.get('details', '')}")
    for proj in profile.get("projects", []):
        parts.append(f"Project: {proj.get('title', '')} ({proj.get('tech', '')}). {proj.get('description', '')}")
    if profile.get("certifications"):
        parts.append("Certifications: " + ", ".join(profile["certifications"]))
    return "\n".join(p for p in parts if p.strip())


# ---------------------------------------------------------------------------
# 3. Skills Catalog & spaCy PhraseMatcher
# ---------------------------------------------------------------------------
def load_skills_catalog(path: Path = SKILLS_FILE) -> Dict[str, Any]:
    """Load data/skills.json containing categories, aliases, industries, and roles."""
    global _SKILLS_CATALOG_CACHE
    if _SKILLS_CATALOG_CACHE is None or path != SKILLS_FILE:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if path == SKILLS_FILE:
            _SKILLS_CATALOG_CACHE = data
        return data
    return _SKILLS_CATALOG_CACHE


def get_all_skills(catalog: Dict[str, Any] | None = None) -> List[str]:
    """Return a sorted flat list of all canonical skill names."""
    catalog = catalog or load_skills_catalog()
    skills = set()
    for skill_list in catalog.get("categories", {}).values():
        skills.update(skill_list)
    return sorted(skills, key=str.lower)


def get_skill_category_map(catalog: Dict[str, Any] | None = None) -> Dict[str, str]:
    """Map each canonical skill name (lowercase) -> its category name."""
    catalog = catalog or load_skills_catalog()
    mapping: Dict[str, str] = {}
    for category, skill_list in catalog.get("categories", {}).items():
        for skill in skill_list:
            mapping[skill.lower()] = category
    return mapping


def _build_spacy_matcher(catalog: Dict[str, Any]) -> Tuple[Any, PhraseMatcher, Dict[str, str]]:
    """
    Create a lightweight spaCy blank English pipeline + PhraseMatcher.
    Using attr="LOWER" makes matching case-insensitive without downloading a
    large pre-trained spaCy model.
    """
    nlp = spacy.blank("en")
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    lookup: Dict[str, str] = {}

    patterns = []
    # Add canonical skills
    for skill in get_all_skills(catalog):
        key = skill.lower()
        lookup[key] = skill
        # Skip ultra-short tokens here; we handle them with strict regex rules below
        if key not in SHORT_AMBIGUOUS_SKILLS:
            patterns.append(nlp.make_doc(skill))

    # Add aliases (e.g., "ml" -> "Machine Learning", "reactjs" -> "React")
    for alias, canonical in catalog.get("aliases", {}).items():
        key = alias.lower().strip()
        lookup[key] = canonical
        if key not in SHORT_AMBIGUOUS_SKILLS and len(key) >= 2:
            patterns.append(nlp.make_doc(alias))

    matcher.add("SKILLS", patterns)
    return nlp, matcher, lookup


def _get_matcher() -> Tuple[Any, PhraseMatcher, Dict[str, str]]:
    """Return cached (nlp, matcher, lookup) so repeated calls are very fast."""
    global _NLP, _MATCHER, _SKILL_LOOKUP
    if _NLP is None or _MATCHER is None:
        catalog = load_skills_catalog()
        _NLP, _MATCHER, _SKILL_LOOKUP = _build_spacy_matcher(catalog)
    return _NLP, _MATCHER, _SKILL_LOOKUP


def extract_skills(text: str, extra_skills: List[str] | None = None) -> List[str]:
    """
    Extract canonical skill names from any text (resume or job description).

    Steps:
    1. Run spaCy PhraseMatcher (case-insensitive) over the text.
    2. Check short ambiguous skills ('C', 'R', 'Go') using strict regex so we
       don't accidentally match letters inside initials or English phrases.
    3. Map aliases to their standard canonical names and remove duplicates.
    """
    if not text or not text.strip():
        return []

    nlp, matcher, lookup = _get_matcher()
    doc = nlp.make_doc(text)

    found: Dict[str, str] = {}  # lowercase canonical -> canonical display name
    for _match_id, start, end in matcher(doc):
        span_text = doc[start:end].text.lower().strip()
        canonical = lookup.get(span_text)
        if canonical:
            found[canonical.lower()] = canonical

    # Careful matching for C, R, and Go (avoid matching "R." initials or "to go")
    if re.search(r"(?<![A-Za-z+#])C(?![A-Za-z+#])", text) and re.search(
        r"\b(C\s*/\s*C\+\+|C\s+language|C\s+programming|skills?[:\s][^\n]*\bC\b|,\s*C\s*,)",
        text,
        re.IGNORECASE,
    ):
        found["c"] = "C"

    if re.search(
        r"\b(R\s+programming|R\s+language|R\s+Studio|RStudio|Python\s*[,/]\s*R\b|\bR\s*[,/]\s*Python\b|R\s*,\s*SQL)",
        text,
        re.IGNORECASE,
    ):
        found["r"] = "R"

    if re.search(
        r"\b(Golang|Go\s+language|Go\s+programming|Python\s*[,/]\s*Go\b|\bGo\s*[,/]\s*Python\b|Go\s*,\s*Docker)",
        text,
        re.IGNORECASE,
    ):
        found["go"] = "Go"

    # Optionally check extra custom skills (e.g., skills from a job posting dataset)
    if extra_skills:
        lower_text = text.lower()
        for skill in extra_skills:
            clean = str(skill).strip()
            if len(clean) >= 2 and re.search(rf"(?<!\w){re.escape(clean.lower())}(?!\w)", lower_text):
                canonical = lookup.get(clean.lower(), clean)
                found[canonical.lower()] = canonical

    return sorted(found.values(), key=str.lower)


# ---------------------------------------------------------------------------
# 4. Resume Text Extraction (with friendly validation)
# ---------------------------------------------------------------------------
def extract_text_from_file(file_bytes: bytes, filename: str) -> Tuple[str, str | None]:
    """
    Extract raw text from uploaded PDF or DOCX bytes.

    Returns:
        (extracted_text, error_message)
        - On success: (text, None)
        - On failure: ("", friendly_error_message)
    """
    if not filename:
        return "", "No file name detected. Please upload a PDF or DOCX resume."

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return (
            "",
            f"Unsupported file type '{ext or 'unknown'}'. Please upload a **.pdf** or **.docx** file.",
        )

    if not file_bytes or len(file_bytes) == 0:
        return "", "The uploaded file is empty (0 bytes). Please upload a valid resume file."

    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        return (
            "",
            f"The file is too large ({size_mb:.1f} MB). Please upload a file under {MAX_FILE_SIZE_MB} MB.",
        )

    if ext == ".pdf":
        return _extract_pdf_text(file_bytes)
    return _extract_docx_text(file_bytes)


def _extract_pdf_text(file_bytes: bytes) -> Tuple[str, str | None]:
    """Extract selectable text from PDF pages using pdfplumber."""
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            page_count = len(pdf.pages)
            if page_count == 0:
                return "", "This PDF has no pages. Please upload a valid resume PDF."

            pages_text: List[str] = []
            for page in pdf.pages:
                text = page.extract_text() or ""
                pages_text.append(text.strip())

            full_text = "\n\n".join(t for t in pages_text if t).strip()
            total_chars = len(re.sub(r"\s+", "", full_text))

            if total_chars == 0:
                return (
                    "",
                    "This PDF looks **scanned or image-only** (no selectable text was found). "
                    "Please upload a text-based PDF/DOCX, or fill in the manual form below.",
                )

            if total_chars / page_count < MIN_CHARS_PER_PDF_PAGE:
                return (
                    "",
                    "Very little text was found in this PDF — it may be a **scanned image** or mostly empty. "
                    "Please upload a text-based PDF/DOCX, or enter your details manually below.",
                )

            return full_text, None

    except Exception as exc:
        msg = str(exc).lower()
        if "password" in msg or "encrypt" in msg:
            return (
                "",
                "This PDF is **password-protected**. Please remove the password and try again, "
                "or fill in the manual form below.",
            )
        return (
            "",
            "We could not read this PDF — the file appears to be **invalid or corrupted**. "
            "Please try another PDF/DOCX file or use the manual form.",
        )


def _extract_docx_text(file_bytes: bytes) -> Tuple[str, str | None]:
    """Extract text from paragraphs and tables of a DOCX file using python-docx."""
    try:
        doc = Document(io.BytesIO(file_bytes))
        chunks: List[str] = []

        # Standard paragraphs
        for para in doc.paragraphs:
            if para.text and para.text.strip():
                chunks.append(para.text.strip())

        # Many resume templates store info inside tables — read those too!
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    chunks.append(row_text)

        full_text = "\n".join(chunks).strip()
        if not full_text or len(re.sub(r"\s+", "", full_text)) < 15:
            return (
                "",
                "This DOCX file appears to be **empty** or contains only images. "
                "Please upload a text-based resume or fill in the manual form below.",
            )

        return full_text, None

    except Exception:
        return (
            "",
            "We could not read this DOCX file — it appears to be **invalid or corrupted**. "
            "Please upload a valid .docx file or fill in the manual form below.",
        )


# ---------------------------------------------------------------------------
# 5. Simple Section & Contact Parser (Pre-fills the Common Form)
# ---------------------------------------------------------------------------
SECTION_ALIASES = {
    "education": {"education", "academic background", "academics", "qualifications"},
    "experience": {"experience", "work experience", "employment", "internship", "internships", "professional experience"},
    "projects": {"projects", "academic projects", "personal projects", "key projects"},
    "certifications": {"certifications", "certificates", "licenses & certifications", "courses & certifications"},
    "skills": {"skills", "technical skills", "core skills", "key skills", "technologies"},
}

DEGREE_KEYWORDS = [
    ("B.Tech", r"\bb\.?\s*tech\b|\bbachelor of technology\b"),
    ("B.E.", r"\bb\.?\s*e\.(?!\w)|\bbachelor of engineering\b"),
    ("B.Sc", r"\bb\.?\s*sc\b|\bbachelor of science\b"),
    ("BCA", r"\bbca\b|\bbachelor of computer applications\b"),
    ("M.Tech", r"\bm\.?\s*tech\b|\bmaster of technology\b"),
    ("M.Sc", r"\bm\.?\s*sc\b|\bmaster of science\b"),
    ("MCA", r"\bmca\b|\bmaster of computer applications\b"),
    ("MBA", r"\bmba\b|\bmaster of business administration\b"),
    ("BBA", r"\bbba\b|\bbachelor of business administration\b"),
    ("B.Com", r"\bb\.?\s*com\b|\bbachelor of commerce\b"),
]

BRANCH_KEYWORDS = [
    ("Computer Science & Engineering", r"computer\s+science|\bcse\b"),
    ("Information Technology", r"information\s+technology|\bit\s+engineering\b"),
    ("Artificial Intelligence & Data Science", r"artificial\s+intelligence|data\s+science|\bai\s*&\s*ds\b"),
    ("Electronics & Communication", r"electronics\s+(&|and)\s+communication|\bece\b"),
    ("Electrical Engineering", r"electrical\s+engineering"),
    ("Mechanical Engineering", r"mechanical\s+engineering"),
    ("Civil Engineering", r"civil\s+engineering"),
    ("Commerce / Finance", r"\bcommerce\b|\bfinance\b"),
    ("Management / Marketing", r"\bmarketing\b|\bmanagement\b"),
]


def _split_into_sections(text: str) -> Dict[str, List[str]]:
    """Split resume text into rough sections by matching common headings."""
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Normalize heading candidate (strip bullets, colons, extra spaces)
        cleaned = re.sub(r"[:\-–—•|*]+", "", line).strip().lower()
        matched_section = None
        if len(cleaned.split()) <= 4:
            for sec_name, aliases in SECTION_ALIASES.items():
                if cleaned in aliases:
                    matched_section = sec_name
                    break

        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)

    return sections


def _guess_name(header_lines: List[str], email: str) -> str:
    """Pick the most likely candidate name from the top lines of the resume."""
    for line in header_lines[:4]:
        # Skip lines containing email, URLs, or lots of digits
        if "@" in line or "http" in line.lower() or "linkedin" in line.lower():
            continue
        if sum(ch.isdigit() for ch in line) > 2:
            continue
        clean = re.sub(r"[|,•].*$", "", line).strip()
        words = clean.split()
        if 1 <= len(words) <= 4 and all(re.match(r"^[A-Za-z.']+$", w) for w in words):
            return clean.title() if clean.isupper() else clean

    if email:
        local = email.split("@")[0]
        local = re.sub(r"[._\d]+", " ", local).strip()
        if local:
            return local.title()
    return ""


def _parse_experience_lines(lines: List[str]) -> List[Dict[str, str]]:
    """Convert experience section lines into simple structured rows for the form."""
    if not lines:
        return []

    date_pattern = re.compile(
        r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*\d{4}|\d{4})\s*[-–—to]+\s*"
        r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*\d{4}|\d{4}|Present|Current|Now)",
        re.IGNORECASE,
    )
    entries: List[Dict[str, str]] = []
    current: Dict[str, str] | None = None

    for line in lines:
        stripped = line.lstrip("•*-– ").strip()
        is_bullet = line.startswith(("•", "-", "*", "–"))
        date_match = date_pattern.search(line)

        if date_match and not is_bullet:
            if current:
                entries.append(current)
            title_part = date_pattern.sub("", stripped).strip(" |-–—,")
            if " at " in title_part.lower():
                role, company = re.split(r"\s+at\s+", title_part, maxsplit=1, flags=re.IGNORECASE)
            elif "|" in title_part:
                role, company = [p.strip() for p in title_part.split("|", 1)]
            elif " - " in title_part:
                role, company = [p.strip() for p in title_part.split(" - ", 1)]
            else:
                role, company = title_part, ""
            current = {
                "role": role.strip(),
                "company": company.strip(),
                "start": date_match.group(1).strip(),
                "end": date_match.group(2).strip(),
                "details": "",
            }
        elif current:
            current["details"] = (current["details"] + "\n" + stripped).strip()
        else:
            # Start a fallback entry if no date range was detected
            current = {"role": stripped, "company": "", "start": "", "end": "", "details": ""}

    if current:
        entries.append(current)
    return entries[:6]


def _parse_project_lines(lines: List[str]) -> List[Dict[str, str]]:
    """Convert project section lines into editable project entries."""
    if not lines:
        return []

    projects: List[Dict[str, str]] = []
    current: Dict[str, str] | None = None

    for line in lines:
        is_bullet = line.startswith(("•", "-", "*", "–"))
        stripped = line.lstrip("•*-– ").strip()

        if not is_bullet and len(stripped.split()) <= 10 and (current is None or len(current["description"]) > 15):
            if current:
                projects.append(current)
            if "|" in stripped:
                title, tech = [p.strip() for p in stripped.split("|", 1)]
            elif " - " in stripped and len(stripped.split(" - ", 1)[1].split()) <= 6:
                title, tech = [p.strip() for p in stripped.split(" - ", 1)]
            else:
                title, tech = stripped, ""
            current = {"title": title, "tech": tech, "description": ""}
        elif current:
            current["description"] = (current["description"] + " " + stripped).strip()
        else:
            current = {"title": stripped, "tech": "", "description": ""}

    if current:
        projects.append(current)

    # Auto-fill tech field with detected skills if blank
    for proj in projects:
        if not proj["tech"] and proj["description"]:
            detected = extract_skills(proj["description"])
            if detected:
                proj["tech"] = ", ".join(detected[:6])
    return projects[:6]


def _parse_certifications(lines: List[str]) -> List[str]:
    """Clean bullet points from the certifications section."""
    certs = []
    for line in lines:
        clean = line.lstrip("•*-– ").strip()
        if clean and len(clean) >= 4:
            certs.append(clean)
    return certs[:10]


def parse_resume_to_profile(file_bytes: bytes, filename: str) -> Tuple[Dict[str, Any] | None, str | None]:
    """
    Main entry point for Phase 1 resume upload.
    Reads a PDF/DOCX file and returns a normalized UserProfile ready to
    pre-fill the editable Streamlit form.

    Returns:
        (profile_dict, error_message)
    """
    raw_text, error = extract_text_from_file(file_bytes, filename)
    if error:
        return None, error

    sections = _split_into_sections(raw_text)

    # Contact info
    email_match = re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", raw_text)
    email = email_match.group(0) if email_match else ""

    phone_match = re.search(r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)?\d{3,5}[\s\-]?\d{4}", raw_text)
    phone = phone_match.group(0).strip() if phone_match else ""

    name = _guess_name(sections.get("header", []), email)

    # Education, branch & graduation year
    edu_text = "\n".join(sections.get("education", [])) or raw_text
    education = ""
    for label, pattern in DEGREE_KEYWORDS:
        if re.search(pattern, edu_text, re.IGNORECASE):
            education = label
            break

    branch = ""
    for label, pattern in BRANCH_KEYWORDS:
        if re.search(pattern, edu_text, re.IGNORECASE):
            branch = label
            break

    year_match = re.search(r"\b(20\d{2}|199\d)\b", edu_text)
    graduation_year = year_match.group(1) if year_match else ""

    # Skills via spaCy PhraseMatcher across the ENTIRE resume text
    skills = extract_skills(raw_text)

    profile = {
        "source": "resume",
        "name": name,
        "email": email,
        "phone": phone,
        "education": education,
        "branch": branch,
        "graduation_year": graduation_year,
        "skills": skills,
        "experience": _parse_experience_lines(sections.get("experience", [])),
        "projects": _parse_project_lines(sections.get("projects", [])),
        "certifications": _parse_certifications(sections.get("certifications", [])),
        "preferred_industry": "",
        "preferred_role": "",
        "preferred_location": "",
        "raw_text": raw_text,
    }
    return normalize_profile(profile), None
