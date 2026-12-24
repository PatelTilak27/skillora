"""
pages/1_Profile.py — Phase 1: Resume Upload OR Manual Form (One Common Profile).

How it works:
1. User can upload a PDF or DOCX resume.
2. `parser.parse_resume_to_profile()` validates the file (empty, scanned, invalid,
   wrong type) and extracts text + skills (spaCy PhraseMatcher) + rough sections.
3. The parsed values PRE-FILL the exact same form below so the user can fix mistakes.
4. Submitting the form saves ONE common `user_profile` dict into `st.session_state`
   (and in Phase 5, also into SQLite).
"""

import streamlit as st

from parser import (
    create_empty_profile,
    get_all_skills,
    load_skills_catalog,
    normalize_profile,
    parse_resume_to_profile,
)
from theme import render_page_header, render_skill_chips

render_page_header(
    "Step 1 • Unified Profile",
    "Profile Input",
    "Upload a PDF/DOCX resume to pre-fill the form, or enter details manually. Both create one common profile.",
)

# Load catalog once per run (tiny JSON file)
catalog = load_skills_catalog()
all_skills = get_all_skills(catalog)
industries = [""] + catalog.get("industries", [])
roles = [""] + list(catalog.get("role_benchmarks", {}).keys())
education_options = ["", "B.Tech", "B.E.", "B.Sc", "BCA", "M.Tech", "M.Sc", "MCA", "MBA", "BBA", "B.Com", "Other"]

# Initialize draft state & form version counter (incrementing version refreshes widgets)
if "draft_profile" not in st.session_state:
    st.session_state["draft_profile"] = st.session_state.get("user_profile") or create_empty_profile("manual")
if "form_version" not in st.session_state:
    st.session_state["form_version"] = 0
if "last_uploaded_sig" not in st.session_state:
    st.session_state["last_uploaded_sig"] = None

# ---------------------------------------------------------------------------
# Option 1: Upload PDF / DOCX Resume
# ---------------------------------------------------------------------------
st.subheader("Option 1 — Upload Resume (PDF or DOCX)")
uploaded = st.file_uploader(
    "Upload your resume to auto-fill the form below",
    type=["pdf", "docx"],
    help="Text-based PDF or DOCX files only (max 10 MB). Scanned image PDFs are detected with a friendly notice.",
)

col_up1, col_up2 = st.columns([3, 1])
with col_up2:
    if st.button("Start Blank Form", use_container_width=True):
        st.session_state["draft_profile"] = create_empty_profile("manual")
        st.session_state["last_uploaded_sig"] = None
        st.session_state["form_version"] += 1
        st.rerun()

if uploaded is not None:
    file_bytes = uploaded.getvalue()
    file_sig = (uploaded.name, len(file_bytes))

    # Only re-parse when a new file is uploaded (avoids overwriting manual edits!)
    if st.session_state["last_uploaded_sig"] != file_sig:
        with st.spinner("Reading resume and extracting skills with spaCy..."):
            parsed, error = parse_resume_to_profile(file_bytes, uploaded.name)

        if error:
            st.error(f"⚠️ {error}")
            st.session_state["last_uploaded_sig"] = file_sig
        else:
            st.session_state["draft_profile"] = parsed
            st.session_state["last_uploaded_sig"] = file_sig
            st.session_state["form_version"] += 1
            st.success(
                f"✅ Parsed **{uploaded.name}** and found **{len(parsed['skills'])} skills**! "
                "Please review and correct the pre-filled form below before saving."
            )
            st.rerun()
    elif st.session_state["draft_profile"].get("source") == "resume":
        st.info(
            f"Resume **{uploaded.name}** is loaded into the form below. "
            "Edit any field if needed, then click **Save Common Profile**."
        )

st.divider()

# ---------------------------------------------------------------------------
# Helpers to display/parse structured rows cleanly in text areas
# ---------------------------------------------------------------------------
def _exp_to_text(items):
    lines = []
    for it in items or []:
        lines.append(
            f"{it.get('role', '')} | {it.get('company', '')} | {it.get('start', '')} | "
            f"{it.get('end', '')} | {it.get('details', '').replace(chr(10), ' ')}"
        )
    return "\n".join(lines)


def _text_to_exp(text):
    items = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        parts += [""] * (5 - len(parts))
        items.append({
            "role": parts[0],
            "company": parts[1],
            "start": parts[2],
            "end": parts[3],
            "details": parts[4],
        })
    return items


def _proj_to_text(items):
    lines = []
    for it in items or []:
        lines.append(f"{it.get('title', '')} | {it.get('tech', '')} | {it.get('description', '')}")
    return "\n".join(lines)


def _text_to_proj(text):
    items = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        parts += [""] * (3 - len(parts))
        items.append({"title": parts[0], "tech": parts[1], "description": parts[2]})
    return items


# ---------------------------------------------------------------------------
# Option 2: Manual / Pre-filled Editable Form (Produces ONE Common Profile)
# ---------------------------------------------------------------------------
draft = normalize_profile(st.session_state["draft_profile"])
fv = st.session_state["form_version"]
source_badge = "📄 Resume Upload (editable)" if draft["source"] == "resume" else "✍️ Manual Entry"

st.subheader(f"Option 2 — Review & Edit Profile  ({source_badge})")
st.caption("Notice: Your name, email, and phone are kept private and are never sent to Gemini AI.")

