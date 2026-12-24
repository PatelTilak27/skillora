"""
theme.py — Shared Visual Theme & Reusable UI Helpers for Skillora.

Keeps styling clean, consistent, and executive across all 7 views
(Home, Dataset & EDA, Profile, Dashboard, Jobs, Gaps & Roadmap, Downloads).
"""

from __future__ import annotations

import html
from typing import Iterable

import streamlit as st

# Unified brand palette (Slate & Royal Indigo)
PALETTE = {
    "primary": "#2563EB",
    "primary_dark": "#1E3A8A",
    "accent": "#0EA5E9",
    "success": "#059669",
    "warning": "#D97706",
    "danger": "#DC2626",
    "indigo": "#4F46E5",
    "slate": "#475569",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "bg": "#F8FAFC",
    "card": "#FFFFFF",
}

CHART_COLORS = ["#2563EB", "#0EA5E9", "#10B981", "#6366F1", "#F59E0B", "#EC4899"]

PLOTLY_BASE_LAYOUT = dict(
    font=dict(family="Inter, Segoe UI, sans-serif", color="#0F172A", size=12),
    paper_bgcolor="#FFFFFF",
    plot_bgcolor="#FFFFFF",
    title=dict(font=dict(size=15, color="#0F172A", family="Inter, Segoe UI, sans-serif"), x=0.02),
    margin=dict(l=20, r=20, t=52, b=24),
    xaxis=dict(gridcolor="#F1F5F9", zerolinecolor="#E2E8F0", linecolor="#E2E8F0"),
    yaxis=dict(gridcolor="#F1F5F9", zerolinecolor="#E2E8F0", linecolor="#E2E8F0"),
)


