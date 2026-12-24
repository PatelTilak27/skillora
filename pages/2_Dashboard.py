"""
pages/2_Dashboard.py — Phase 2: Skill Analysis & Interactive Dashboard.

Displays:
1. Rule-based Resume Score (0–100) with gauge chart & exact rubric table.
2. Skill Radar Chart (Your Profile vs. Target Role Benchmark).
3. Matched vs. Missing Skills chart & badge lists.
4. Experience Timeline (Plotly Gantt chart + readable summary cards).
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analyzer import (
    build_experience_timeline,
    calculate_resume_score,
    compare_skills_to_role,
    compute_category_radar,
)
from parser import load_skills_catalog
from theme import get_accent_colors, get_tokens, render_page_header, render_skill_chips, style_plotly

tokens = get_tokens()
accent = get_accent_colors()

render_page_header(
    "Step 2 • Rule-Based Analytics",
    "Skill Analysis & Dashboard",
    "Transparent 100-point resume scoring, radar coverage, skill gaps, and experience timeline — zero LLM scoring.",
)

profile = st.session_state.get("user_profile")
if not profile:
    st.warning("No profile saved yet! Please upload a resume or fill in the Profile Input form first.")
    if st.button("Go to Profile Input →", type="primary"):
        st.switch_page("pages/1_Profile.py")
    st.stop()

catalog = load_skills_catalog()
roles = list(catalog.get("role_benchmarks", {}).keys())
default_role = profile.get("preferred_role") if profile.get("preferred_role") in roles else roles[0]

col_head1, col_head2 = st.columns([2, 1])
with col_head1:
    st.markdown(
        f"**Candidate:** {profile.get('name') or 'Not provided'}  |  "
        f"**Education:** {profile.get('education') or 'N/A'} {profile.get('branch') or ''}  |  "
        f"**Source:** {'Uploaded Resume' if profile.get('source') == 'resume' else 'Manual Form'}"
    )
with col_head2:
    target_role = st.selectbox(
        "Target Role Benchmark",
        options=roles,
        index=roles.index(default_role),
        help="Switch roles to see how your radar chart and matched/missing skills change!",
    )

# Compute all Phase 2 analytics
score_result = calculate_resume_score(profile)
role_comp = compare_skills_to_role(profile.get("skills", []), target_role)
radar = compute_category_radar(profile.get("skills", []), target_role)
timeline = build_experience_timeline(profile.get("experience", []))

# ---------------------------------------------------------------------------
# Top KPI Cards
# ---------------------------------------------------------------------------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Resume Score", f"{score_result['total_score']} / 100", score_result["grade"])
k2.metric(
    "Role Skill Overlap",
    f"{role_comp['overlap_pct']}%",
    f"{len(role_comp['matched_skills'])} of {len(role_comp['required_skills'])} matched",
)
k3.metric("Missing Role Skills", len(role_comp["missing_skills"]))
k4.metric("Total Skills in Profile", len(profile.get("skills", [])))

st.divider()

# ---------------------------------------------------------------------------
# Row 1: Resume Score Gauge + Transparent Breakdown Rules
# ---------------------------------------------------------------------------
st.subheader("1. Resume Score & Transparent Scoring Rules")
g_col, b_col = st.columns([1, 1.35])

with g_col:
    score_val = score_result["total_score"]
    bar_color = "#10b981" if score_val >= 70 else ("#f59e0b" if score_val >= 50 else "#ef4444")
    fig_gauge = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score_val,
            title={"text": f"Resume Score ({score_result['grade']})", "font": {"color": tokens["text_strong"], "size": 15}},
            number={"suffix": " / 100", "font": {"color": tokens["text_strong"], "size": 34}},
            gauge={
                "axis": {"range": [0, 100], "tickfont": {"color": tokens["muted"]}},
                "bar": {"color": bar_color},
                "bgcolor": tokens["surface"],
                "bordercolor": tokens["border"],
                "steps": [
                    {"range": [0, 50], "color": tokens["gauge_s1"]},
                    {"range": [50, 70], "color": tokens["gauge_s2"]},
                    {"range": [70, 85], "color": tokens["gauge_s3"]},
                    {"range": [85, 100], "color": tokens["gauge_s4"]},
                ],
            },
        )
    )
    style_plotly(fig_gauge, height=310)
    fig_gauge.update_layout(margin=dict(l=20, r=20, t=55, b=15))
    st.plotly_chart(fig_gauge, use_container_width=True)

with b_col:
    bd_df = pd.DataFrame(score_result["breakdown"])
    bd_df["Points"] = bd_df.apply(lambda r: f"{r['score']} / {r['max_score']}", axis=1)
    st.dataframe(
        bd_df[["section", "Points", "tip"]].rename(
            columns={"section": "Scoring Rule", "tip": "Actionable Feedback"}
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        "Rule Weights: Skills & Breadth (25) + Experience Depth (25) + Projects (20) + "
        "Education & Branch (15) + Certifications (10) + Profile Completeness (5) = **100 pts**."
    )

st.divider()

# ---------------------------------------------------------------------------
# Row 2: Skill Radar Chart + Matched vs Missing Skills Chart
# ---------------------------------------------------------------------------
st.subheader(f"2. Skills Analysis vs. {target_role}")
r_col, m_col = st.columns(2)

with r_col:
    cats = radar["categories"]
    # Close the radar polygon by repeating the first point
    cats_closed = cats + [cats[0]]
    user_closed = radar["user_scores"] + [radar["user_scores"][0]]
    target_closed = radar["target_scores"] + [radar["target_scores"][0]]

    fig_radar = go.Figure()
    fig_radar.add_trace(
        go.Scatterpolar(
            r=target_closed,
            theta=cats_closed,
            fill="toself",
            name=f"{target_role} Target",
            line=dict(color="#94a3b8", dash="dash"),
            fillcolor="rgba(148, 163, 184, 0.15)",
        )
    )
    fig_radar.add_trace(
        go.Scatterpolar(
            r=user_closed,
            theta=cats_closed,
            fill="toself",
            name="Your Profile",
            line=dict(color=accent["primary"], width=2.5),
            fillcolor=tokens["soft"],
        )
    )
    fig_radar.update_layout(
        title="Skill Category Radar Chart (% Coverage)",
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=True,
    )
    style_plotly(fig_radar, height=400)
    st.plotly_chart(fig_radar, use_container_width=True)

with m_col:
    comp_df = pd.DataFrame(
        [
            {"Status": "Matched Skills", "Count": len(role_comp["matched_skills"])},
            {"Status": "Missing Skills", "Count": len(role_comp["missing_skills"])},
            {"Status": "Bonus Skills", "Count": len(role_comp["bonus_skills"])},
        ]
    )
    fig_match = px.bar(
        comp_df,
        x="Status",
        y="Count",
        color="Status",
        text="Count",
        title=f"Matched vs. Missing Skills ({target_role})",
        color_discrete_map={
            "Matched Skills": "#10b981",
            "Missing Skills": "#ef4444",
            "Bonus Skills": "#3b82f6",
        },
    )
    fig_match.update_traces(textposition="outside", textfont=dict(color=tokens["text"]))
    fig_match.update_layout(showlegend=False)
    style_plotly(fig_match, height=400)
    st.plotly_chart(fig_match, use_container_width=True)

# Clean skill badge lists below the charts
sk1, sk2, sk3 = st.columns(3)
with sk1:
    st.markdown(f"**✅ Matched ({len(role_comp['matched_skills'])})**")
    render_skill_chips(role_comp["matched_skills"], variant="matched")
with sk2:
    st.markdown(f"**⚠️ Missing ({len(role_comp['missing_skills'])})**")
    render_skill_chips(role_comp["missing_skills"], variant="missing")
with sk3:
    st.markdown(f"**⭐ Bonus Skills ({len(role_comp['bonus_skills'])})**")
    render_skill_chips(role_comp["bonus_skills"], variant="bonus", max_items=15)

st.divider()

# ---------------------------------------------------------------------------
# Row 3: Experience Timeline
# ---------------------------------------------------------------------------
st.subheader("3. Experience Timeline")
dated_entries = [t for t in timeline if t["has_dates"]]

if dated_entries:
    tl_df = pd.DataFrame(
        [
            {
                "Role": t["label"],
                "Start": t["start_date"],
                "End": t["end_date"],
                "Company": t["company"],
                "Months": t["duration_months"],
            }
            for t in dated_entries
        ]
    )
    fig_tl = px.timeline(
        tl_df,
        x_start="Start",
        x_end="End",
        y="Role",
        color="Company",
        hover_data=["Months"],
        title="Work Experience & Internship Timeline",
    )
    fig_tl.update_yaxes(autorange="reversed")
    style_plotly(fig_tl, height=max(260, 80 * len(dated_entries) + 120))
    st.plotly_chart(fig_tl, use_container_width=True)
elif timeline:
    st.info("Your experience entries are listed below (add start/end dates in Profile Input to render the timeline bar chart).")
else:
    st.info(
        "No experience entries added yet — that's completely okay for freshers! "
        "Add internships, freelance work, or campus roles in **Profile Input** to build your timeline."
    )

for item in timeline:
    with st.expander(f"💼 {item['label']}  ({item['start_label']} – {item['end_label']})"):
        if item["details"]:
            st.write(item["details"])
        else:
            st.caption("No description added.")
