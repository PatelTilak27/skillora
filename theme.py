"""
theme.py — Shared Visual Theme, User Customizations & Reusable UI Helpers for Skillora.

Supports live customization from pages/6_Settings.py:
  • Light / Dark theme mode
  • 5 curated accent colors (Royal Blue, Emerald, Indigo, Teal, Rose)
  • Font density (Compact, Comfortable, Large for viva projectors)
  • Default job source, weekly study hours & optional match weight slider
"""

from __future__ import annotations

import html
from typing import Any, Dict, Iterable

import streamlit as st

ACCENT_PRESETS: Dict[str, Dict[str, str]] = {
    "Royal Blue": {"primary": "#2563EB", "dark": "#1E3A8A", "soft": "#EFF6FF", "border": "#DBEAFE", "hero_mid": "#1E3A8A"},
    "Emerald": {"primary": "#059669", "dark": "#065F46", "soft": "#ECFDF5", "border": "#A7F3D0", "hero_mid": "#065F46"},
    "Indigo": {"primary": "#4F46E5", "dark": "#312E81", "soft": "#EEF2FF", "border": "#C7D2FE", "hero_mid": "#312E81"},
    "Teal": {"primary": "#0D9488", "dark": "#115E59", "soft": "#F0FDFA", "border": "#99F6E4", "hero_mid": "#115E59"},
    "Rose": {"primary": "#E11D48", "dark": "#881337", "soft": "#FFF1F2", "border": "#FECDD3", "hero_mid": "#9F1239"},
}

DENSITY_PRESETS: Dict[str, Dict[str, str]] = {
    "Compact": {"font_size": "14px", "pad_top": "1.2rem", "card_pad": "0.95rem 1.05rem"},
    "Comfortable": {"font_size": "15px", "pad_top": "1.8rem", "card_pad": "1.2rem 1.25rem"},
    "Large (Viva / Projector)": {"font_size": "17px", "pad_top": "2.0rem", "card_pad": "1.35rem 1.4rem"},
}

DEFAULT_SETTINGS: Dict[str, Any] = {
    "mode": "Light",                       # "Light" or "Dark"
    "accent": "Royal Blue",                # Key of ACCENT_PRESETS
    "density": "Comfortable",              # Key of DENSITY_PRESETS
    "default_job_source": "Adzuna API (India)",
    "default_study_hours": 8,
    "skill_weight_pct": 60,                # Project default: 60% skill + 40% text
    "max_skill_chips": 18,
}

CHART_COLORS = ["#2563EB", "#0EA5E9", "#10B981", "#6366F1", "#F59E0B", "#EC4899"]


def get_settings() -> Dict[str, Any]:
    """Return active user settings merged safely over defaults."""
    merged = dict(DEFAULT_SETTINGS)
    stored = st.session_state.get("settings")
    if isinstance(stored, dict):
        merged.update(stored)
    if merged["accent"] not in ACCENT_PRESETS:
        merged["accent"] = DEFAULT_SETTINGS["accent"]
    if merged["density"] not in DENSITY_PRESETS:
        merged["density"] = DEFAULT_SETTINGS["density"]
    if merged["mode"] not in {"Light", "Dark"}:
        merged["mode"] = "Light"
    return merged


