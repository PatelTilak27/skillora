"""
pages/3_Jobs.py — Phase 3: Job Recommendations & Paste Job Description Compare.

Tab 1 — Job Recommendations:
  • Switch between **Adzuna Live API (India)** (with labeled Sample fallback)
    and **Real LinkedIn Dataset (11,972 preprocessed jobs)**.
  • Filter by Location, Experience Level, Work Mode, Keyword & Minimum Match Score.
  • Shows explainable Match Score = **60% Skill Overlap + 40% Text Similarity** + Apply Link!

Tab 2 — Compare Any Job Description:
  • Paste any JD text and immediately get spaCy extracted skills + 60/40 score breakdown.
"""

import plotly.graph_objects as go
import streamlit as st

from analyzer import compare_with_pasted_jd, match_jobs
from services import fetch_adzuna_jobs, load_linkedin_jobs, load_sample_data
from theme import get_accent_colors, get_settings, render_page_header, render_skill_chips, style_plotly

settings = get_settings()
accent = get_accent_colors()
sw_pct = int(settings["skill_weight_pct"])
tw_pct = 100 - sw_pct
skill_weight = sw_pct / 100.0

render_page_header(
    "Step 3 • Explainable Matching",
    "Job Recommendations & JD Compare",
    f"Match Score = {sw_pct}% Skill Overlap + {tw_pct}% Text Similarity. Filter jobs, inspect breakdowns, or paste any JD.",
)

profile = st.session_state.get("user_profile")
if not profile:
    st.warning("Please create your profile in **Profile Input** first so we can match jobs to you.")
    if st.button("Go to Profile Input →", type="primary"):
        st.switch_page("pages/1_Profile.py")
    st.stop()

tab_jobs, tab_jd = st.tabs(["🔎 Recommended Jobs", "📋 Compare Pasted Job Description"])

# ---------------------------------------------------------------------------
# TAB 1: Job Recommendations
# ---------------------------------------------------------------------------
with tab_jobs:
    c_src, c_kw, c_loc = st.columns([1.4, 1.3, 1.1])
    with c_src:
        src_choices = ["Adzuna API (India)", "LinkedIn Dataset (11,972 real jobs)"]
        default_src = settings.get("default_job_source", src_choices[0])
        source_choice = st.radio(
            "Job Source",
            src_choices,
            index=src_choices.index(default_src) if default_src in src_choices else 0,
            horizontal=True,
        )
    with c_kw:
        default_kw = profile.get("preferred_role") or "Python Developer"
        search_kw = st.text_input("Keyword / Role", value=default_kw)
    with c_loc:
        location_filter = st.text_input("Location Filter", value=profile.get("preferred_location", ""), placeholder="e.g., Bengaluru, London, Austin")

    f1, f2, f3 = st.columns(3)
    with f1:
        exp_filter = st.selectbox("Experience Level", ["All", "Associate", "Mid senior"])
    with f2:
        type_filter = st.selectbox("Work Mode", ["All", "Onsite", "Hybrid", "Remote"])
    with f3:
        min_score = st.slider("Minimum Match Score (%)", 0, 90, 0, step=5)

    if st.button("🚀 Find & Rank Matching Jobs", type="primary"):
        with st.spinner("Fetching jobs and computing 60/40 match scores..."):
            if "Adzuna" in source_choice:
                raw_jobs, is_sample, msg = fetch_adzuna_jobs(search_kw, location_filter, max_results=20)
                if exp_filter != "All":
                    raw_jobs = [j for j in raw_jobs if j.get("job_level", "").lower() == exp_filter.lower()]
                if type_filter != "All":
                    raw_jobs = [j for j in raw_jobs if j.get("job_type", "").lower() == type_filter.lower()]
                if location_filter.strip() and is_sample:
                    low_loc = location_filter.strip().lower()
                    loc_hits = [j for j in raw_jobs if low_loc in j.get("location", "").lower()]
                    if loc_hits:
                        raw_jobs = loc_hits
            else:
                all_li = load_linkedin_jobs()
                if not all_li:
                    sample_jobs = load_sample_data().get("sample_indian_jobs", [])
                    raw_jobs = [dict(j, source="Sample Data") for j in sample_jobs]
                    is_sample = True
                    msg = (
                        "`data/jobs_clean.csv` is not bundled on this server (it is kept local for size). "
                        "Showing **Sample Indian Job Data** — run `python prepare_dataset.py` locally for all 11,972 jobs."
                    )
                else:
                    filtered = all_li
                    kw_tokens = [t.lower() for t in search_kw.split() if len(t) >= 2]
                    if kw_tokens:
                        kw_hits = [
                            j for j in filtered
                            if any(t in j["title"].lower() or t in j["category"].lower() for t in kw_tokens)
                        ]
                        if kw_hits:
                            filtered = kw_hits
                    if location_filter.strip():
                        low_loc = location_filter.strip().lower()
                        loc_hits = [
                            j for j in filtered
                            if low_loc in j["location"].lower() or low_loc in j["country"].lower() or low_loc in j["city"].lower()
                        ]
                        filtered = loc_hits
                    if exp_filter != "All":
                        filtered = [j for j in filtered if j.get("job_level", "").lower() == exp_filter.lower()]
                    if type_filter != "All":
                        filtered = [j for j in filtered if j.get("job_type", "").lower() == type_filter.lower()]

                    raw_jobs = filtered[:60]
                    is_sample = False
                    msg = (
                        f"Loaded **{len(raw_jobs)} matching real jobs** from preprocessed LinkedIn dataset "
                        f"(`data/jobs_clean.csv` — {len(all_li):,} total jobs)."
                    )

            ranked, engine = match_jobs(profile, raw_jobs, max_jobs_to_score=60, skill_weight=skill_weight)
            st.session_state["matched_jobs"] = ranked
            st.session_state["matched_jobs_msg"] = msg
            st.session_state["matched_jobs_is_sample"] = is_sample
            st.session_state["similarity_engine"] = engine
            st.session_state["matched_jobs_weight"] = sw_pct

    ranked = st.session_state.get("matched_jobs", [])
    msg = st.session_state.get("matched_jobs_msg", "")
    is_sample = st.session_state.get("matched_jobs_is_sample", False)
    engine = st.session_state.get("similarity_engine", "")
    prev_weight = st.session_state.get("matched_jobs_weight")

    if ranked and prev_weight is not None and prev_weight != sw_pct:
        st.info(
            f"Your match weight changed in Settings (**{prev_weight}% → {sw_pct}%** skill overlap). "
            "Click **Find & Rank Matching Jobs** again to refresh these scores."
        )

    if msg:
        if is_sample:
            st.warning(f"ℹ️ **Sample Data Mode:** {msg}")
        else:
            st.success(f"✅ {msg}")
        st.caption(f"Text Similarity Engine: **{engine}**")

    shown = [j for j in ranked if j.get("match_score", 0) >= min_score]
    if ranked and not shown:
        st.info("No jobs met your minimum match score filter. Lower the slider above to see results.")
    elif not ranked:
        st.info("Click **Find & Rank Matching Jobs** above to generate personalized recommendations.")

    for idx, job in enumerate(shown[:20], start=1):
        badge = "🟢" if job["match_score"] >= 65 else ("🟡" if job["match_score"] >= 45 else "🔴")
        with st.expander(
            f"{badge} **{job['match_score']}% Match** — {job['title']}  |  {job['company']}  ({job['location']})",
            expanded=(idx <= 3),
        ):
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Final Match", f"{job['match_score']}%")
            m2.metric(f"Skill Overlap ({sw_pct}%)", f"{job['skill_overlap_pct']}%", f"{job['skill_points']} pts")
            m3.metric(f"Text Similarity ({tw_pct}%)", f"{job['text_similarity_pct']}%", f"{job['text_points']} pts")
            m4.metric("Level / Type", job.get("job_level", "N/A"), job.get("job_type", ""))

            st.caption(f"Why this score? {job['explanation']}  •  Source: **{job.get('source', 'Dataset')}**")

            c_ok, c_miss = st.columns(2)
            with c_ok:
                st.markdown("**✅ Matched Skills**")
                render_skill_chips(job["matched_skills"], variant="matched")
            with c_miss:
                st.markdown("**⚠️ Missing Skills**")
                render_skill_chips(job["missing_skills"], variant="missing", max_items=12)

            if job.get("description"):
                st.write(job["description"][:420] + ("..." if len(job["description"]) > 420 else ""))

            if job.get("job_link"):
                st.link_button("Apply / View Job Posting →", job["job_link"])

