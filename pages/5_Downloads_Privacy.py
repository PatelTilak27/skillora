"""
pages/5_Downloads_Privacy.py — Phase 5: PDF Downloads, Privacy Transparency & Data Deletion.

Features:
1. Download **Analysis Report PDF** for ALL users (`fpdf2` + Kaleido/Matplotlib charts).
2. Download **Generated Resume PDF** for **manual-entry** users (or preview notice).
3. Transparent Privacy Notice: exactly what is stored locally vs. sent to external APIs.
4. One-click **Save Profile to SQLite** (when logged in) and **Delete My Data / Account**.
"""

import streamlit as st

from analyzer import (
    analyze_skill_gaps,
    calculate_resume_score,
    compare_skills_to_role,
    compute_category_radar,
    generate_learning_roadmap,
)
from parser import load_skills_catalog
from pdf_export import generate_analysis_report_pdf, generate_resume_pdf
from services import (
    delete_user_data,
    get_storage_summary,
    load_sample_data,
    save_user_profile,
)
from theme import render_page_header

render_page_header(
    "Step 5 • Export & Control",
    "Downloads & Privacy",
    "Export PDF reports & resumes, inspect what data is stored or shared, and delete your account anytime.",
)

profile = st.session_state.get("user_profile")
user_id = st.session_state.get("user_id")
username = st.session_state.get("username")

# ---------------------------------------------------------------------------
# 1. PDF Downloads
# ---------------------------------------------------------------------------
st.subheader("1. Downloadable PDFs")
if not profile:
    st.warning("Create or save your profile in **Profile Input** first to generate PDFs.")
else:
    catalog = load_skills_catalog()
    roles = list(catalog.get("role_benchmarks", {}).keys())
    target_role = profile.get("preferred_role") if profile.get("preferred_role") in roles else roles[0]

    col_rep, col_res = st.columns(2)

    # --- Analysis Report PDF (ALL users) ---
    with col_rep:
        st.markdown("#### 📄 Analysis Report PDF (All Users)")
        st.write(
            "Includes Resume Score breakdown, embedded Skill Radar & Matched/Missing charts, "
            "Top Matched Jobs (60/40 formula), Priority Skill Gaps, Roadmap, and Career Advice."
        )
        if st.button("Generate Analysis Report PDF", type="primary", use_container_width=True):
            with st.spinner("Rendering charts & building PDF report..."):
                score_res = calculate_resume_score(profile)
                role_comp = compare_skills_to_role(profile.get("skills", []), target_role)
                radar_data = compute_category_radar(profile.get("skills", []), target_role)
                sample_bundle = load_sample_data()
                matched_jobs = st.session_state.get("matched_jobs") or []
                gap_items = st.session_state.get("gap_items") or analyze_skill_gaps(
                    profile, target_role, sample_bundle.get("learning_resources", {}), matched_jobs
                )
                roadmap = st.session_state.get("roadmap") or generate_learning_roadmap(gap_items[:5], 8)
                advice_state = st.session_state.get("career_advice")
                advice_text = advice_state[0] if advice_state else ""

                pdf_bytes, chart_engine = generate_analysis_report_pdf(
                    profile=profile,
                    score_result=score_res,
                    role_comp=role_comp,
                    radar_data=radar_data,
                    matched_jobs=matched_jobs,
                    gap_items=gap_items,
                    roadmap=roadmap,
                    advice_text=advice_text,
                )
                st.session_state["report_pdf"] = (pdf_bytes, chart_engine)

        if st.session_state.get("report_pdf"):
            pdf_bytes, chart_engine = st.session_state["report_pdf"]
            st.success(f"✅ Report ready! Charts rendered via **{chart_engine}**.")
            st.download_button(
                "⬇️ Download Analysis Report (.pdf)",
                data=pdf_bytes,
                file_name="Skillora_Analysis_Report.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

    # --- Generated Resume PDF (Manual-Entry Users) ---
    with col_res:
        st.markdown("#### 📝 Generated Resume PDF (Manual Entry)")
        if profile.get("source") == "manual":
            st.write(
                "Since you entered your details manually, you can download a clean, "
                "ATS-friendly single-page Resume PDF formatted by Skillora."
            )
            resume_bytes = generate_resume_pdf(profile)
            st.download_button(
                "⬇️ Download Generated Resume (.pdf)",
                data=resume_bytes,
                file_name="Skillora_Generated_Resume.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        else:
            st.info(
                "You uploaded an existing resume (`source = resume`). "
                "The **Generated Resume PDF** is enabled for users who enter their details manually "
                "(switch to **Start Blank Form** in Profile Input if you want Skillora to build a new resume PDF for you)."
            )

st.divider()

# ---------------------------------------------------------------------------
# 2. Local SQLite Account Storage
# ---------------------------------------------------------------------------
st.subheader("2. Saved Account Status")
if user_id:
    st.success(f"Logged in as **{username}** (stored locally in SQLite with salted PBKDF2-SHA256 hash).")
    if profile and st.button("💾 Sync Current Profile to SQLite"):
        save_user_profile(user_id, profile)
        st.success("Profile saved to `data/skillora.db`!")
else:
    st.info("You are currently using **Guest Mode** (data stays only in this browser session until you sign up/login on Home).")

st.divider()

# ---------------------------------------------------------------------------
# 3. Privacy Notice & Data Deletion
# ---------------------------------------------------------------------------
st.subheader("3. Privacy Notice — What Is Stored & Shared")
summary = get_storage_summary()

p1, p2 = st.columns(2)
with p1:
    st.markdown(f"**🔒 Stored Locally (`{summary['local_sqlite_file']}`)**")
    for line in summary["stored_locally"]:
        st.markdown(f"- {line}")
with p2:
    st.markdown("**🌐 Sent to External APIs (ONLY when keys are set)**")
    for line in summary["sent_to_external_apis"]:
        st.markdown(f"- {line}")

st.markdown("#### 🗑️ Delete My Data")
confirm_delete = st.checkbox("I understand this will permanently clear my profile" + (" and delete my account." if user_id else " from this session."))
if st.button("Delete My Data", disabled=not confirm_delete):
    if user_id:
        delete_user_data(user_id)
    for key in [
        "user_profile", "draft_profile", "matched_jobs", "matched_jobs_msg",
        "matched_jobs_is_sample", "matched_jobs_weight", "last_uploaded_sig",
        "gap_items", "roadmap", "career_advice", "last_jd_result", "last_yt",
        "report_pdf", "user_id", "username",
    ]:
        st.session_state.pop(key, None)
    st.success("✅ Your data has been deleted.")
    st.rerun()
