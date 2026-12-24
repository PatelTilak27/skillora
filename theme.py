"""
theme.py — Shared Visual Theme, User Customizations & Reusable UI Helpers for Skillora.

Carefully handles BOTH Light and Dark mode across every Streamlit widget
(inputs, text areas, selectboxes, BaseWeb popovers/dropdowns, multiselect tags,
buttons, file uploaders, alerts, tabs, expanders, sliders, dataframes, sidebar,
and Plotly charts — including polar radar & gauge charts!).
"""

from __future__ import annotations

import html
from typing import Any, Dict, Iterable

import streamlit as st

ACCENT_PRESETS: Dict[str, Dict[str, str]] = {
    "Royal Blue": {"primary": "#2563EB", "primary_light": "#3B82F6", "dark": "#1E3A8A", "soft": "#EFF6FF", "border": "#BFDBFE", "hero_mid": "#1E3A8A"},
    "Emerald": {"primary": "#059669", "primary_light": "#10B981", "dark": "#065F46", "soft": "#ECFDF5", "border": "#A7F3D0", "hero_mid": "#065F46"},
    "Indigo": {"primary": "#4F46E5", "primary_light": "#6366F1", "dark": "#312E81", "soft": "#EEF2FF", "border": "#C7D2FE", "hero_mid": "#312E81"},
    "Teal": {"primary": "#0D9488", "primary_light": "#14B8A6", "dark": "#115E59", "soft": "#F0FDFA", "border": "#99F6E4", "hero_mid": "#115E59"},
    "Rose": {"primary": "#E11D48", "primary_light": "#F43F5E", "dark": "#881337", "soft": "#FFF1F2", "border": "#FECDD3", "hero_mid": "#9F1239"},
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


def get_accent_colors() -> Dict[str, str]:
    """Return the active accent preset dict (useful for Plotly bar/trace colors)."""
    return ACCENT_PRESETS[get_settings()["accent"]]


def get_tokens() -> Dict[str, str]:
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
            "surface": "#1E293B",          # Inputs, dropdowns, buttons, hover states
            "surface_hover": "#334155",
            "sidebar": "#0F172A",
            "text": "#F1F5F9",
            "text_strong": "#FFFFFF",
            "muted": "#94A3B8",
            "placeholder": "#64748B",
            "border": "#334155",
            "grid": "#1E293B",
            "primary": accent["primary_light"],
            "primary_solid": accent["primary"],
            "dark": accent["dark"],
            "soft": f"{accent['primary']}2E",
            "soft_border": f"{accent['primary_light']}66",
            "hero_mid": accent["hero_mid"],
            "font_size": density["font_size"],
            "pad_top": density["pad_top"],
            "card_pad": density["card_pad"],
            # Chips
            "chip_neutral_bg": f"{accent['primary_light']}2E",
            "chip_neutral_fg": "#E0F2FE",
            "chip_neutral_bd": f"{accent['primary_light']}66",
            "chip_match_bg": "rgba(16, 185, 129, 0.20)",
            "chip_match_fg": "#6EE7B7",
            "chip_match_bd": "rgba(52, 211, 153, 0.40)",
            "chip_miss_bg": "rgba(239, 68, 68, 0.20)",
            "chip_miss_fg": "#FCA5A5",
            "chip_miss_bd": "rgba(248, 113, 113, 0.40)",
            "chip_bonus_bg": "rgba(99, 102, 241, 0.22)",
            "chip_bonus_fg": "#C7D2FE",
            "chip_bonus_bd": "rgba(129, 140, 248, 0.40)",
            # Alerts (high contrast on dark background)
            "info_bg": "rgba(59, 130, 246, 0.16)",
            "info_fg": "#BFDBFE",
            "info_bd": "rgba(96, 165, 250, 0.40)",
            "ok_bg": "rgba(16, 185, 129, 0.16)",
            "ok_fg": "#A7F3D0",
            "ok_bd": "rgba(52, 211, 153, 0.40)",
            "warn_bg": "rgba(245, 158, 11, 0.16)",
            "warn_fg": "#FDE68A",
            "warn_bd": "rgba(251, 191, 36, 0.40)",
            "err_bg": "rgba(239, 68, 68, 0.16)",
            "err_fg": "#FECACA",
            "err_bd": "rgba(248, 113, 113, 0.40)",
            # Gauge steps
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
        "surface_hover": "#F1F5F9",
        "sidebar": "#FFFFFF",
        "text": "#0F172A",
        "text_strong": "#020617",
        "muted": "#475569",
        "placeholder": "#94A3B8",
        "border": "#CBD5E1",
        "grid": "#E2E8F0",
        "primary": accent["primary"],
        "primary_solid": accent["primary"],
        "dark": accent["dark"],
        "soft": accent["soft"],
        "soft_border": accent["border"],
        "hero_mid": accent["hero_mid"],
        "font_size": density["font_size"],
        "pad_top": density["pad_top"],
        "card_pad": density["card_pad"],
        # Chips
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
        # Alerts (high contrast on light background)
        "info_bg": "#EFF6FF",
        "info_fg": "#1E3A8A",
        "info_bd": "#BFDBFE",
        "ok_bg": "#ECFDF5",
        "ok_fg": "#065F46",
        "ok_bd": "#A7F3D0",
        "warn_bg": "#FFFBEB",
        "warn_fg": "#92400E",
        "warn_bd": "#FDE68A",
        "err_bg": "#FEF2F2",
        "err_fg": "#991B1B",
        "err_bd": "#FECACA",
        # Gauge steps
        "gauge_s1": "#FEE2E2",
        "gauge_s2": "#FEF3C7",
        "gauge_s3": "#D1FAE5",
        "gauge_s4": "#A7F3D0",
    }


