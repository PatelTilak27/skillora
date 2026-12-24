"""
pdf_export.py — Phase 5: Chart PNG Export (Kaleido + Matplotlib fallback) & fpdf2 PDFs.

Provides:
1. `export_radar_png()` & `export_skills_bar_png()`:
   - Tries Plotly + Kaleido first (looks crisp & matches dashboard!)
   - Automatically falls back to Matplotlib if Chrome/Kaleido is unavailable
2. `generate_analysis_report_pdf()`: Full downloadable Analysis Report PDF for ALL users
3. `generate_resume_pdf()`: Clean ATS-friendly Resume PDF for MANUAL-entry users
"""

from __future__ import annotations

import io
from typing import Any, Dict, List, Tuple

from fpdf import FPDF
from fpdf.enums import XPos, YPos
import plotly.graph_objects as go


def _safe_text(value: Any) -> str:
    """
    Convert any Unicode text cleanly to Latin-1 safe text so standard fpdf2
    Helvetica font never throws encoding errors on emojis or curly quotes.
    """
    if value is None:
        return ""
    s = str(value)
    replacements = {
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-", "\u2022": "*", "\u2192": "->",
        "\u00a0": " ", "**": "",
    }
    for old, new in replacements.items():
        s = s.replace(old, new)
    return s.encode("latin-1", "ignore").decode("latin-1").strip()


# ---------------------------------------------------------------------------
# 1. Chart Image Exporters (Plotly + Kaleido, with Matplotlib Fallback)
# ---------------------------------------------------------------------------
def export_radar_png(radar_data: Dict[str, List], target_role: str) -> Tuple[bytes, str]:
    """
    Export the Skill Radar Chart to PNG bytes.
    Tries Plotly + Kaleido first; falls back to Matplotlib if unavailable.
    """
    cats = list(radar_data.get("categories", []))
    user_scores = list(radar_data.get("user_scores", []))
    target_scores = list(radar_data.get("target_scores", []))
    if not cats:
        return b"", "None"

    # Attempt 1: Plotly + Kaleido
    try:
        fig = go.Figure()
        fig.add_trace(
            go.Scatterpolar(
                r=target_scores + [target_scores[0]],
                theta=cats + [cats[0]],
                fill="toself",
                name=f"{target_role} Target",
                line=dict(color="#94a3b8", dash="dash"),
            )
        )
        fig.add_trace(
            go.Scatterpolar(
                r=user_scores + [user_scores[0]],
                theta=cats + [cats[0]],
                fill="toself",
                name="Your Profile",
                line=dict(color="#2563eb", width=2.5),
            )
        )
        fig.update_layout(
            title=f"Skill Category Radar vs {target_role}",
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            width=640,
            height=420,
            template="plotly_white",
        )
        png = fig.to_image(format="png", scale=2)
        return png, "Plotly + Kaleido"
    except Exception:
        pass

    # Fallback: Matplotlib radar chart (always works offline with zero Chrome!)
    import math
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    angles = [n / float(len(cats)) * 2 * math.pi for n in range(len(cats))]
    angles += angles[:1]
    u_vals = user_scores + user_scores[:1]
    t_vals = target_scores + target_scores[:1]

    fig, ax = plt.subplots(figsize=(6.4, 4.4), subplot_kw=dict(polar=True))
    ax.plot(angles, t_vals, linestyle="--", color="#94a3b8", label=f"{target_role} Target")
    ax.fill(angles, t_vals, color="#94a3b8", alpha=0.12)
    ax.plot(angles, u_vals, linewidth=2.2, color="#2563eb", label="Your Profile")
    ax.fill(angles, u_vals, color="#2563eb", alpha=0.25)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(cats, fontsize=9)
    ax.set_ylim(0, 100)
    ax.set_title(f"Skill Category Radar vs {target_role}", pad=18, fontsize=11, fontweight="bold")
    ax.legend(loc="upper right", bbox_to_anchor=(1.28, 1.12), fontsize=8)

    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue(), "Matplotlib (Fallback)"


