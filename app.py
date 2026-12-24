"""
app.py — Main Entrypoint for Skillora (Login/Signup + Streamlit Multipage Router).

Uses `st.Page()` + `st.navigation()` so all pages share one clean sidebar,
branding, session state, and optional SQLite authentication.
"""

import streamlit as st

from services import init_db, load_user_profile, login_user, signup_user
from theme import apply_theme, render_skill_chips

st.set_page_config(
    page_title="Skillora — Smart Job Match & Skill Gap Analyzer",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()
apply_theme()


def home_page() -> None:
    """Landing screen with Overview, Login / Signup (salted PBKDF2 hashes), and Profile Status."""
    st.markdown(
        """
        <div class="sk-hero">
            <div class="eyebrow">Final Semester Major Project • Data Science</div>
            <h1>Skillora</h1>
            <p><strong>Smart Job Recommendation &amp; Skill Gap Analyzer</strong> — Smart job matches, clear skill paths.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            """
            <div class="sk-card">
                <div class="sk-card-icon">📊</div>
                <h3>1. Data Science &amp; Input</h3>
                <p>Explores <strong>1.34M+</strong> LinkedIn job postings with full EDA, and accepts PDF/DOCX resumes or manual form entry in one common profile.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            """
            <div class="sk-card">
                <div class="sk-card-icon">🎯</div>
                <h3>2. Transparent Scoring</h3>
                <p>Rule-based Resume Score (<strong>100 pts</strong>) and explainable Match Score (<strong>60% skill overlap + 40% text similarity</strong>) — zero LLM scoring.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            """
            <div class="sk-card">
                <div class="sk-card-icon">🧭</div>
                <h3>3. Gaps, Roadmap &amp; PDFs</h3>
                <p>Priority skill gaps, tutorials, certifications, projects, What-If simulator, weekly learning roadmap, and downloadable PDFs.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")

    # Account Login / Signup (SQLite + salted PBKDF2-SHA256)
    if st.session_state.get("user_id"):
        c_u1, c_u2 = st.columns([3, 1])
        with c_u1:
            st.success(f"🔐 Logged in as **{st.session_state['username']}** (data saved locally in SQLite).")
        with c_u2:
            if st.button("Log Out", use_container_width=True):
                st.session_state.pop("user_id", None)
                st.session_state.pop("username", None)
                st.rerun()
    else:
        with st.expander("🔐 Sign Up / Log In (Optional — Save Your Profile Locally)", expanded=False):
            tab_in, tab_up = st.tabs(["Log In", "Sign Up"])
            with tab_in:
                with st.form("login_form"):
                    u_in = st.text_input("Username")
                    p_in = st.text_input("Password", type="password")
                    if st.form_submit_button("Log In", type="primary"):
                        ok, msg, uid = login_user(u_in, p_in)
                        if ok and uid is not None:
                            st.session_state["user_id"] = uid
                            st.session_state["username"] = u_in.strip().lower()
                            saved = load_user_profile(uid)
                            if saved:
                                st.session_state["user_profile"] = saved
                                st.session_state["draft_profile"] = saved
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
            with tab_up:
                with st.form("signup_form"):
                    u_new = st.text_input("Choose Username (min 3 chars)")
                    p_new = st.text_input("Choose Password (min 6 chars)", type="password")
                    if st.form_submit_button("Create Account", type="primary"):
                        ok, msg, uid = signup_user(u_new, p_new)
                        if ok and uid is not None:
                            st.session_state["user_id"] = uid
                            st.session_state["username"] = u_new.strip().lower()
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

    profile = st.session_state.get("user_profile")
    if profile:
        source_label = "Uploaded Resume" if profile.get("source") == "resume" else "Manual Form"
        st.success(
            f"✅ Active profile: **{profile.get('name') or 'Candidate'}** "
            f"(Source: **{source_label}**, **{len(profile.get('skills', []))}** skills)."
        )
        if profile.get("skills"):
            render_skill_chips(profile["skills"], variant="neutral", max_items=18)
    else:
        st.warning("No profile saved yet. Start with **Profile Input** to upload your resume or fill in the form.")

    st.write("")
    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button("Explore Dataset & EDA →", use_container_width=True):
            st.switch_page("pages/0_Dataset_EDA.py")
    with b2:
        if st.button("Go to Profile Input →", type="primary", use_container_width=True):
            st.switch_page("pages/1_Profile.py")
    with b3:
        if st.button("Open Dashboard →", use_container_width=True):
            st.switch_page("pages/2_Dashboard.py")

    st.markdown(
        "<div class='sk-footer'>Skillora • Data Preprocessing &amp; EDA • Rule-Based Scoring • "
        "60/40 Explainable Matching • Privacy-First Design</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Sidebar Navigation (All Pages Wired!)
# ---------------------------------------------------------------------------
page_home = st.Page(home_page, title="Home & Login", icon="🏠", default=True)
page_eda = st.Page("pages/0_Dataset_EDA.py", title="Dataset & EDA", icon="📊")
page_profile = st.Page("pages/1_Profile.py", title="Profile Input", icon="📄")
page_dashboard = st.Page("pages/2_Dashboard.py", title="Dashboard", icon="📈")
page_jobs = st.Page("pages/3_Jobs.py", title="Job Matches & JD", icon="💼")
page_gaps = st.Page("pages/4_Gaps_and_Roadmap.py", title="Gaps & Roadmap", icon="🧭")
page_downloads = st.Page("pages/5_Downloads_Privacy.py", title="Downloads & Privacy", icon="📥")
page_settings = st.Page("pages/6_Settings.py", title="Settings", icon="⚙️")

st.sidebar.markdown(
    """
    <div class="sk-brand">
        <p class="sk-brand-title">🎯 Skillora</p>
        <p class="sk-brand-sub">Smart job matches, clear skill paths</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if st.session_state.get("user_id"):
    st.sidebar.success(f"👤 {st.session_state.get('username')}")
else:
    st.sidebar.caption("Guest Mode (log in on Home to persist)")

active_profile = st.session_state.get("user_profile")
if active_profile:
    st.sidebar.info(f"Profile: {active_profile.get('name') or 'Saved'} ({len(active_profile.get('skills', []))} skills)")
else:
    st.sidebar.warning("No profile saved yet")

pg = st.navigation(
    {
        "Main": [page_home],
        "Data Science": [page_eda],
        "Skillora App": [page_profile, page_dashboard, page_jobs, page_gaps, page_downloads],
        "Preferences": [page_settings],
    }
)
pg.run()