def apply_theme() -> None:
    """Inject Skillora's live-customizable CSS theme across ALL Streamlit widgets."""
    t = get_tokens()
    is_dark = t["mode"] == "Dark"
    color_scheme = "dark" if is_dark else "light"

    st.markdown(
        f"""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

            :root {{
                color-scheme: {color_scheme};
            }}

            /* ---- Base App Surface & Typography ---- */
            html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
                font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif !important;
                background-color: {t['bg']} !important;
                color: {t['text']} !important;
                font-size: {t['font_size']};
            }}
            [data-testid="stHeader"] {{
                background: {t['bg']} !important;
            }}
            [data-testid="stHeader"] button, [data-testid="stHeader"] svg {{
                color: {t['text']} !important;
                fill: {t['text']} !important;
            }}

            .block-container {{
                padding-top: {t['pad_top']} !important;
                padding-bottom: 3rem !important;
                max-width: 1220px;
            }}

            /* Headings & text inside main content & sidebar */
            .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {{
                color: {t['text_strong']} !important;
                letter-spacing: -0.015em;
            }}
            .stApp [data-testid="stMarkdownContainer"] p,
            .stApp [data-testid="stMarkdownContainer"] li,
            .stApp [data-testid="stMarkdownContainer"] strong,
            .stApp [data-testid="stWidgetLabel"] p,
            .stApp [data-testid="stWidgetLabel"] label,
            .stApp [data-testid="stCheckbox"] label p,
            .stApp [data-testid="stRadio"] label p {{
                color: {t['text']} !important;
            }}
            .stApp [data-testid="stMarkdownContainer"] a {{
                color: {t['primary']} !important;
            }}
            .stApp [data-testid="stCaptionContainer"] p,
            .stApp [data-testid="stCaptionContainer"] span {{
                color: {t['muted']} !important;
            }}
            .stApp code {{
                background: {t['surface']} !important;
                color: {t['primary']} !important;
                border: 1px solid {t['border']};
                border-radius: 5px;
                padding: 0.08rem 0.32rem;
            }}
            .stApp hr {{
                border-color: {t['border']} !important;
            }}

            /* ---- Sidebar ---- */
            [data-testid="stSidebar"], [data-testid="stSidebarContent"] {{
                background-color: {t['sidebar']} !important;
                color: {t['text']} !important;
            }}
            [data-testid="stSidebar"] {{
                border-right: 1px solid {t['border']};
            }}
            [data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{
                border-radius: 8px;
                margin: 2px 6px;
                font-weight: 500;
            }}
            [data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span {{
                color: {t['text']} !important;
            }}
            [data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{
                background: {t['soft']} !important;
            }}
            [data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span {{
                color: {t['primary']} !important;
                font-weight: 700 !important;
            }}
            [data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {{
                background: {t['surface_hover']} !important;
            }}
            [data-testid="stSidebar"] [data-testid="stSidebarNavSeparator"] {{
                color: {t['muted']} !important;
            }}
            [data-testid="stSidebar"] [data-testid="stSidebarNav"] header,
            [data-testid="stSidebar"] [data-testid="stSidebarNav"] span {{
                color: {t['muted']} !important;
            }}
            [data-testid="stSidebar"] svg {{
                color: {t['muted']} !important;
            }}

            /* ---- Form Controls (Text Input, Text Area, Select, Multiselect) ---- */
            .stApp input[type="text"],
            .stApp input[type="password"],
            .stApp input[type="number"],
            .stApp textarea {{
                background-color: {t['surface']} !important;
                color: {t['text']} !important;
                caret-color: {t['primary']} !important;
            }}
            .stApp input::placeholder,
            .stApp textarea::placeholder {{
                color: {t['placeholder']} !important;
                opacity: 1 !important;
            }}
            .stApp [data-baseweb="input"],
            .stApp [data-baseweb="textarea"],
            .stApp [data-baseweb="base-input"] {{
                background-color: {t['surface']} !important;
                border-color: {t['border']} !important;
                border-radius: 10px !important;
            }}
            .stApp [data-baseweb="input"]:focus-within,
            .stApp [data-baseweb="textarea"]:focus-within {{
                border-color: {t['primary']} !important;
                box-shadow: 0 0 0 1px {t['primary']} !important;
            }}
            .stApp [data-baseweb="select"] > div {{
                background-color: {t['surface']} !important;
                border-color: {t['border']} !important;
                color: {t['text']} !important;
                border-radius: 10px !important;
            }}
            .stApp [data-baseweb="select"] span,
            .stApp [data-baseweb="select"] div,
            .stApp [data-baseweb="select"] input {{
                color: {t['text']} !important;
            }}
            .stApp [data-baseweb="select"] svg {{
                fill: {t['muted']} !important;
            }}
            /* Password eye button */
            .stApp [data-baseweb="input"] button svg {{
                fill: {t['muted']} !important;
                color: {t['muted']} !important;
            }}

            /* Multiselect selected chips */
            .stApp [data-baseweb="tag"] {{
                background-color: {t['soft']} !important;
                border: 1px solid {t['soft_border']} !important;
                color: {t['text']} !important;
                border-radius: 999px !important;
            }}
            .stApp [data-baseweb="tag"] span {{
                color: {t['text']} !important;
            }}
            .stApp [data-baseweb="tag"] svg {{
                fill: {t['muted']} !important;
            }}

            /* Dropdown Popovers (rendered at <body> outside .stApp!) */
            [data-baseweb="popover"] > div,
            [data-baseweb="menu"],
            ul[role="listbox"] {{
                background-color: {t['card']} !important;
                border: 1px solid {t['border']} !important;
                color: {t['text']} !important;
                border-radius: 10px !important;
            }}
            [role="option"],
            [data-baseweb="menu"] li {{
                background-color: {t['card']} !important;
                color: {t['text']} !important;
            }}
            [role="option"] *,
            [data-baseweb="menu"] li * {{
                color: {t['text']} !important;
            }}
            [role="option"]:hover,
            [role="option"][aria-selected="true"],
            [data-baseweb="menu"] li:hover {{
                background-color: {t['surface_hover']} !important;
            }}

            /* ---- Radio, Checkbox, Slider ---- */
            .stApp [data-testid="stSlider"] [data-testid="stTickBarMin"],
            .stApp [data-testid="stSlider"] [data-testid="stTickBarMax"],
            .stApp [data-testid="stSliderThumbValue"] {{
                color: {t['text']} !important;
            }}

            /* ---- File Uploader ---- */
            .stApp [data-testid="stFileUploaderDropzone"] {{
                background-color: {t['surface']} !important;
                border: 1.5px dashed {t['border']} !important;
                border-radius: 12px !important;
                color: {t['text']} !important;
            }}
            .stApp [data-testid="stFileUploaderDropzone"] * {{
                color: {t['text']} !important;
            }}
            .stApp [data-testid="stFileUploaderDropzone"] small {{
                color: {t['muted']} !important;
            }}
            .stApp [data-testid="stFileUploaderDropzone"] button {{
                background-color: {t['card']} !important;
                color: {t['text']} !important;
                border: 1px solid {t['border']} !important;
            }}
            .stApp [data-testid="stFileUploaderFile"] * {{
                color: {t['text']} !important;
            }}

            /* ---- Buttons (Primary, Secondary, Form Submit, Download, Link) ---- */
            .stApp .stButton > button,
            .stApp .stDownloadButton > button,
            .stApp .stFormSubmitButton > button,
            .stApp .stLinkButton > a {{
                border-radius: 10px !important;
                font-weight: 600 !important;
                transition: transform 0.12s ease, box-shadow 0.12s ease, border-color 0.12s ease;
            }}
            /* Secondary / default buttons */
            .stApp .stButton > button:not([kind="primary"]),
            .stApp .stDownloadButton > button:not([kind="primary"]),
            .stApp .stFormSubmitButton > button:not([kind="primary"]),
            .stApp .stLinkButton > a {{
                background-color: {t['surface']} !important;
                color: {t['text']} !important;
                border: 1px solid {t['border']} !important;
            }}
            .stApp .stButton > button:not([kind="primary"]) p,
            .stApp .stDownloadButton > button:not([kind="primary"]) p,
            .stApp .stFormSubmitButton > button:not([kind="primary"]) p,
            .stApp .stLinkButton > a p,
            .stApp .stLinkButton > a span {{
                color: {t['text']} !important;
            }}
            .stApp .stButton > button:not([kind="primary"]):hover,
            .stApp .stDownloadButton > button:not([kind="primary"]):hover,
            .stApp .stLinkButton > a:hover {{
                background-color: {t['surface_hover']} !important;
                border-color: {t['primary']} !important;
                transform: translateY(-1px);
            }}
            /* Primary buttons */
            .stApp .stButton > button[kind="primary"],
            .stApp .stDownloadButton > button[kind="primary"],
            .stApp .stFormSubmitButton > button[kind="primary"],
            .stApp .stFormSubmitButton > button[kind="primaryFormSubmit"] {{
                background: linear-gradient(135deg, {t['primary_solid']} 0%, {t['dark']} 100%) !important;
                border: none !important;
                color: #FFFFFF !important;
                box-shadow: 0 4px 12px rgba(15, 23, 42, 0.22);
            }}
            .stApp .stButton > button[kind="primary"] *,
            .stApp .stDownloadButton > button[kind="primary"] *,
            .stApp .stFormSubmitButton > button[kind="primary"] *,
            .stApp .stFormSubmitButton > button[kind="primaryFormSubmit"] * {{
                color: #FFFFFF !important;
            }}
            .stApp .stButton > button:disabled {{
                opacity: 0.5 !important;
            }}

            /* ---- Alerts (info, success, warning, error) ---- */
            .stApp [data-testid="stAlert"] {{
                border-radius: 10px !important;
            }}
            .stApp [data-testid="stAlertContentInfo"],
            .stApp div[role="alert"]:has([data-testid="stAlertContentInfo"]) {{
                background-color: {t['info_bg']} !important;
                border-color: {t['info_bd']} !important;
            }}
            .stApp [data-testid="stAlertContentInfo"] p,
            .stApp [data-testid="stAlertContentInfo"] span,
            .stApp [data-testid="stAlertContentInfo"] strong {{
                color: {t['info_fg']} !important;
            }}
            .stApp [data-testid="stAlertContentSuccess"],
            .stApp div[role="alert"]:has([data-testid="stAlertContentSuccess"]) {{
                background-color: {t['ok_bg']} !important;
                border-color: {t['ok_bd']} !important;
            }}
            .stApp [data-testid="stAlertContentSuccess"] p,
            .stApp [data-testid="stAlertContentSuccess"] span,
            .stApp [data-testid="stAlertContentSuccess"] strong {{
                color: {t['ok_fg']} !important;
            }}
            .stApp [data-testid="stAlertContentWarning"],
            .stApp div[role="alert"]:has([data-testid="stAlertContentWarning"]) {{
                background-color: {t['warn_bg']} !important;
                border-color: {t['warn_bd']} !important;
            }}
            .stApp [data-testid="stAlertContentWarning"] p,
            .stApp [data-testid="stAlertContentWarning"] span,
            .stApp [data-testid="stAlertContentWarning"] strong {{
                color: {t['warn_fg']} !important;
            }}
            .stApp [data-testid="stAlertContentError"],
            .stApp div[role="alert"]:has([data-testid="stAlertContentError"]) {{
                background-color: {t['err_bg']} !important;
                border-color: {t['err_bd']} !important;
            }}
            .stApp [data-testid="stAlertContentError"] p,
            .stApp [data-testid="stAlertContentError"] span,
            .stApp [data-testid="stAlertContentError"] strong {{
                color: {t['err_fg']} !important;
            }}

            /* ---- Hero Banner ---- */
            .sk-hero {{
                padding: 2.1rem 2.3rem;
                border-radius: 16px;
                background: linear-gradient(135deg, #0F172A 0%, {t['hero_mid']} 55%, {t['primary_solid']} 100%);
                color: #FFFFFF !important;
                box-shadow: 0 12px 30px rgba(15, 23, 42, 0.22);
                margin-bottom: 1.5rem;
            }}
            .sk-hero .eyebrow {{
                display: inline-block;
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                background: rgba(255, 255, 255, 0.16);
                border: 1px solid rgba(255, 255, 255, 0.26);
                padding: 0.24rem 0.7rem;
                border-radius: 999px;
                margin-bottom: 0.7rem;
                color: #F8FAFC !important;
            }}
            .sk-hero h1 {{
                margin: 0 !important;
                font-size: 2.15rem !important;
                font-weight: 800 !important;
                color: #FFFFFF !important;
                line-height: 1.15;
            }}
            .sk-hero p, .sk-hero strong {{
                margin: 0.5rem 0 0 0 !important;
                font-size: 1.02rem !important;
                color: rgba(255, 255, 255, 0.92) !important;
            }}

            /* ---- Consistent Page Header ---- */
            .sk-page-header {{
                padding: 1.15rem 1.45rem;
                background: {t['card']};
                border: 1px solid {t['border']};
                border-left: 5px solid {t['primary']};
                border-radius: 12px;
                box-shadow: 0 1px 4px rgba(15, 23, 42, 0.06);
                margin-bottom: 1.25rem;
            }}
            .sk-page-header .eyebrow {{
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                color: {t['primary']} !important;
                margin-bottom: 0.2rem;
            }}
            .sk-page-header h1 {{
                margin: 0 !important;
                font-size: 1.6rem !important;
                font-weight: 800 !important;
                color: {t['text_strong']} !important;
            }}
            .sk-page-header p {{
                margin: 0.3rem 0 0 0 !important;
                font-size: 0.94rem !important;
                color: {t['muted']} !important;
            }}

            /* ---- Feature & Preview Cards ---- */
            .sk-card {{
                background: {t['card']};
                border: 1px solid {t['border']};
                border-radius: 14px;
                padding: {t['card_pad']};
                height: 100%;
                box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);
                transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
            }}
            .sk-card:hover {{
                transform: translateY(-2px);
                box-shadow: 0 8px 20px rgba(15, 23, 42, 0.12);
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
                color: {t['primary']} !important;
                font-size: 1.15rem;
                margin-bottom: 0.65rem;
            }}
            .sk-card h3 {{
                margin: 0 0 0.35rem 0 !important;
                font-size: 1rem !important;
                font-weight: 700 !important;
                color: {t['text_strong']} !important;
            }}
            .sk-card p {{
                margin: 0 !important;
                font-size: 0.9rem !important;
                color: {t['muted']} !important;
                line-height: 1.5;
            }}
            .sk-card strong {{
                color: {t['text']} !important;
            }}

            /* ---- Sidebar Brand Box ---- */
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
                color: {t['primary']} !important;
                margin: 0;
            }}
            .sk-brand-sub {{
                font-size: 0.76rem;
                color: {t['muted']} !important;
                margin: 0.12rem 0 0 0;
            }}

            /* ---- KPI Metric Cards ---- */
            [data-testid="stMetric"] {{
                background: {t['card']} !important;
                border: 1px solid {t['border']} !important;
                border-top: 3px solid {t['primary']} !important;
                border-radius: 12px !important;
                padding: 0.9rem 1rem !important;
                box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
            }}
            [data-testid="stMetricLabel"] p,
            [data-testid="stMetricLabel"] div {{
                font-size: 0.78rem !important;
                font-weight: 600 !important;
                color: {t['muted']} !important;
                text-transform: uppercase;
                letter-spacing: 0.03em;
            }}
            [data-testid="stMetricValue"],
            [data-testid="stMetricValue"] div {{
                font-size: 1.48rem !important;
                font-weight: 800 !important;
                color: {t['text_strong']} !important;
            }}
            [data-testid="stMetricDelta"] div {{
                font-weight: 600 !important;
            }}

            /* ---- Skill Pill Chips ---- */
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

            /* ---- Tabs ---- */
            .stApp .stTabs [data-baseweb="tab-list"] {{
                gap: 0.4rem;
                background: {t['card']} !important;
                padding: 0.35rem;
                border-radius: 12px;
                border: 1px solid {t['border']};
                margin-bottom: 0.75rem;
            }}
            .stApp .stTabs [data-baseweb="tab"] {{
                border-radius: 8px;
                padding: 0.45rem 0.95rem;
                font-weight: 600;
                background: transparent !important;
            }}
            .stApp .stTabs [data-baseweb="tab"] p,
            .stApp .stTabs [data-baseweb="tab"] span {{
                color: {t['muted']} !important;
            }}
            .stApp .stTabs [aria-selected="true"] {{
                background: {t['soft']} !important;
            }}
            .stApp .stTabs [aria-selected="true"] p,
            .stApp .stTabs [aria-selected="true"] span {{
                color: {t['primary']} !important;
            }}
            .stApp .stTabs [data-baseweb="tab-highlight"] {{
                display: none !important;
            }}

            /* ---- Expanders, Forms, Charts, JSON & Text blocks ---- */
            .stApp [data-testid="stExpander"] {{
                background: {t['card']} !important;
                border: 1px solid {t['border']} !important;
                border-radius: 12px !important;
            }}
            .stApp [data-testid="stExpander"] summary,
            .stApp [data-testid="stExpander"] summary p,
            .stApp [data-testid="stExpander"] summary span,
            .stApp [data-testid="stExpander"] summary strong {{
                color: {t['text_strong']} !important;
            }}
            .stApp [data-testid="stExpander"] summary svg {{
                fill: {t['muted']} !important;
                color: {t['muted']} !important;
            }}
            .stApp [data-testid="stForm"] {{
                background: {t['card']} !important;
                border: 1px solid {t['border']} !important;
                border-radius: 14px !important;
                padding: 1.3rem 1.4rem;
            }}
            .stApp [data-testid="stPlotlyChart"] {{
                background: {t['card']} !important;
                border: 1px solid {t['border']} !important;
                border-radius: 12px !important;
                padding: 0.35rem;
            }}
            .stApp [data-testid="stDataFrame"] {{
                border: 1px solid {t['border']} !important;
                border-radius: 10px !important;
                overflow: hidden;
            }}
            .stApp [data-testid="stJson"],
            .stApp [data-testid="stText"] pre,
            .stApp pre {{
                background-color: {t['surface']} !important;
                color: {t['text']} !important;
                border: 1px solid {t['border']} !important;
                border-radius: 10px !important;
            }}

            /* ---- Footer ---- */
            .sk-footer {{
                text-align: center;
                color: {t['muted']} !important;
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
    """
    Apply active Light/Dark card styling & typography to ANY Plotly figure
    (bar, pie, scatter, timeline, radar polar, indicator gauge) WITHOUT
    wiping out custom axis ranges or reversals!
    """
    t = get_tokens()
    updates: Dict[str, Any] = dict(
        font=dict(family="Inter, Segoe UI, sans-serif", color=t["text"], size=12),
        paper_bgcolor=t["card"],
        plot_bgcolor=t["card"],
        title_font=dict(size=15, color=t["text_strong"], family="Inter, Segoe UI, sans-serif"),
        legend=dict(font=dict(color=t["text"]), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=t["surface"], font_color=t["text"], bordercolor=t["border"]),
        margin=dict(l=20, r=20, t=54, b=26),
        coloraxis_colorbar=dict(tickfont=dict(color=t["muted"]), title_font=dict(color=t["text"])),
    )
    if height is not None:
        updates["height"] = height
    fig.update_layout(**updates)

    # Safely update axes without overwriting custom ranges/autorange
    fig.update_xaxes(
        gridcolor=t["grid"],
        zerolinecolor=t["border"],
        linecolor=t["border"],
        tickfont=dict(color=t["muted"]),
        title_font=dict(color=t["text"]),
    )
    fig.update_yaxes(
        gridcolor=t["grid"],
        zerolinecolor=t["border"],
        linecolor=t["border"],
        tickfont=dict(color=t["muted"]),
        title_font=dict(color=t["text"]),
    )

    # Polar (Radar chart) support for Dark & Light mode (works even if layout.polar wasn't pre-set!)
    has_polar = bool(
        (getattr(fig.layout, "polar", None) and fig.layout.polar.to_plotly_json())
        or any(getattr(tr, "type", "") in {"scatterpolar", "barpolar"} for tr in (fig.data or []))
    )
    if has_polar:
        fig.update_layout(
            polar=dict(
                bgcolor=t["card"],
                radialaxis=dict(
                    gridcolor=t["grid"],
                    linecolor=t["border"],
                    tickfont=dict(color=t["muted"]),
                ),
                angularaxis=dict(
                    gridcolor=t["grid"],
                    linecolor=t["border"],
                    tickfont=dict(color=t["text"]),
                ),
            )
        )
    return fig
