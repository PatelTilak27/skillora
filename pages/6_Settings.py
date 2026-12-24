"""
pages/6_Settings.py — Live Theme, Accent Color & Matching Customizations.

Changes apply immediately across every page in the current session.
"""

import streamlit as st

from theme import (
    ACCENT_PRESETS,
    DEFAULT_SETTINGS,
    DENSITY_PRESETS,
    get_settings,
    get_tokens,
    render_page_header,
    render_skill_chips,
)

render_page_header(
    "Preferences",
    "Settings & Customization",
    "Personalize Skillora's look, accent color, font size for demos, and default analysis preferences.",
)

current = get_settings()

# ---------------------------------------------------------------------------
# 1. Appearance Settings
# ---------------------------------------------------------------------------
col_left, col_right = st.columns([1.25, 1])

with col_left:
    st.subheader("🎨 Appearance")
    mode = st.radio(
        "Theme Mode",
        options=["Light", "Dark"],
        index=0 if current["mode"] == "Light" else 1,
        horizontal=True,
    )
    accent = st.selectbox(
        "Accent Color",
        options=list(ACCENT_PRESETS.keys()),
        index=list(ACCENT_PRESETS.keys()).index(current["accent"]),
    )
    # Visual color swatch strip (contrast-safe in BOTH Light & Dark mode!)
    tokens = get_tokens()
    swatch_html = "".join(
        f"<span style='display:inline-flex;align-items:center;gap:6px;margin-right:12px;"
        f"color:{tokens['text']};font-size:0.84rem;font-weight:{'700' if name == accent else '500'};'>"
        f"<span style='width:14px;height:14px;border-radius:999px;background:{vals['primary']};"
        f"display:inline-block;border:2px solid {tokens['text'] if name == accent else 'transparent'};'></span>"
        f"{name}</span>"
        for name, vals in ACCENT_PRESETS.items()
    )
    st.markdown(f"<div style='margin:0.2rem 0 0.8rem 0;'>{swatch_html}</div>", unsafe_allow_html=True)

    density = st.selectbox(
        "Text Size & Spacing",
        options=list(DENSITY_PRESETS.keys()),
        index=list(DENSITY_PRESETS.keys()).index(current["density"]),
        help="Pick 'Large (Viva / Projector)' when presenting on a classroom screen!",
    )

    st.divider()
    st.subheader("⚙️ Analysis Defaults")

    src_options = ["Adzuna API (India)", "LinkedIn Dataset (11,972 real jobs)"]
    default_job_source = st.selectbox(
        "Default Job Source",
        options=src_options,
        index=src_options.index(current["default_job_source"]) if current["default_job_source"] in src_options else 0,
    )
    default_study_hours = st.slider(
        "Default Weekly Study Hours (Roadmap)",
        min_value=2,
        max_value=30,
        value=int(current["default_study_hours"]),
    )
    max_skill_chips = st.slider(
        "Max Skill Badges Shown per Card",
        min_value=6,
        max_value=40,
        value=int(current["max_skill_chips"]),
    )

    st.markdown("**Match Score Weighting**")
    st.caption("Project default rule is **60% Skill Overlap + 40% Text Similarity**. You can experiment here anytime.")
    skill_weight_pct = st.slider(
        "Skill Overlap Weight (%)",
        min_value=20,
        max_value=80,
        value=int(current["skill_weight_pct"]),
        step=5,
    )
    text_weight_pct = 100 - skill_weight_pct
    st.info(f"Active formula: **{skill_weight_pct}% Skill Overlap + {text_weight_pct}% Text Similarity**")

    b1, b2 = st.columns(2)
    with b1:
        if st.button("💾 Apply Settings", type="primary", use_container_width=True):
            st.session_state["settings"] = {
                "mode": mode,
                "accent": accent,
                "density": density,
                "default_job_source": default_job_source,
                "default_study_hours": default_study_hours,
                "skill_weight_pct": skill_weight_pct,
                "max_skill_chips": max_skill_chips,
            }
            st.success("✅ Settings applied!")
            st.rerun()
    with b2:
        if st.button("↺ Reset to Defaults", use_container_width=True):
            st.session_state["settings"] = dict(DEFAULT_SETTINGS)
            st.success("Restored default Light / Royal Blue / 60-40 settings.")
            st.rerun()

# ---------------------------------------------------------------------------
# 2. Live Preview Card
# ---------------------------------------------------------------------------
with col_right:
    st.subheader("👀 Active Theme Preview")
    st.markdown(
        f"""
        <div class="sk-card">
            <div class="sk-card-icon">🎯</div>
            <h3>Skillora Card Preview ({current['mode']} • {current['accent']})</h3>
            <p>Text size: <strong>{current['density']}</strong> • Default roadmap: <strong>{current['default_study_hours']} hrs/week</strong> •
               Formula: <strong>{current['skill_weight_pct']}% / {100 - current['skill_weight_pct']}%</strong>.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    p1, p2 = st.columns(2)
    p1.metric("Sample Resume Score", "84 / 100", "Strong")
    p2.metric("Sample Job Match", "76.4%", "+12% gain")

    st.markdown("**Skill Badge Preview**")
    render_skill_chips(["Python", "SQL", "React", "Docker"], variant="matched")
    render_skill_chips(["Kubernetes", "Terraform"], variant="missing")
    render_skill_chips(["Streamlit", "spaCy"], variant="bonus")

    st.caption(
        "Tip: Click **Apply Settings** on the left after changing any option so the entire "
        "sidebar, buttons, charts, and cards update instantly."
    )