def _tokens() -> Dict[str, str]:
    """Compute concrete CSS & Plotly colors for the active theme + accent."""
    cfg = get_settings()
    accent = ACCENT_PRESETS[cfg["accent"]]
    density = DENSITY_PRESETS[cfg["density"]]
    is_dark = cfg["mode"] == "Dark"

    if is_dark:
        return {
            "mode": "Dark",
            "bg": "#0B1120",
            "card": "#111827",
            "sidebar": "#0F172A",
            "text": "#F1F5F9",
            "muted": "#94A3B8",
            "border": "#1F2937",
            "grid": "#1E293B",
            "primary": accent["primary"],
            "dark": accent["dark"],
            "soft": "rgba(37, 99, 235, 0.16)",
            "soft_border": "#334155",
            "hero_mid": accent["hero_mid"],
            "font_size": density["font_size"],
            "pad_top": density["pad_top"],
            "card_pad": density["card_pad"],
            "chip_neutral_bg": "rgba(59, 130, 246, 0.18)",
            "chip_neutral_fg": "#93C5FD",
            "chip_neutral_bd": "rgba(96, 165, 250, 0.35)",
            "chip_match_bg": "rgba(16, 185, 129, 0.18)",
            "chip_match_fg": "#6EE7B7",
            "chip_match_bd": "rgba(52, 211, 153, 0.35)",
            "chip_miss_bg": "rgba(239, 68, 68, 0.18)",
            "chip_miss_fg": "#FCA5A5",
            "chip_miss_bd": "rgba(248, 113, 113, 0.35)",
            "chip_bonus_bg": "rgba(99, 102, 241, 0.20)",
            "chip_bonus_fg": "#C7D2FE",
            "chip_bonus_bd": "rgba(129, 140, 248, 0.35)",
        }

    return {
        "mode": "Light",
        "bg": "#F8FAFC",
        "card": "#FFFFFF",
        "sidebar": "#FFFFFF",
        "text": "#0F172A",
        "muted": "#475569",
        "border": "#E2E8F0",
        "grid": "#F1F5F9",
        "primary": accent["primary"],
        "dark": accent["dark"],
        "soft": accent["soft"],
        "soft_border": accent["border"],
        "hero_mid": accent["hero_mid"],
        "font_size": density["font_size"],
        "pad_top": density["pad_top"],
        "card_pad": density["card_pad"],
        "chip_neutral_bg": accent["soft"],
        "chip_neutral_fg": accent["dark"],
        "chip_neutral_bd": accent["border"],
        "chip_match_bg": "#ECFDF5",
        "chip_match_fg": "#047857",
        "chip_match_bd": "#A7F3D0",
        "chip_miss_bg": "#FEF2F2",
        "chip_miss_fg": "#B91C1C",
        "chip_miss_bd": "#FECACA",
        "chip_bonus_bg": "#EEF2FF",
        "chip_bonus_fg": "#4338CA",
        "chip_bonus_bd": "#C7D2FE",
    }