def apply_theme() -> None:
    """Inject Skillora's clean, modern SaaS CSS theme across the active page."""
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

            html, body, [class*="css"] {
                font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
            }

            /* Balanced main content spacing */
            .block-container {
                padding-top: 1.8rem !important;
                padding-bottom: 3rem !important;
                max-width: 1220px;
            }

            /* Clean white sidebar with subtle right divider */
            [data-testid="stSidebar"] {
                background: #FFFFFF !important;
                border-right: 1px solid #E2E8F0;
            }
            [data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {
                border-radius: 8px;
                margin: 2px 6px;
                font-weight: 500;
            }

            /* Hero banner on Home */
            .sk-hero {
                position: relative;
                padding: 2.1rem 2.3rem;
                border-radius: 16px;
                background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 55%, #2563EB 100%);
                color: #FFFFFF;
                box-shadow: 0 12px 30px rgba(30, 58, 138, 0.16);
                margin-bottom: 1.5rem;
                overflow: hidden;
            }
            .sk-hero .eyebrow {
                display: inline-block;
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                background: rgba(255, 255, 255, 0.16);
                border: 1px solid rgba(255, 255, 255, 0.22);
                padding: 0.24rem 0.7rem;
                border-radius: 999px;
                margin-bottom: 0.7rem;
                color: #E0F2FE;
            }
            .sk-hero h1 {
                margin: 0 !important;
                font-size: 2.15rem !important;
                font-weight: 800 !important;
                letter-spacing: -0.025em;
                color: #FFFFFF !important;
                line-height: 1.15;
            }
            .sk-hero p {
                margin: 0.5rem 0 0 0 !important;
                font-size: 1.02rem !important;
                color: rgba(255, 255, 255, 0.88) !important;
                max-width: 720px;
            }

            /* Consistent page header across inner views */
            .sk-page-header {
                padding: 1.15rem 1.45rem;
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-left: 5px solid #2563EB;
                border-radius: 12px;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
                margin-bottom: 1.25rem;
            }
            .sk-page-header .eyebrow {
                font-size: 0.7rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                color: #2563EB;
                margin-bottom: 0.2rem;
            }
            .sk-page-header h1 {
                margin: 0 !important;
                font-size: 1.6rem !important;
                font-weight: 800 !important;
                color: #0F172A !important;
                letter-spacing: -0.02em;
                line-height: 1.2;
            }
            .sk-page-header p {
                margin: 0.3rem 0 0 0 !important;
                font-size: 0.93rem !important;
                color: #475569 !important;
            }

            /* Feature cards on Home */
            .sk-card {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
                padding: 1.2rem 1.25rem;
                height: 100%;
                box-shadow: 0 2px 6px rgba(15, 23, 42, 0.035);
                transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
            }
            .sk-card:hover {
                transform: translateY(-2px);
                box-shadow: 0 8px 20px rgba(15, 23, 42, 0.07);
                border-color: #CBD5E1;
            }
            .sk-card-icon {
                width: 38px;
                height: 38px;
                display: flex;
                align-items: center;
                justify-content: center;
                border-radius: 10px;
                background: #EFF6FF;
                color: #1D4ED8;
                font-size: 1.15rem;
                margin-bottom: 0.65rem;
            }
            .sk-card h3 {
                margin: 0 0 0.35rem 0 !important;
                font-size: 1rem !important;
                font-weight: 700 !important;
                color: #0F172A !important;
            }
            .sk-card p {
                margin: 0 !important;
                font-size: 0.88rem !important;
                color: #475569 !important;
                line-height: 1.5;
            }

            /* Brand sidebar badge */
            .sk-brand {
                padding: 0.6rem 0.75rem;
                border-radius: 12px;
                background: linear-gradient(135deg, #EFF6FF 0%, #F0F9FF 100%);
                border: 1px solid #DBEAFE;
                margin-bottom: 0.6rem;
            }
            .sk-brand-title {
                font-size: 1.18rem;
                font-weight: 800;
                color: #1E3A8A;
                letter-spacing: -0.02em;
                margin: 0;
            }
            .sk-brand-sub {
                font-size: 0.76rem;
                color: #475569;
                margin: 0.12rem 0 0 0;
            }

            /* Sleek KPI metric cards */
            [data-testid="stMetric"] {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-top: 3px solid #2563EB;
                border-radius: 12px;
                padding: 0.9rem 1rem !important;
                box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
            }
            [data-testid="stMetricLabel"] p {
                font-size: 0.8rem !important;
                font-weight: 600 !important;
                color: #64748B !important;
                text-transform: uppercase;
                letter-spacing: 0.03em;
            }
            [data-testid="stMetricValue"] {
                font-size: 1.55rem !important;
                font-weight: 800 !important;
                color: #0F172A !important;
            }

            /* Styled pill chips for skills */
            .sk-chip-wrap {
                display: flex;
                flex-wrap: wrap;
                gap: 0.4rem;
                margin-top: 0.35rem;
                margin-bottom: 0.35rem;
            }
            .sk-chip {
                display: inline-block;
                padding: 0.25rem 0.65rem;
                border-radius: 999px;
                font-size: 0.8rem;
                font-weight: 600;
                border: 1px solid transparent;
            }
            .sk-chip-neutral {
                background: #EFF6FF;
                color: #1D4ED8;
                border-color: #DBEAFE;
            }
            .sk-chip-matched {
                background: #ECFDF5;
                color: #047857;
                border-color: #A7F3D0;
            }
            .sk-chip-missing {
                background: #FEF2F2;
                color: #B91C1C;
                border-color: #FECACA;
            }
            .sk-chip-bonus {
                background: #EEF2FF;
                color: #4338CA;
                border-color: #C7D2FE;
            }

            /* Clean bordered tabs */
            .stTabs [data-baseweb="tab-list"] {
                gap: 0.4rem;
                background: #FFFFFF;
                padding: 0.35rem;
                border-radius: 12px;
                border: 1px solid #E2E8F0;
                margin-bottom: 0.75rem;
            }
            .stTabs [data-baseweb="tab"] {
                border-radius: 8px;
                padding: 0.45rem 0.95rem;
                font-weight: 600;
                color: #475569;
            }
            .stTabs [aria-selected="true"] {
                background: #EFF6FF !important;
                color: #1D4ED8 !important;
            }
            .stTabs [data-baseweb="tab-highlight"] {
                display: none;
            }

            /* Crisp buttons */
            .stButton > button, .stDownloadButton > button, .stLinkButton > a {
                border-radius: 10px !important;
                font-weight: 600 !important;
                transition: transform 0.12s ease, box-shadow 0.12s ease;
            }
            .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
                background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
                border: none !important;
                box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
            }
            .stButton > button:hover, .stDownloadButton > button:hover, .stLinkButton > a:hover {
                transform: translateY(-1px);
            }

            /* Clean white expanders */
            [data-testid="stExpander"] {
                background: #FFFFFF;
                border: 1px solid #E2E8F0 !important;
                border-radius: 12px !important;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
            }

            /* Subtle section headings */
            h2, h3 {
                letter-spacing: -0.015em;
                color: #0F172A;
            }

            /* Tidy form card */
            [data-testid="stForm"] {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
                padding: 1.3rem 1.4rem;
                box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
            }

            /* Clean footer note */
            .sk-footer {
                text-align: center;
                color: #64748B;
                font-size: 0.82rem;
                margin-top: 2rem;
                padding-top: 1rem;
                border-top: 1px solid #E2E8F0;
            }

            /* Keep Plotly charts inside subtle rounded containers */
            [data-testid="stPlotlyChart"] {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                padding: 0.35rem;
                box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    """Render a consistent executive header banner at the top of any page."""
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


def render_skill_chips(skills: Iterable[str], variant: str = "neutral", max_items: int = 24) -> None:
    """Render skills as crisp rounded pill badges instead of plain text."""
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
    """Apply Skillora's clean card typography and soft gridlines to any Plotly figure."""
    layout = dict(PLOTLY_BASE_LAYOUT)
    if height is not None:
        layout["height"] = height
    fig.update_layout(**layout)
    return fig