def export_skills_bar_png(matched_count: int, missing_count: int, bonus_count: int, target_role: str) -> Tuple[bytes, str]:
    """Export Matched vs Missing Skills Bar Chart PNG (Kaleido -> Matplotlib fallback)."""
    labels = ["Matched Skills", "Missing Skills", "Bonus Skills"]
    values = [matched_count, missing_count, bonus_count]
    colors = ["#10b981", "#ef4444", "#3b82f6"]

    try:
        fig = go.Figure(
            go.Bar(x=labels, y=values, text=values, textposition="outside", marker_color=colors)
        )
        fig.update_layout(
            title=f"Matched vs Missing Skills ({target_role})",
            width=600,
            height=360,
            template="plotly_white",
            yaxis_title="Number of Skills",
        )
        png = fig.to_image(format="png", scale=2)
        return png, "Plotly + Kaleido"
    except Exception:
        pass

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    bars = ax.bar(labels, values, color=colors)
    ax.bar_label(bars, padding=3, fontsize=9, fontweight="bold")
    ax.set_ylabel("Number of Skills")
    ax.set_title(f"Matched vs Missing Skills ({target_role})", fontsize=11, fontweight="bold")
    ax.set_ylim(0, max(values + [1]) * 1.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png", dpi=160)
    plt.close(fig)
    return buf.getvalue(), "Matplotlib (Fallback)"


# ---------------------------------------------------------------------------
# 2. Analysis Report PDF (For ALL Users)
# ---------------------------------------------------------------------------
class _SkilloraPDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(100, 116, 139)
            self.cell(0, 8, "Skillora - Smart Job Recommendation & Skill Gap Analyzer", align="R")
            self.ln(8)

    def footer(self):
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, f"Page {self.page_no()}", align="C")