def apply_theme() -> None:
    """Inject Skillora's live-customizable CSS theme across the active page."""
    t = _tokens()
    st.markdown(
        f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

            html, body, .stApp {{
                font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
                background-color: {t['bg']} !important;
                color: {t['text']} !important;
                font-size: {t['font_size']};
            }}
            .stApp p, .stApp li, .stApp label, .stApp span {{
                color: {t['text']};
            }}
            .stApp [data-testid="stCaptionContainer"] p {{
                color: {t['muted']} !important;
            }}

            .block-container {{
                padding-top: {t['pad_top']} !important;
                padding-bottom: 3rem !important;
                max-width: 1220px;
            }}

            [data-testid="stSidebar"] {{
                background: {t['sidebar']} !important;
                border-right: 1px solid {t['border']};
            }}
            [data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{
                border-radius: 8px;
                margin: 2px 6px;
                font-weight: 500;
            }}
            header[data-testid="stHeader"] {{
                background: transparent !important;
            }}

            /* Hero banner */
            .sk-hero {{
                padding: 2.1rem 2.3rem;
                border-radius: 16px;
                background: linear-gradient(135deg, #0F172A 0%, {t['hero_mid']} 55%, {t['primary']} 100%);
                color: #FFFFFF;
                box-shadow: 0 12px 30px rgba(15, 23, 42, 0.20);
                margin-bottom: 1.5rem;
            }}
            .sk-hero .eyebrow {{
                display: inline-block;
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                background: rgba(255, 255, 255, 0.16);
                border: 1px solid rgba(255, 255, 255, 0.24);
                padding: 0.24rem 0.7rem;
                border-radius: 999px;
                margin-bottom: 0.7rem;
                color: #F8FAFC !important;
            }}
            .sk-hero h1 {{
                margin: 0 !important;
                font-size: 2.15rem !important;
                font-weight: 800 !important;
                letter-spacing: -0.025em;
                color: #FFFFFF !important;
                line-height: 1.15;
            }}
            .sk-hero p, .sk-hero strong {{
                margin: 0.5rem 0 0 0 !important;
                font-size: 1.02rem !important;
                color: rgba(255, 255, 255, 0.90) !important;
            }}

            /* Consistent page header */
            .sk-page-header {{
                padding: 1.15rem 1.45rem;
                background: {t['card']};
                border: 1px solid {t['border']};
                border-left: 5px solid {t['primary']};
                border-radius: 12px;
                box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
                margin-bottom: 1.25rem;
            }}
            .sk-page-header .eyebrow {{
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                color: {t['primary']};
                margin-bottom: 0.2rem;
            }}
            .sk-page-header h1 {{
                margin: 0 !important;
                font-size: 1.6rem !important;
                font-weight: 800 !important;
                color: {t['text']} !important;
                letter-spacing: -0.02em;
            }}
            .sk-page-header p {{
                margin: 0.3rem 0 0 0 !important;
                font-size: 0.94rem !important;
                color: {t['muted']} !important;
            }}

            /* Cards */
            .sk-card {{
                background: {t['card']};
                border: 1px solid {t['border']};
                border-radius: 14px;
                padding: {t['card_pad']};
                height: 100%;
                box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
                transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
            }}
            .sk-card:hover {{
                transform: translateY(-2px);
                box-shadow: 0 8px 20px rgba(15, 23, 42, 0.10);
                border-color: {t['primary']};
            }}
            .sk-card-icon {{
                width: 38px;
                height: 38px;
                display: flex;
                align-items: center;
                justify-content: center;
                border-radius: 10px;
                background: {t['soft']};
                color: {t['primary']};
                font-size: 1.15rem;
                margin-bottom: 0.65rem;
            }}
            .sk-card h3 {{
                margin: 0 0 0.35rem 0 !important;
                font-size: 1rem !important;
                font-weight: 700 !important;
                color: {t['text']} !important;
            }}
            .sk-card p, .sk-card strong {{
                margin: 0 !important;
                font-size: 0.9rem !important;
                color: {t['muted']} !important;
                line-height: 1.5;
            }}

            /* Sidebar brand box */
            .sk-brand {{
                padding: 0.65rem 0.8rem;
                border-radius: 12px;
                background: {t['soft']};
                border: 1px solid {t['soft_border']};
                margin-bottom: 0.6rem;
            }}
            .sk-brand-title {{
                font-size: 1.18rem;
                font-weight: 800;
                color: {t['primary']};
                letter-spacing: -0.02em;
                margin: 0;
            }}
            .sk-brand-sub {{
                font-size: 0.76rem;
                color: {t['muted']} !important;
                margin: 0.12rem 0 0 0;
            }}

            /* Metric cards */
            [data-testid="stMetric"] {{
                background: {t['card']};
                border: 1px solid {t['border']};
                border-top: 3px solid {t['primary']};
                border-radius: 12px;
                padding: 0.9rem 1rem !important;
                box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
            }}
            [data-testid="stMetricLabel"] p {{
                font-size: 0.78rem !important;
                font-weight: 600 !important;
                color: {t['muted']} !important;
                text-transform: uppercase;
                letter-spacing: 0.03em;
            }}
            [data-testid="stMetricValue"] {{
                font-size: 1.5rem !important;
                font-weight: 800 !important;
                color: {t['text']} !important;
            }}

            /* Skill pill chips */
            .sk-chip-wrap {{
                display: flex;
                flex-wrap: wrap;
                gap: 0.4rem;
                margin: 0.35rem 0;
            }}
            .sk-chip {{
                display: inline-block;
                padding: 0.25rem 0.65rem;
                border-radius: 999px;
                font-size: 0.8rem;
                font-weight: 600;
                border: 1px solid transparent;
            }}
            .sk-chip-neutral {{
                background: {t['chip_neutral_bg']};
                color: {t['chip_neutral_fg']} !important;
                border-color: {t['chip_neutral_bd']};
            }}
            .sk-chip-matched {{
                background: {t['chip_match_bg']};
                color: {t['chip_match_fg']} !important;
                border-color: {t['chip_match_bd']};
            }}
            .sk-chip-missing {{
                background: {t['chip_miss_bg']};
                color: {t['chip_miss_fg']} !important;
                border-color: {t['chip_miss_bd']};
            }}
            .sk-chip-bonus {{
                background: {t['chip_bonus_bg']};
                color: {t['chip_bonus_fg']} !important;
                border-color: {t['chip_bonus_bd']};
            }}

            /* Tabs */
            .stTabs [data-baseweb="tab-list"] {{
                gap: 0.4rem;
                background: {t['card']};
                padding: 0.35rem;
                border-radius: 12px;
                border: 1px solid {t['border']};
                margin-bottom: 0.75rem;
            }}
            .stTabs [data-baseweb="tab"] {{
                border-radius: 8px;
                padding: 0.45rem 0.95rem;
                font-weight: 600;
                color: {t['muted']};
            }}
            .stTabs [aria-selected="true"] {{
                background: {t['soft']} !important;
                color: {t['primary']} !important;
            }}
            .stTabs [data-baseweb="tab-highlight"] {{
                display: none;
            }}

            /* Buttons */
            .stButton > button, .stDownloadButton > button, .stLinkButton > a {{
                border-radius: 10px !important;
                font-weight: 600 !important;
                transition: transform 0.12s ease, box-shadow 0.12s ease;
            }}
            .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {{
                background: linear-gradient(135deg, {t['primary']} 0%, {t['dark']} 100%) !important;
                border: none !important;
                color: #FFFFFF !important;
                box-shadow: 0 4px 12px rgba(15, 23, 42, 0.18);
            }}
            .stButton > button[kind="primary"] p, .stDownloadButton > button[kind="primary"] p {{
                color: #FFFFFF !important;
            }}
            .stButton > button:hover, .stDownloadButton > button:hover, .stLinkButton > a:hover {{
                transform: translateY(-1px);
            }}

            /* Expanders, forms, charts */
            [data-testid="stExpander"] {{
                background: {t['card']};
                border: 1px solid {t['border']} !important;
                border-radius: 12px !important;
            }}
            [data-testid="stForm"] {{
                background: {t['card']};
                border: 1px solid {t['border']};
                border-radius: 14px;
                padding: 1.3rem 1.4rem;
            }}
            [data-testid="stPlotlyChart"] {{
                background: {t['card']};
                border: 1px solid {t['border']};
                border-radius: 12px;
                padding: 0.35rem;
            }}

            /* Footer */
            .sk-footer {{
                text-align: center;
                color: {t['muted']};
                font-size: 0.82rem;
                margin-top: 2rem;
                padding-top: 1rem;
                border-top: 1px solid {t['border']};
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    """Render a consistent header banner at the top of any page."""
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
    """Render skills as crisp rounded pill badges instead of plain comma text."""
    if max_items is None:
        max_items = int(get_settings().get("max_skill_chips", 18))
    items = [str(s).strip() for s in (skills or []) if str(s).strip()]
    if not items:
        st.caption("None yet.")
        return
    cls = {
        "neutral": "sk-chip-neutral",
        "matched": "sk-chip-matched",
        "missing": "sk-chip-missing",
        "bonus": "sk-chip-bonus",
    }.get(variant, "sk-chip-neutral")
    chips = "".join(f"<span class='sk-chip {cls}'>{html.escape(s)}</span>" for s in items[:max_items])
    if len(items) > max_items:
        chips += f"<span class='sk-chip sk-chip-neutral'>+{len(items) - max_items} more</span>"
    st.markdown(f"<div class='sk-chip-wrap'>{chips}</div>", unsafe_allow_html=True)


def style_plotly(fig, height: int | None = None):
    """Apply active Light/Dark card styling & typography to any Plotly figure."""
    t = _tokens()
    layout = dict(
        font=dict(family="Inter, Segoe UI, sans-serif", color=t["text"], size=12),
        paper_bgcolor=t["card"],
        plot_bgcolor=t["card"],
        title=dict(font=dict(size=15, color=t["text"], family="Inter, Segoe UI, sans-serif"), x=0.02),
        margin=dict(l=20, r=20, t=52, b=24),
        xaxis=dict(gridcolor=t["grid"], zerolinecolor=t["border"], linecolor=t["border"]),
        yaxis=dict(gridcolor=t["grid"], zerolinecolor=t["border"], linecolor=t["border"]),
    )
    if height is not None:
        layout["height"] = height
    fig.update_layout(**layout)
    return fig
