"""
app.py — Main Entrypoint for Skillora (Login/Signup + Streamlit Multipage Router).

Uses `st.Page()` + `st.navigation()` so all pages share one clean sidebar,
branding, session state, and optional SQLite authentication.
"""

import streamlit as st

from services import init_db, load_user_profile, login_user, signup_user

st.set_page_config(
    page_title="Skillora — Smart Job Match & Skill Gap Analyzer",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

# Subtle, clean custom styling
st.markdown(
    """
    <style>
        .hero-box {
            padding: 1.4rem 1.8rem;
            border-radius: 12px;
            background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 60%, #0ea5e9 100%);
            color: white;
            margin-bottom: 1.2rem;
        }
        .hero-box h1 { margin: 0; font-size: 2rem; color: white; }
        .hero-box p { margin: 0.35rem 0 0 0; font-size: 1.05rem; opacity: 0.92; }
        .status-chip {
            display: inline-block;
            padding: 0.25rem 0.65rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
            background: #e0f2fe;
            color: #0369a1;
            margin-right: 0.4rem;
            margin-bottom: 0.4rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def home_page() -> None:
    """Landing screen with Overview, Login / Signup (salted PBKDF2 hashes), and Profile Status."""
    st.markdown(
        """
        <div class="hero-box">
            <h1>🎯 Skillora</h1>
            <p><strong>Smart Job Recommendation &amp; Skill Gap Analyzer</strong> — Smart job matches, clear skill paths.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info(
            "**1. Data Science & Input**\n\n"
            "Explores **1.34M+** LinkedIn job postings (`Dataset & EDA`) and accepts "
            "PDF/DOCX resumes or manual form entry in one common profile."
        )
    with col2:
        st.info(
            "**2. Transparent Scoring**\n\n"
            "Rule-based Resume Score (**100 pts**) and explainable Match Score "
            "(**60% skill overlap + 40% text similarity**) — zero LLM scoring."
        )
    with col3:
        st.info(
            "**3. Gaps, Roadmap & PDFs**\n\n"
            "Priority skill gaps, tutorials, certs, projects, What-If simulator, "
            "week-by-week roadmap, and downloadable PDFs."
        )

    st.divider()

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
            chips = "".join(f"<span class='status-chip'>{s}</span>" for s in profile["skills"][:18])
            st.markdown(chips, unsafe_allow_html=True)
    else:
        st.warning("No profile saved yet. Start with **Profile Input** to upload your resume or fill in the form.")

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

    st.divider()
    st.caption(
        "Build Status — ✅ Data Preprocessing & EDA | ✅ Phase 1: Input & Parsing | "
        "✅ Phase 2: Dashboard | ✅ Phase 3: Job Matching | ✅ Phase 4: Gaps, Simulator & Roadmap | "
        "✅ Phase 5: Login, Privacy & PDF Downloads"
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

st.sidebar.markdown("### 🎯 Skillora")
st.sidebar.caption("Smart job matches, clear skill paths")
st.sidebar.divider()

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
    }
)
pg.run()