with st.form(key=f"common_profile_form_{fv}"):
    c1, c2, c3 = st.columns(3)
    with c1:
        name = st.text_input("Full Name *", value=draft["name"], placeholder="e.g., Priya Sharma")
    with c2:
        email = st.text_input("Email", value=draft["email"], placeholder="e.g., priya@example.com")
    with c3:
        phone = st.text_input("Phone", value=draft["phone"], placeholder="e.g., +91 98765 43210")

    c4, c5, c6 = st.columns(3)
    with c4:
        edu_idx = education_options.index(draft["education"]) if draft["education"] in education_options else 0
        education = st.selectbox("Education / Degree *", options=education_options, index=edu_idx)
    with c5:
        branch = st.text_input(
            "Branch / Major *",
            value=draft["branch"],
            placeholder="e.g., Computer Science & Engineering",
        )
    with c6:
        graduation_year = st.text_input("Graduation Year", value=draft["graduation_year"], placeholder="e.g., 2026")

    st.markdown("#### Career Preferences")
    p1, p2, p3 = st.columns(3)
    with p1:
        ind_idx = industries.index(draft["preferred_industry"]) if draft["preferred_industry"] in industries else 0
        preferred_industry = st.selectbox("Preferred Industry *", options=industries, index=ind_idx)
    with p2:
        role_idx = roles.index(draft["preferred_role"]) if draft["preferred_role"] in roles else 0
        preferred_role = st.selectbox("Preferred Role *", options=roles, index=role_idx)
    with p3:
        preferred_location = st.text_input(
            "Preferred Location",
            value=draft["preferred_location"],
            placeholder="e.g., Bengaluru, Pune, Remote",
        )

    st.markdown("#### Skills")
    # Ensure any parsed skill outside the default list still appears as selectable
    skill_options = sorted(set(all_skills) | set(draft["skills"]), key=str.lower)
    known_defaults = [s for s in draft["skills"] if s in skill_options]
    selected_skills = st.multiselect(
        "Select Skills (extracted skills are pre-selected)",
        options=skill_options,
        default=known_defaults,
    )
    extra_skills_text = st.text_input(
        "Additional Custom Skills (comma-separated)",
        value="",
        placeholder="e.g., Next.js, LangChain, SAP FICO",
    )

    st.markdown("#### Experience")
    st.caption("One entry per line: `Role | Company | Start | End | Short summary or impact`")
    exp_text = st.text_area(
        "Work Experience / Internships",
        value=_exp_to_text(draft["experience"]),
        height=110,
        placeholder="Data Intern | Infosys | May 2025 | Jul 2025 | Built SQL dashboards that reduced reporting time by 30%",
    )

    st.markdown("#### Projects")
    st.caption("One project per line: `Project Title | Technologies | Short description`")
    proj_text = st.text_area(
        "Projects",
        value=_proj_to_text(draft["projects"]),
        height=110,
        placeholder="Skillora | Python, Streamlit, spaCy | Built a job recommendation and skill gap analyzer app",
    )

    st.markdown("#### Certifications")
    cert_text = st.text_area(
        "Certifications (one per line)",
        value="\n".join(draft["certifications"]),
        height=85,
        placeholder="AWS Certified Cloud Practitioner\nGoogle Data Analytics Certificate",
    )

    submitted = st.form_submit_button("💾 Save Common Profile", type="primary", use_container_width=True)

if submitted:
    custom_skills = [s.strip() for s in extra_skills_text.split(",") if s.strip()]
    merged_skills = selected_skills + custom_skills
    certifications = [c.strip() for c in cert_text.splitlines() if c.strip()]

    saved_profile = normalize_profile(
        {
            "source": draft["source"],
            "name": name,
            "email": email,
            "phone": phone,
            "education": education,
            "branch": branch,
            "graduation_year": graduation_year,
            "skills": merged_skills,
            "experience": _text_to_exp(exp_text),
            "projects": _text_to_proj(proj_text),
            "certifications": certifications,
            "preferred_industry": preferred_industry,
            "preferred_role": preferred_role,
            "preferred_location": preferred_location,
            "raw_text": draft["raw_text"],
        }
    )

    # Gentle validation (never blocks students harshly)
    warnings = []
    if not saved_profile["name"]:
        warnings.append("Name is blank.")
    if not saved_profile["skills"]:
        warnings.append("No skills selected yet — add at least a few skills for accurate matching.")
    if not saved_profile["preferred_role"]:
        warnings.append("Select a Preferred Role so skill gaps and benchmarks work accurately.")

    st.session_state["user_profile"] = saved_profile
    st.session_state["draft_profile"] = saved_profile

    # Phase 5: automatically persist to SQLite if user is logged in
    if st.session_state.get("user_id"):
        from services import save_user_profile

        save_user_profile(st.session_state["user_id"], saved_profile)
        st.success("✅ Common user profile saved to your SQLite account!")
    else:
        st.success("✅ Common user profile saved for this session! (Log in on Home to persist in SQLite.)")
    for w in warnings:
        st.warning(f"Tip: {w}")

# ---------------------------------------------------------------------------
# Saved Profile Preview (shows the unified JSON schema clearly for viva!)
# ---------------------------------------------------------------------------
if st.session_state.get("user_profile"):
    st.divider()
    prof = st.session_state["user_profile"]
    st.subheader("Saved Profile Summary")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Source", "Resume" if prof["source"] == "resume" else "Manual")
    m2.metric("Skills", len(prof["skills"]))
    m3.metric("Experience", len(prof["experience"]))
    m4.metric("Projects", len(prof["projects"]))

    if prof.get("skills"):
        st.markdown("**Skills Saved**")
        render_skill_chips(prof["skills"], variant="neutral", max_items=30)

    with st.expander("View Common Profile JSON (great for viva demo)"):
        display_copy = {k: v for k, v in prof.items() if k != "raw_text"}
        st.json(display_copy)

    if prof.get("raw_text"):
        with st.expander("View Extracted Resume Text"):
            st.text(prof["raw_text"][:4000])