# ---------------------------------------------------------------------------
# TAB 2: Paste Any Job Description
# ---------------------------------------------------------------------------
with tab_jd:
    st.subheader("Compare Your Profile Against Any Job Description")
    st.caption("Paste a job post from LinkedIn, Naukri, Internshala, or a company career page.")

    jd_text = st.text_area(
        "Paste Job Description Here",
        height=200,
        placeholder="Example: We are looking for a Junior Data Analyst skilled in Python, SQL, Power BI, Excel, Pandas, Statistics, and strong communication...",
    )

    if st.button("⚡ Compare Now", type="primary"):
        if len(jd_text.strip()) < 25:
            st.error("Please paste a longer job description (at least a sentence or two).")
        else:
            with st.spinner("Extracting skills & computing 60/40 match score..."):
                res = compare_with_pasted_jd(profile, jd_text, skill_weight=skill_weight)
                st.session_state["last_jd_result"] = res

    res = st.session_state.get("last_jd_result")
    if res:
        k1, k2, k3 = st.columns(3)
        k1.metric("Overall Match Score", f"{res['match_score']}%")
        k2.metric(f"Skill Overlap ({sw_pct}% weight)", f"{res['skill_overlap_pct']}%", f"{res['skill_points']} / {sw_pct} pts")
        k3.metric(f"Text Similarity ({tw_pct}% weight)", f"{res['text_similarity_pct']}%", f"{res['text_points']} / {tw_pct} pts")

        st.caption(f"Engine: **{res['similarity_engine']}**  •  {res['explanation']}")

        fig = go.Figure(
            go.Bar(
                x=[res["skill_points"], res["text_points"]],
                y=[f"Skill Overlap (max {sw_pct})", f"Text Similarity (max {tw_pct})"],
                orientation="h",
                marker_color=[accent["primary"], "#0ea5e9"],
                text=[f"{res['skill_points']} pts", f"{res['text_points']} pts"],
                textposition="outside",
            )
        )
        fig.update_layout(title="Match Score Breakdown (Total = 100 pts)", xaxis=dict(range=[0, max(sw_pct, tw_pct) + 14]))
        style_plotly(fig, height=250)
        st.plotly_chart(fig, use_container_width=True)

        sc1, sc2 = st.columns(2)
        with sc1:
            st.markdown("**✅ Matched Skills**")
            render_skill_chips(res["matched_skills"], variant="matched")
        with sc2:
            st.markdown("**⚠️ Missing Skills**")
            render_skill_chips(res["missing_skills"], variant="missing")
