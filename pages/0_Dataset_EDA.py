"""
pages/0_Dataset_EDA.py — Data Science Step 1 & 2: Preprocessing Summary & EDA.

Reads the precomputed `data/eda_stats.json` (plus previews `data/jobs_clean.csv`)
so this entire page loads instantaneously (< 0.2s) during your viva demo!
"""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from theme import CHART_COLORS, render_page_header, style_plotly

BASE_DIR = Path(__file__).resolve().parent.parent
EDA_FILE = BASE_DIR / "data" / "eda_stats.json"
CLEAN_CSV = BASE_DIR / "data" / "jobs_clean.csv"

render_page_header(
    "Data Science • Steps 1 & 2",
    "Dataset Preprocessing & EDA",
    "Cleaning, joining, and exploring 1.34M+ real LinkedIn job postings (postings + skills + summaries).",
)

if not EDA_FILE.exists():
    st.error(
        "EDA stats not found yet. Run `python prepare_dataset.py` in your terminal first "
        "to clean the 3 CSV files and generate `data/eda_stats.json`."
    )
    st.stop()

with open(EDA_FILE, "r", encoding="utf-8") as f:
    eda = json.load(f)

funnel = eda["pipeline_funnel"]

# ---------------------------------------------------------------------------
# 1. Pipeline Funnel KPIs
# ---------------------------------------------------------------------------
st.subheader("1. Data Preprocessing Pipeline Funnel")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Raw Postings Scanned", f"{funnel['raw_postings_rows']:,}")
c2.metric("Duplicates Removed", f"{funnel['duplicates_removed']:,}")
c3.metric("Usable Unique Postings", f"{funnel['usable_unique_postings']:,}")
c4.metric(
    "Clean Joined Sample",
    f"{funnel['final_clean_joined_jobs']:,}",
    delta=f"{eda['output_files']['clean_csv_mb']} MB fast CSV",
)

