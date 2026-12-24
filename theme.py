"""
theme.py — Simple Visual Theme Helper for Skillora.

Easy to explain in viva:
- Stores 5 simple accent colors and Light/Dark background colors.
- Provides 3 small helper functions:
    1. apply_theme()          -> sets page colors, font size & card look
    2. render_page_header()   -> draws the title box at the top of each page
    3. render_skill_chips()   -> shows skills as colored rounded badges
    4. style_plotly()         -> keeps Plotly charts matching Light/Dark mode
"""

from __future__ import annotations

import html
from typing import Any, Dict, Iterable

import streamlit as st

# Simple color choices for the Settings page
ACCENT_PRESETS: Dict[str, Dict[str, str]] = {
    "Royal Blue": {"primary": "#2563EB", "dark": "#1E3A8A", "soft": "#EFF6FF"},
    "Emerald":    {"primary": "#059669", "dark": "#065F46", "soft": "#ECFDF5"},
    "Indigo":     {"primary": "#4F46E5", "dark": "#312E81", "soft": "#EEF2FF"},
    "Teal":       {"primary": "#0D9488", "dark": "#115E59", "soft": "#F0FDFA"},
    "Rose":       {"primary": "#E11D48", "dark": "#881337", "soft": "#FFF1F2"},
}

DENSITY_PRESETS: Dict[str, Dict[str, str]] = {
    "Compact":                  {"font_size": "14px", "pad_top": "1.2rem"},
    "Comfortable":              {"font_size": "15px", "pad_top": "1.6rem"},
    "Large (Viva / Projector)": {"font_size": "17px", "pad_top": "1.8rem"},
}

DEFAULT_SETTINGS: Dict[str, Any] = {
    "mode": "Light",
    "accent": "Royal Blue",
    "density": "Comfortable",
    "default_job_source": "Adzuna API (India)",
    "default_study_hours": 8,
    "skill_weight_pct": 60,   # Project rule: 60% skills + 40% text
    "max_skill_chips": 18,
}

CHART_COLORS = ["#2563EB", "#0EA5E9", "#10B981", "#6366F1", "#F59E0B", "#EC4899"]


def get_settings() -> Dict[str, Any]:
    """Return current user settings (or safe defaults)."""
    cfg = dict(DEFAULT_SETTINGS)
    saved = st.session_state.get("settings")
    if isinstance(saved, dict):
        cfg.update(saved)
    if cfg["accent"] not in ACCENT_PRESETS:
        cfg["accent"] = "Royal Blue"
    if cfg["density"] not in DENSITY_PRESETS:
        cfg["density"] = "Comfortable"
    if cfg["mode"] not in {"Light", "Dark"}:
        cfg["mode"] = "Light"
    return cfg


def get_accent_colors() -> Dict[str, str]:
    """Return the active accent color dictionary."""
    return ACCENT_PRESETS[get_settings()["accent"]]


def get_tokens() -> Dict[str, str]:
    """Return simple Light or Dark color values used by CSS and Plotly."""
    cfg = get_settings()
    accent = ACCENT_PRESETS[cfg["accent"]]
    density = DENSITY_PRESETS[cfg["density"]]

    if cfg["mode"] == "Dark":
        return {
            "mode": "Dark",
            "bg": "#0F172A",
            "card": "#1E293B",
            "surface": "#1E293B",
            "text": "#F8FAFC",
            "text_strong": "#FFFFFF",
            "muted": "#CBD5E1",
            "border": "#334155",
            "grid": "#334155",
            "primary": accent["primary"],
            "dark": accent["dark"],
            "soft": f"{accent['primary']}33",
            "font_size": density["font_size"],
            "pad_top": density["pad_top"],
            "gauge_s1": "#7F1D1D",
            "gauge_s2": "#78350F",
            "gauge_s3": "#064E3B",
            "gauge_s4": "#065F46",
        }

    return {
        "mode": "Light",
        "bg": "#F8FAFC",
        "card": "#FFFFFF",
        "surface": "#FFFFFF",
        "text": "#0F172A",
        "text_strong": "#0F172A",
        "muted": "#475569",
        "border": "#CBD5E1",
        "grid": "#E2E8F0",
        "primary": accent["primary"],
        "dark": accent["dark"],
        "soft": accent["soft"],
        "font_size": density["font_size"],
        "pad_top": density["pad_top"],
        "gauge_s1": "#FEE2E2",
        "gauge_s2": "#FEF3C7",
        "gauge_s3": "#D1FAE5",
        "gauge_s4": "#A7F3D0",
    }


