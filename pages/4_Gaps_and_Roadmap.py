"""
pages/4_Gaps_and_Roadmap.py — Phase 4: Skill Gaps, What-If Simulator & Roadmap.

Tab 1 — Prioritized Skill Gaps:
  • Missing skills ranked by demand across matched jobs + role benchmark.
  • Industry-specific suggestions, certifications, project ideas & YouTube tutorials.
  • Optional Gemini written advice (anonymized — NO names or contacts sent!).

Tab 2 — What-If Simulator:
  • Select skills you plan to learn and watch your role overlap & job match scores jump!

Tab 3 — Week-by-Week Learning Roadmap:
  • Enter available study hours/week and get a clear week-by-week plan.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analyzer import (
    analyze_skill_gaps,
    generate_learning_roadmap,
    simulate_what_if,
)
from parser import load_skills_catalog
from services import (
    fetch_youtube_tutorials,
    generate_career_advice,
    load_sample_data,
)
from theme import get_accent_colors, get_settings, render_page_header, style_plotly

settings = get_settings()
accent = get_accent_colors()
sw_pct = int(settings.get("skill_weight_pct", 60))
tw_pct = 100 - sw_pct
skill_weight = sw_pct / 100.0

render_page_header(
    "Step 4 • Growth Plan",
    "Skill Gaps, Simulator & Roadmap",
    "Prioritized missing skills, industry advice, video tutorials, a live What-If simulator, and your weekly roadmap.",
)

profile = st.session_state.get("user_profile")
if not profile:
    st.warning("Please create your profile in **Profile Input** first.")
    if st.button("Go to Profile Input →", type="primary"):
        st.switch_page("pages/1_Profile.py")
    st.stop()

catalog = load_skills_catalog()
roles = list(catalog.get("role_benchmarks", {}).keys())
default_role = profile.get("preferred_role") if profile.get("preferred_role") in roles else roles[0]
target_role = st.selectbox("Target Role for Gap Analysis", options=roles, index=roles.index(default_role))

sample_bundle = load_sample_data()
learning_catalog = sample_bundle.get("learning_resources", {})
matched_jobs = st.session_state.get("matched_jobs") or sample_bundle.get("sample_indian_jobs", [])

gap_items = analyze_skill_gaps(profile, target_role, learning_catalog, matched_jobs)
st.session_state["gap_items"] = gap_items

tab_gaps, tab_sim, tab_road = st.tabs(
    ["🎯 Priority Skill Gaps", "🔮 What-If Simulator", "📅 Week-by-Week Roadmap"]
)

# ---------------------------------------------------------------------------
# TAB 1: Prioritized Skill Gaps, Tutorials & Gemini Written Advice
# ---------------------------------------------------------------------------
with tab_gaps:
    st.subheader(f"Prioritized Missing Skills for {target_role}")
    if not gap_items:
        st.success("Awesome! You already cover the core benchmark skills for this role.")
    else:
        st.info(f"💡 **Industry Focus ({profile.get('preferred_industry') or 'General'}):** {gap_items[0]['industry_tip']}")

        table_df = pd.DataFrame(gap_items)[
            ["rank", "skill", "priority", "category", "estimated_hours", "certification", "project_idea"]
        ].rename(
            columns={
                "rank": "#",
                "skill": "Missing Skill",
                "priority": "Priority",
                "category": "Category",
                "estimated_hours": "Est. Hrs",
                "certification": "Recommended Certification",
                "project_idea": "Project Idea",
            }
        )
        st.dataframe(table_df, use_container_width=True, hide_index=True)

        st.markdown("#### 📺 Video Tutorials for Top Priority Gaps")
        yt_skill = st.selectbox("Fetch YouTube Tutorials for:", options=[g["skill"] for g in gap_items[:10]])
        if st.button("Search Tutorials"):
            with st.spinner(f"Finding beginner tutorials for {yt_skill}..."):
                videos, is_sample, yt_msg = fetch_youtube_tutorials(yt_skill, max_results=3)
                st.session_state["last_yt"] = (yt_skill, videos, is_sample, yt_msg)

        if st.session_state.get("last_yt"):
            v_skill, videos, v_sample, v_msg = st.session_state["last_yt"]
            if v_sample:
                st.warning(f"ℹ️ **Sample Data Mode:** {v_msg}")
            else:
                st.success(f"✅ {v_msg}")
            for vid in videos:
                st.markdown(f"- **[{vid['title']}]({vid['url']})** — _{vid['channel']}_")

    st.divider()
    st.markdown("#### ✨ Written Career Advice (Gemini API — NO Scoring, NO Personal Info Sent)")
    st.caption(
        "Only your anonymized education, branch, target role, skills list, and missing skills are sent to Gemini. "
        "**Your name, email, and phone are stripped before calling the API.**"
    )
    if st.button("Generate Written Career Advice"):
        with st.spinner("Generating concise career advice..."):
            missing_names = [g["skill"] for g in gap_items]
            advice, adv_sample, adv_msg = generate_career_advice(profile, missing_names, target_role)
            st.session_state["career_advice"] = (advice, adv_sample, adv_msg)

    if st.session_state.get("career_advice"):
        advice, adv_sample, adv_msg = st.session_state["career_advice"]
        if adv_sample:
            st.warning(f"ℹ️ **Sample Advice Mode:** {adv_msg}")
        else:
            st.success(f"✅ {adv_msg}")
        st.markdown(advice)

# ---------------------------------------------------------------------------
# TAB 2: What-If Skill Simulator
# ---------------------------------------------------------------------------
with tab_sim:
    st.subheader("🔮 What-If Simulator")
    st.caption("Select skills you plan to learn and watch your role overlap and job match scores change live!")

    sim_options = sorted({g["skill"] for g in gap_items} | set(catalog.get("role_benchmarks", {}).get(target_role, [])))
    user_low = {s.lower() for s in profile.get("skills", [])}
    sim_options = [s for s in sim_options if s.lower() not in user_low]

    chosen_skills = st.multiselect(
        "Pretend I learned these skills:",
        options=sim_options,
        default=sim_options[:2] if len(sim_options) >= 2 else sim_options,
    )

    sim_jobs = st.session_state.get("matched_jobs") or sample_bundle.get("sample_indian_jobs", [])
    if chosen_skills:
        sim = simulate_what_if(profile, chosen_skills, target_role, sim_jobs, skill_weight=skill_weight)

        c1, c2, c3 = st.columns(3)
        c1.metric(
            f"{target_role} Skill Overlap",
            f"{sim['role_overlap_after']}%",
            f"+{sim['role_gain']}% (was {sim['role_overlap_before']}%)",
        )
        c2.metric(
            "Avg. Job Match Score",
            f"{sim['avg_job_match_after']}%",
            f"+{sim['avg_job_gain']}% (was {sim['avg_job_match_before']}%)",
        )
        c3.metric("Simulated Skills Added", len(chosen_skills))

        deltas = sim["job_deltas"]
        if deltas:
            fig_sim = go.Figure()
            fig_sim.add_trace(
                go.Bar(
                    name="Before",
                    x=[d["job"] for d in deltas],
                    y=[d["before"] for d in deltas],
                    marker_color="#94a3b8",
                )
            )
            fig_sim.add_trace(
                go.Bar(
                    name="After Learning Selected Skills",
                    x=[d["job"] for d in deltas],
                    y=[d["after"] for d in deltas],
                    marker_color=accent["primary"],
                )
            )
            fig_sim.update_layout(
                barmode="group",
                title=f"Before vs. After Job Match Scores ({sw_pct}/{tw_pct} Formula)",
                yaxis=dict(title="Match Score (%)", range=[0, 100]),
            )
            style_plotly(fig_sim, height=400)
            st.plotly_chart(fig_sim, use_container_width=True)
            st.caption(f"Engine: **{sim['similarity_engine']}**")
    else:
        st.info("Pick at least one missing skill above to simulate your score improvement!")

# ---------------------------------------------------------------------------
# TAB 3: Week-by-Week Learning Roadmap
# ---------------------------------------------------------------------------
with tab_road:
    st.subheader("📅 Personalized Week-by-Week Learning Roadmap")
    r1, r2 = st.columns([1.2, 1])
    with r1:
        hours_per_week = st.slider(
            "Available Study Hours per Week",
            min_value=2,
            max_value=30,
            value=int(settings.get("default_study_hours", 8)),
            step=1,
        )
    with r2:
        max_avail = min(10, len(gap_items))
        if max_avail > 1:
            max_gap_skills = st.slider(
                "Number of Priority Skills to Plan",
                min_value=1,
                max_value=max_avail,
                value=min(5, max_avail),
            )
        else:
            max_gap_skills = max_avail
            st.metric("Priority Skills to Plan", max_gap_skills)

    roadmap = generate_learning_roadmap(gap_items[:max_gap_skills], hours_per_week=hours_per_week)
    st.session_state["roadmap"] = roadmap

    if not roadmap:
        st.info("No missing skills to schedule — try selecting another target role above!")
    else:
        total_hrs = sum(w["hours"] for w in roadmap)
        st.success(f"Planned **{len(roadmap)} weeks** ({total_hrs} total study hours at **{hours_per_week} hrs/week**).")

        for w in roadmap:
            with st.expander(f"📆 **Week {w['week']}** — {', '.join(w['skills'])}  ({w['hours']} hrs)", expanded=(w["week"] <= 3)):
                for task in w["tasks"]:
                    st.markdown(f"- {task}")
                st.caption(f"✅ **Weekly Milestone:** {w['milestone']}")