with st.expander("See full cleaning audit (great for viva explanation)"):
    audit_df = pd.DataFrame(
        [
            {"Step": "Raw rows in linkedin_job_postings.csv", "Count": funnel["raw_postings_rows"]},
            {"Step": "Dropped — missing job_link or job_title", "Count": funnel["dropped_missing_title_or_link"]},
            {"Step": "Dropped — duplicate job_link", "Count": funnel["duplicates_removed"]},
            {"Step": "Dropped — missing summary/NER flag", "Count": funnel["dropped_no_summary_flag"]},
            {"Step": "Usable unique postings", "Count": funnel["usable_unique_postings"]},
            {"Step": "Raw rows in job_skills.csv", "Count": funnel["raw_skills_rows"]},
            {"Step": "Non-empty skill rows", "Count": funnel["non_empty_skills_rows"]},
            {"Step": "Summary rows scanned (early stop)", "Count": funnel["scanned_summary_rows"]},
            {"Step": "Final joined clean jobs saved", "Count": funnel["final_clean_joined_jobs"]},
        ]
    )
    st.dataframe(audit_df, use_container_width=True, hide_index=True)

    miss_df = pd.DataFrame(
        [{"Column": k, "Missing Before Cleaning": v} for k, v in eda["missing_values_before_cleaning"].items()]
    )
    fig_miss = px.bar(
        miss_df,
        x="Column",
        y="Missing Before Cleaning",
        title="Missing Values Detected Before Cleaning",
        color_discrete_sequence=["#ef4444"],
    )
    style_plotly(fig_miss, height=320)
    st.plotly_chart(fig_miss, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# 2. Most In-Demand Skills (Global vs Sample)
# ---------------------------------------------------------------------------
st.subheader("2. Top Most In-Demand Skills")
skill_view = st.radio(
    "View skills from:",
    ["Full job_skills.csv (all rows)", "Clean balanced sample"],
    horizontal=True,
)
skills_data = eda["top_skills_global"][:20] if "Full" in skill_view else eda["top_skills_sample"][:20]
skills_df = pd.DataFrame(skills_data).sort_values("count", ascending=True)

fig_skills = px.bar(
    skills_df,
    x="count",
    y="skill",
    orientation="h",
    title="Top 20 Skills Mentioned in Job Postings",
    labels={"count": "Number of Jobs", "skill": "Skill"},
    color="count",
    color_continuous_scale="Blues",
)
fig_skills.update_layout(coloraxis_showscale=False)
style_plotly(fig_skills, height=540)
st.plotly_chart(fig_skills, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# 3. Domain Categories, Job Levels & Job Types
# ---------------------------------------------------------------------------
st.subheader("3. Job Market Breakdown")
col_a, col_b = st.columns(2)

with col_a:
    cat_df = pd.DataFrame(
        [{"Category": k, "Jobs": v} for k, v in eda["categories_full_dataset"].items()]
    ).sort_values("Jobs", ascending=True)
    fig_cat = px.bar(
        cat_df,
        x="Jobs",
        y="Category",
        orientation="h",
        title="Job Categories (Full Dataset)",
        color="Jobs",
        color_continuous_scale="Teal",
    )
    fig_cat.update_layout(coloraxis_showscale=False)
    style_plotly(fig_cat, height=360)
    st.plotly_chart(fig_cat, use_container_width=True)

with col_b:
    bal_df = pd.DataFrame(
        [{"Category": k, "Jobs": v} for k, v in eda["categories_clean_sample"].items()]
    ).sort_values("Jobs", ascending=True)
    fig_bal = px.bar(
        bal_df,
        x="Jobs",
        y="Category",
        orientation="h",
        title="Balanced Sample Used by Skillora",
        color="Jobs",
        color_continuous_scale="Purp",
    )
    fig_bal.update_layout(coloraxis_showscale=False)
    style_plotly(fig_bal, height=360)
    st.plotly_chart(fig_bal, use_container_width=True)

col_c, col_d = st.columns(2)
with col_c:
    lvl_df = pd.DataFrame([{"Level": k, "Jobs": v} for k, v in eda["job_levels"].items()])
    fig_lvl = px.pie(lvl_df, names="Level", values="Jobs", title="Experience Level Split", hole=0.5, color_discrete_sequence=CHART_COLORS)
    style_plotly(fig_lvl, height=340)
    st.plotly_chart(fig_lvl, use_container_width=True)

with col_d:
    type_df = pd.DataFrame([{"Work Mode": k, "Jobs": v} for k, v in eda["job_types"].items()])
    fig_type = px.pie(type_df, names="Work Mode", values="Jobs", title="Work Type Split (Onsite / Remote / Hybrid)", hole=0.5, color_discrete_sequence=["#2563EB", "#10B981", "#F59E0B"])
    style_plotly(fig_type, height=340)
    st.plotly_chart(fig_type, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# 4. Geography & Top Titles / Companies
# ---------------------------------------------------------------------------
st.subheader("4. Geography, Titles & Companies")
col_e, col_f = st.columns(2)

with col_e:
    cntry_df = pd.DataFrame([{"Country": k, "Jobs": v} for k, v in eda["countries"].items()])
    fig_cntry = px.bar(cntry_df, x="Country", y="Jobs", title="Jobs by Country", color_discrete_sequence=["#2563eb"])
    style_plotly(fig_cntry, height=360)
    st.plotly_chart(fig_cntry, use_container_width=True)

with col_f:
    city_df = pd.DataFrame(eda["top_cities"][:12]).sort_values("count", ascending=True)
    fig_city = px.bar(city_df, x="count", y="city", orientation="h", title="Top 12 Cities", color_discrete_sequence=["#0ea5e9"])
    style_plotly(fig_city, height=360)
    st.plotly_chart(fig_city, use_container_width=True)

col_g, col_h = st.columns(2)
with col_g:
    title_df = pd.DataFrame(eda["top_job_titles"][:12]).sort_values("count", ascending=True)
    fig_title = px.bar(title_df, x="count", y="title", orientation="h", title="Top 12 Job Titles", color_discrete_sequence=["#10b981"])
    style_plotly(fig_title, height=380)
    st.plotly_chart(fig_title, use_container_width=True)

with col_h:
    comp_df = pd.DataFrame(eda["top_companies"][:12]).sort_values("count", ascending=True)
    fig_comp = px.bar(comp_df, x="count", y="company", orientation="h", title="Top 12 Hiring Companies", color_discrete_sequence=["#f59e0b"])
    style_plotly(fig_comp, height=380)
    st.plotly_chart(fig_comp, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# 5. Distributions (Skill Count & Description Length)
# ---------------------------------------------------------------------------
st.subheader("5. Skill Count & Description Length Distributions")
col_i, col_j = st.columns(2)

with col_i:
    sc_df = pd.DataFrame([{"Skills per Job": k, "Jobs": v} for k, v in eda["skill_count_distribution"].items()])
    fig_sc = px.bar(sc_df, x="Skills per Job", y="Jobs", title="Number of Skills Required per Job", color_discrete_sequence=["#6366f1"])
    style_plotly(fig_sc, height=340)
    st.plotly_chart(fig_sc, use_container_width=True)

with col_j:
    wc_df = pd.DataFrame([{"Word Count Range": k, "Jobs": v} for k, v in eda["word_count_distribution"].items()])
    fig_wc = px.bar(wc_df, x="Word Count Range", y="Jobs", title="Job Description Length (Words)", color_discrete_sequence=["#ec4899"])
    style_plotly(fig_wc, height=340)
    st.plotly_chart(fig_wc, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# 6. Sample Rows Preview of Clean Joined Dataset
# ---------------------------------------------------------------------------
st.subheader("6. Preview of Preprocessed Dataset (`data/jobs_clean.csv`)")
if CLEAN_CSV.exists():
    sample_df = pd.read_csv(CLEAN_CSV, nrows=50)
    st.dataframe(
        sample_df[["title", "company", "location", "country", "job_level", "job_type", "category", "skill_count", "word_count", "skills"]],
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info(
        "The full `data/jobs_clean.csv` (29 MB, 11,972 jobs) is kept local/gitignored for fast cloud deployment — "
        "all EDA charts above are computed from the real full dataset (`data/eda_stats.json`)."
    )
st.caption(
    f"Note: LinkedIn dataset primarily covers US/UK/CA/AU jobs — live Indian job listings are fetched via "
    f"Adzuna API (country='in') in Phase 3. Generated: {eda['generated_at']} ({eda['processing_seconds']}s)."
)