def apply_theme() -> None:
    """Apply simple, readable CSS matching the chosen Light/Dark mode and accent color."""
    t = get_tokens()
    scheme = "dark" if t["mode"] == "Dark" else "light"

    st.markdown(
        f"""
        <style>
            :root {{ color-scheme: {scheme}; }}
            .stApp, [data-testid="stAppViewContainer"] {{
                background-color: {t['bg']};
                color: {t['text']};
                font-size: {t['font_size']};
            }}
            .block-container {{
                padding-top: {t['pad_top']};
                max-width: 1180px;
            }}
            [data-testid="stSidebar"] {{
                background-color: {t['card']};
                border-right: 1px solid {t['border']};
            }}
            [data-testid="stHeader"] {{ background: transparent; }}

            /* Simple readable text colors in both Light & Dark */
            .stApp h1, .stApp h2, .stApp h3, .stApp h4,
            .stApp label, .stApp [data-testid="stMarkdownContainer"] p,
            .stApp [data-testid="stMarkdownContainer"] li,
            [data-testid="stSidebar"] span {{
                color: {t['text']} !important;
            }}
            .stApp [data-testid="stCaptionContainer"] p {{
                color: {t['muted']} !important;
            }}

            /* Inputs & dropdowns stay readable in Dark mode */
            .stApp input, .stApp textarea, .stApp [data-baseweb="select"] > div {{
                background-color: {t['card']} !important;
                color: {t['text']} !important;
                border-color: {t['border']} !important;
            }}
            [data-baseweb="popover"] > div, [role="option"] {{
                background-color: {t['card']} !important;
                color: {t['text']} !important;
            }}

            /* Primary button uses chosen accent color */
            .stApp button[kind="primary"], .stApp button[kind="primaryFormSubmit"] {{
                background-color: {t['primary']} !important;
                border: none !important;
                color: #FFFFFF !important;
            }}
            .stApp button[kind="primary"] *, .stApp button[kind="primaryFormSubmit"] * {{
                color: #FFFFFF !important;
            }}
            /* Secondary / normal buttons stay readable */
            .stApp button:not([kind="primary"]):not([kind="primaryFormSubmit"]) {{
                background-color: {t['card']} !important;
                color: {t['text']} !important;
                border: 1px solid {t['border']} !important;
            }}
            .stApp button:not([kind="primary"]):not([kind="primaryFormSubmit"]) * {{
                color: {t['text']} !important;
            }}

            /* Clean card boxes */
            .sk-hero {{
                padding: 1.8rem 2rem;
                border-radius: 14px;
                background: linear-gradient(135deg, {t['dark']}, {t['primary']});
                color: #FFFFFF;
                margin-bottom: 1.2rem;
            }}
            .sk-hero h1, .sk-hero p, .sk-hero strong, .sk-hero .eyebrow {{
                color: #FFFFFF !important;
                margin: 0.25rem 0;
            }}
            .sk-page-header {{
                padding: 1rem 1.3rem;
                background: {t['card']};
                border: 1px solid {t['border']};
                border-left: 5px solid {t['primary']};
                border-radius: 10px;
                margin-bottom: 1.1rem;
            }}
            .sk-page-header .eyebrow {{
                font-size: 0.72rem; font-weight: 700; text-transform: uppercase;
                color: {t['primary']} !important;
            }}
            .sk-page-header h1 {{ margin: 0.15rem 0 !important; font-size: 1.55rem !important; }}
            .sk-page-header p {{ margin: 0 !important; color: {t['muted']} !important; }}

            .sk-card {{
                background: {t['card']};
                border: 1px solid {t['border']};
                border-radius: 12px;
                padding: 1.1rem;
                height: 100%;
            }}
            .sk-card-icon {{ font-size: 1.4rem; margin-bottom: 0.4rem; }}
            .sk-card h3 {{ margin: 0 0 0.3rem 0 !important; font-size: 1rem !important; }}
            .sk-card p {{ margin: 0 !important; color: {t['muted']} !important; font-size: 0.9rem; }}

            .sk-brand {{
                padding: 0.6rem 0.75rem; border-radius: 10px;
                background: {t['soft']}; border: 1px solid {t['border']};
                margin-bottom: 0.5rem;
            }}
            .sk-brand-title {{ font-size: 1.15rem; font-weight: 800; color: {t['primary']} !important; margin: 0; }}
            .sk-brand-sub {{ font-size: 0.75rem; color: {t['muted']} !important; margin: 0; }}

            [data-testid="stMetric"] {{
                background: {t['card']};
                border: 1px solid {t['border']};
                border-top: 3px solid {t['primary']};
                border-radius: 10px;
                padding: 0.8rem 0.95rem;
            }}

            /* Simple colored skill badges */
            .sk-chip-wrap {{ display: flex; flex-wrap: wrap; gap: 0.35rem; margin: 0.3rem 0; }}
            .sk-chip {{ padding: 0.22rem 0.6rem; border-radius: 999px; font-size: 0.8rem; font-weight: 600; }}
            .sk-chip-neutral {{ background: #DBEAFE; color: #1E3A8A; }}
            .sk-chip-matched {{ background: #D1FAE5; color: #065F46; }}
            .sk-chip-missing {{ background: #FEE2E2; color: #991B1B; }}
            .sk-chip-bonus   {{ background: #E0E7FF; color: #3730A3; }}

            .sk-footer {{
                text-align: center; color: {t['muted']} !important;
                font-size: 0.82rem; margin-top: 2rem; padding-top: 1rem;
                border-top: 1px solid {t['border']};
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    """Draw a neat, consistent header box at the top of a page."""
    st.markdown(
        f"""
        <div class="sk-page-header">
            <div class="eyebrow">{html.escape(eyebrow)}</div>
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_skill_chips(skills: Iterable[str], variant: str = "neutral", max_items: int | None = None) -> None:
    """Display skills as simple rounded colored badges."""
    if max_items is None:
        max_items = int(get_settings().get("max_skill_chips", 18))
    items = [str(s).strip() for s in (skills or []) if str(s).strip()]
    if not items:
        st.caption("None yet.")
        return
    cls = f"sk-chip-{variant}" if variant in {"neutral", "matched", "missing", "bonus"} else "sk-chip-neutral"
    chips = "".join(f"<span class='sk-chip {cls}'>{html.escape(s)}</span>" for s in items[:max_items])
    if len(items) > max_items:
        chips += f"<span class='sk-chip sk-chip-neutral'>+{len(items) - max_items} more</span>"
    st.markdown(f"<div class='sk-chip-wrap'>{chips}</div>", unsafe_allow_html=True)


def style_plotly(fig, height: int | None = None):
    """Apply active Light/Dark background and text colors to any Plotly chart."""
    t = get_tokens()
    fig.update_layout(
        paper_bgcolor=t["card"],
        plot_bgcolor=t["card"],
        font=dict(color=t["text"]),
        title_font=dict(color=t["text"]),
        legend=dict(font=dict(color=t["text"])),
        margin=dict(l=20, r=20, t=50, b=25),
        **({"height": height} if height else {}),
    )
    fig.update_xaxes(gridcolor=t["grid"], tickfont=dict(color=t["muted"]), title_font=dict(color=t["text"]))
    fig.update_yaxes(gridcolor=t["grid"], tickfont=dict(color=t["muted"]), title_font=dict(color=t["text"]))
    # Also color radar (polar) charts cleanly in Dark mode
    if any(getattr(tr, "type", "") == "scatterpolar" for tr in (fig.data or [])):
        fig.update_layout(
            polar=dict(
                bgcolor=t["card"],
                radialaxis=dict(gridcolor=t["grid"], tickfont=dict(color=t["muted"])),
                angularaxis=dict(gridcolor=t["grid"], tickfont=dict(color=t["text"])),
            )
        )
    return fig