def generate_analysis_report_pdf(
    profile: Dict[str, Any],
    score_result: Dict[str, Any],
    role_comp: Dict[str, Any],
    radar_data: Dict[str, List],
    matched_jobs: List[Dict[str, Any]],
    gap_items: List[Dict[str, Any]],
    roadmap: List[Dict[str, Any]],
    advice_text: str,
) -> Tuple[bytes, str]:
    """Build a polished multi-page Skillora Analysis Report PDF using fpdf2."""
    target_role = role_comp.get("target_role", profile.get("preferred_role", "Target Role"))

    radar_png, chart_engine = export_radar_png(radar_data, target_role)
    bar_png, _ = export_skills_bar_png(
        len(role_comp.get("matched_skills", [])),
        len(role_comp.get("missing_skills", [])),
        len(role_comp.get("bonus_skills", [])),
        target_role,
    )

    pdf = _SkilloraPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # Title Banner
    pdf.set_fill_color(30, 58, 138)
    pdf.rect(0, 0, 210, 34, "F")
    pdf.set_y(8)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 9, "Skillora Analysis Report", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, "Smart job matches, clear skill paths", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.set_y(40)
    pdf.set_text_color(15, 23, 42)

    # Candidate Summary
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, "1. Candidate Summary", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 10)
    summary_line = (
        f"Name: {_safe_text(profile.get('name') or 'Candidate')}  |  "
        f"Education: {_safe_text(profile.get('education') or 'N/A')} {_safe_text(profile.get('branch') or '')}\n"
        f"Target Role: {_safe_text(target_role)}  |  "
        f"Industry: {_safe_text(profile.get('preferred_industry') or 'N/A')}  |  "
        f"Location: {_safe_text(profile.get('preferred_location') or 'Any')}\n"
        f"Resume Score: {score_result['total_score']} / 100 ({score_result['grade']})  |  "
        f"Role Skill Overlap: {role_comp['overlap_pct']}%"
    )
    pdf.multi_cell(0, 5.5, summary_line)
    pdf.ln(3)

    # Resume Score Breakdown Table
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, "2. Resume Score Breakdown (Rule-Based, 100 Points)", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 9)
    with pdf.table(col_widths=(55, 25, 110), borders_layout="HORIZONTAL_LINES") as table:
        hdr = table.row()
        hdr.cell("Section")
        hdr.cell("Points")
        hdr.cell("Feedback Tip")
        for b in score_result.get("breakdown", []):
            r = table.row()
            r.cell(_safe_text(b["section"]))
            r.cell(f"{b['score']} / {b['max_score']}")
            r.cell(_safe_text(b["tip"]))
    pdf.ln(4)

    # Embedded Charts side by side cleanly
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, _safe_text(f"3. Visual Skills Analysis (Rendered via {chart_engine})"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    chart_y = pdf.get_y()
    if chart_y > 205:
        pdf.add_page()
        chart_y = pdf.get_y()
    if radar_png:
        pdf.image(io.BytesIO(radar_png), x=12, y=chart_y, w=92)
    if bar_png:
        pdf.image(io.BytesIO(bar_png), x=108, y=chart_y + 4, w=88)
    pdf.set_y(chart_y + 64)

    # Matched & Missing Skills
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Matched Role Skills:", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.multi_cell(0, 5, _safe_text(", ".join(role_comp.get("matched_skills", [])) or "None yet"))
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Missing Role Skills:", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.multi_cell(0, 5, _safe_text(", ".join(role_comp.get("missing_skills", [])) or "None - great coverage!"))
    pdf.ln(3)

    # Top Matched Jobs Page
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, "4. Top Recommended Jobs (60% Skill Overlap + 40% Text Similarity)", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 8.5)
    if matched_jobs:
        with pdf.table(col_widths=(62, 42, 28, 28, 30), borders_layout="HORIZONTAL_LINES") as table:
            hdr = table.row()
            hdr.cell("Job Title")
            hdr.cell("Company")
            hdr.cell("Skills (60%)")
            hdr.cell("Text (40%)")
            hdr.cell("Match Score")
            for j in matched_jobs[:8]:
                r = table.row()
                r.cell(_safe_text(j.get("title", ""))[:45])
                r.cell(_safe_text(j.get("company", ""))[:28])
                r.cell(f"{j.get('skill_overlap_pct', 0)}%")
                r.cell(f"{j.get('text_similarity_pct', 0)}%")
                r.cell(f"{j.get('match_score', 0)}%")
    else:
        pdf.cell(0, 6, "No matched jobs computed yet.", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(5)

    # Priority Skill Gaps
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, "5. Prioritized Skill Gaps & Learning Suggestions", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 8.5)
    if gap_items:
        with pdf.table(col_widths=(36, 20, 18, 56, 60), borders_layout="HORIZONTAL_LINES") as table:
            hdr = table.row()
            hdr.cell("Skill")
            hdr.cell("Priority")
            hdr.cell("Hours")
            hdr.cell("Certification")
            hdr.cell("Project Idea")
            for g in gap_items[:8]:
                r = table.row()
                r.cell(_safe_text(g["skill"]))
                r.cell(_safe_text(g["priority"]))
                r.cell(str(g["estimated_hours"]))
                r.cell(_safe_text(g["certification"])[:60])
                r.cell(_safe_text(g["project_idea"])[:65])
    else:
        pdf.cell(0, 6, "No major gaps detected!", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(5)

    # Week-by-Week Roadmap
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, "6. Week-by-Week Learning Roadmap", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 9)
    if roadmap:
        for w in roadmap[:10]:
            pdf.set_font("Helvetica", "B", 9.5)
            pdf.cell(0, 5.5, _safe_text(f"Week {w['week']} ({w['hours']} hrs): {', '.join(w['skills'])}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 8.5)
            pdf.multi_cell(0, 4.5, _safe_text(f"Milestone: {w['milestone']}"))
            pdf.ln(1)
    else:
        pdf.cell(0, 6, "Open the Gaps & Roadmap page to generate a custom roadmap.", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)

    # Written Career Advice
    if advice_text:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 7, "7. Career Advice (Written Guidance Only - No LLM Scoring)", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(0, 5, _safe_text(advice_text))

    return bytes(pdf.output()), chart_engine


# ---------------------------------------------------------------------------
# 3. Generated Resume PDF (For Manual-Entry Users)
# ---------------------------------------------------------------------------
def generate_resume_pdf(profile: Dict[str, Any]) -> bytes:
    """Create a clean, ATS-friendly single-page Resume PDF from the common profile."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(30, 58, 138)
    pdf.cell(0, 10, _safe_text(profile.get("name") or "Candidate Name"), new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

    contact_parts = [p for p in [profile.get("email"), profile.get("phone"), profile.get("preferred_location")] if p]
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 6, _safe_text("  |  ".join(contact_parts) or "Location / Contact"), new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.ln(3)

    def section_header(title: str):
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(30, 58, 138)
        pdf.cell(0, 6.5, title.upper(), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_draw_color(37, 99, 235)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(2)
        pdf.set_text_color(15, 23, 42)

    # Objective / Target Role
    if profile.get("preferred_role") or profile.get("preferred_industry"):
        section_header("Career Objective")
        pdf.set_font("Helvetica", "", 10)
        obj = (
            f"Aspiring {_safe_text(profile.get('preferred_role') or 'Professional')} "
            f"in {_safe_text(profile.get('preferred_industry') or 'the industry')}, "
            f"bringing strong skills in {_safe_text(', '.join((profile.get('skills') or [])[:6]))}."
        )
        pdf.multi_cell(0, 5, obj)
        pdf.ln(3)

    # Education
    section_header("Education")
    pdf.set_font("Helvetica", "B", 10)
    edu_line = f"{_safe_text(profile.get('education') or 'Degree')} in {_safe_text(profile.get('branch') or 'Major')}"
    if profile.get("graduation_year"):
        edu_line += f"  ({profile['graduation_year']})"
    pdf.cell(0, 6, edu_line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)

    # Skills
    if profile.get("skills"):
        section_header("Technical & Core Skills")
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(0, 5.5, _safe_text(", ".join(profile["skills"])))
        pdf.ln(3)

    # Experience
    if profile.get("experience"):
        section_header("Experience")
        for exp in profile["experience"]:
            pdf.set_font("Helvetica", "B", 10)
            hdr = f"{_safe_text(exp.get('role', ''))} - {_safe_text(exp.get('company', ''))}"
            dates = f"{_safe_text(exp.get('start', ''))} to {_safe_text(exp.get('end', ''))}".strip()
            pdf.cell(140, 5.5, hdr)
            pdf.set_font("Helvetica", "I", 9)
            pdf.cell(0, 5.5, dates if dates != "to" else "", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="R")
            if exp.get("details"):
                pdf.set_font("Helvetica", "", 9.5)
                pdf.multi_cell(0, 5, _safe_text(f"- {exp['details']}"))
            pdf.ln(1.5)
        pdf.ln(1.5)

    # Projects
    if profile.get("projects"):
        section_header("Projects")
        for proj in profile["projects"]:
            pdf.set_font("Helvetica", "B", 10)
            title_line = _safe_text(proj.get("title", "Project"))
            if proj.get("tech"):
                title_line += f"  |  {_safe_text(proj['tech'])}"
            pdf.cell(0, 5.5, title_line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            if proj.get("description"):
                pdf.set_font("Helvetica", "", 9.5)
                pdf.multi_cell(0, 5, _safe_text(f"- {proj['description']}"))
            pdf.ln(1.5)
        pdf.ln(1.5)

    # Certifications
    if profile.get("certifications"):
        section_header("Certifications")
        pdf.set_font("Helvetica", "", 9.5)
        for cert in profile["certifications"]:
            pdf.cell(0, 5, _safe_text(f"- {cert}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    return bytes(pdf.output())
