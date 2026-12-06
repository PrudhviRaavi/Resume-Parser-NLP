"""
Professional Report Exporter (Phase 10.6).

Exports Resume Intelligence Reports (and optional comparison results) to:
- JSON
- Markdown
- PDF (via ReportLab)

By default, personal contact information is redacted from shareable reports
unless include_personal_info=True is explicitly requested.
"""

import copy
import json
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from analytics.resume_intelligence_report import (
    IntelligenceReportError,
    render_intelligence_markdown,
)


class ReportExportError(Exception):
    """Raised when report export fails or input is invalid."""


def _sanitize_report_privacy(
    report: Dict[str, Any],
    include_personal_info: bool = False,
) -> Dict[str, Any]:
    if not isinstance(report, dict) or "candidate_profile_summary" not in report:
        raise ReportExportError("Invalid intelligence report dictionary.")

    cleaned = copy.deepcopy(report)
    if not include_personal_info:
        prof = cleaned.get("candidate_profile_summary")
        if isinstance(prof, dict):
            for field in ("name", "email", "phone", "location"):
                if prof.get(field):
                    prof[field] = "[Redacted]"
            if prof.get("links"):
                prof["links"] = ["[Redacted]"]
    return cleaned


def export_report_json(
    report: Dict[str, Any],
    comparison: Optional[Dict[str, Any]] = None,
    include_personal_info: bool = False,
) -> str:
    """Export intelligence report (and optional comparison) as formatted JSON."""
    payload = _sanitize_report_privacy(report, include_personal_info=include_personal_info)
    if comparison is not None:
        payload["resume_comparison"] = comparison
    return json.dumps(payload, indent=2, default=str, ensure_ascii=False)


def export_report_markdown(
    report: Dict[str, Any],
    comparison: Optional[Dict[str, Any]] = None,
    include_personal_info: bool = False,
) -> str:
    """Export intelligence report (and optional comparison) as Markdown."""
    cleaned = _sanitize_report_privacy(report, include_personal_info=include_personal_info)
    try:
        md = render_intelligence_markdown(cleaned)
    except IntelligenceReportError as exc:
        raise ReportExportError(str(exc)) from exc

    if comparison and isinstance(comparison, dict):
        lines = ["", "## 11. Resume Comparison Summary", ""]
        for cand in comparison.get("candidates", []):
            lines.append(
                f"- **{cand.get('label')}** — Weighted Score: {cand.get('weighted_criteria_score')}/100 | "
                f"Skills: {len(cand.get('skills_all', []))} | "
                f"Demonstrated: {len(cand.get('demonstrated_skills', []))}"
            )
        if comparison.get("fairness_notice"):
            lines.append(f"\n> {comparison['fairness_notice']}\n")
        md += "\n".join(lines)

    return md


def _resolve_pdf_fonts() -> Tuple[str, str]:
    """Register an available system Unicode TTF font pair, or fall back to Helvetica."""
    candidates = [
        ("UnicodeSans", r"C:\Windows\Fonts\arial.ttf", "UnicodeSansBold", r"C:\Windows\Fonts\arialbd.ttf"),
        ("UnicodeSans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "UnicodeSansBold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for reg_name, reg_path, bold_name, bold_path in candidates:
        if Path(reg_path).exists():
            try:
                if reg_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(reg_name, reg_path))
                if Path(bold_path).exists() and bold_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(bold_name, bold_path))
                return reg_name, (bold_name if Path(bold_path).exists() else reg_name)
            except Exception:
                continue
    return "Helvetica", "Helvetica-Bold"


class _NumberedCanvas(canvas.Canvas):
    """Canvas that adds 'Page X of Y' footer numbering."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: List[dict] = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_page_number(num_pages)
            super().showPage()
        super().save()

    def _draw_page_number(self, page_count: int):
        self.saveState()
        font_name = "UnicodeSans" if "UnicodeSans" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
        self.setFont(font_name, 8)
        self.setFillColor(colors.grey)
        self.drawRightString(
            LETTER[0] - 0.75 * inch,
            0.45 * inch,
            f"Page {self._pageNumber} of {page_count} | Offline Resume Intelligence Report",
        )
        self.restoreState()


def _safe_p(text: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text if text is not None else "")), style)


def _styled_table(
    rows: List[List[Any]],
    col_widths: List[float],
    style_body: ParagraphStyle,
    bold_font: str = "Helvetica-Bold",
) -> Table:
    formatted = [[_safe_p(cell, style_body) for cell in row] for row in rows]
    tbl = Table(formatted, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), bold_font),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])
    )
    return tbl


def export_report_pdf(
    report: Dict[str, Any],
    comparison: Optional[Dict[str, Any]] = None,
    include_personal_info: bool = False,
) -> bytes:
    """
    Generate a formatted PDF intelligence report using ReportLab.
    """
    cleaned = _sanitize_report_privacy(report, include_personal_info=include_personal_info)

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title="Resume Intelligence Report",
    )

    regular_font, bold_font = _resolve_pdf_fonts()
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontName=bold_font,
        fontSize=16,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        fontName=bold_font,
        fontSize=12,
        textColor=colors.HexColor("#1F3A5F"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextClean",
        parent=styles["BodyText"],
        fontName=regular_font,
        fontSize=9,
        leading=12,
    )

    story: List[Any] = []
    story.append(_safe_p("Resume Intelligence Report", title_style))
    story.append(
        _safe_p(
            "Generated locally using deterministic NLP analysis. "
            + (
                "Personal contact fields included by user choice."
                if include_personal_info
                else "Personal contact fields redacted for privacy."
            ),
            body_style,
        )
    )
    story.append(Spacer(1, 10))

    # 1. Profile Summary
    prof = cleaned["candidate_profile_summary"]
    story.append(_safe_p("1. Resume Analysis Summary", h2_style))
    prof_rows = [
        ["Field", "Value"],
        ["Name", prof.get("name") or "Not extracted"],
        ["Email", prof.get("email") or "Not extracted"],
        ["Phone", prof.get("phone") or "Not extracted"],
        ["Location", prof.get("location") or "Not extracted"],
        ["Sections Detected", ", ".join(prof.get("sections_detected") or []) or "None"],
    ]
    story.append(_styled_table(prof_rows, [1.8 * inch, 5.2 * inch], body_style))
    story.append(Spacer(1, 8))

    # 2. Skill Categories
    sem = cleaned.get("technical_skills_and_evidence_map") or {}
    domain_dist = sem.get("semantic_domain_distribution") or {}
    story.append(_safe_p("2. Skill Categories & Evidence", h2_style))
    story.append(_safe_p(f"Total unique skills extracted: {sem.get('total_unique_skills', 0)}", body_style))
    if domain_dist:
        sk_rows = [["Semantic Domain", "Skill Count"]]
        for dom, cnt in sorted(domain_dist.items(), key=lambda x: x[1], reverse=True):
            sk_rows.append([dom, str(cnt)])
        story.append(_styled_table(sk_rows, [4.5 * inch, 2.5 * inch], body_style))
    story.append(Spacer(1, 8))

    # 3. Education & Experience Summary
    edu = cleaned.get("education_summary") or []
    exp_int = cleaned.get("experience_and_internships_summary") or {}
    exps = exp_int.get("experience") or []
    story.append(_safe_p("3. Education & Experience Summary", h2_style))
    if edu:
        for e in edu:
            deg = e.get("degree") or "Degree"
            fld = e.get("field_of_study") or e.get("field") or ""
            inst = e.get("institution") or "Institution not specified"
            story.append(_safe_p(f"- {deg}{(' in ' + fld) if fld else ''} — {inst}", body_style))
    else:
        story.append(_safe_p("- No education entries extracted.", body_style))

    if exps:
        for ex in exps:
            story.append(
                _safe_p(
                    f"- {ex.get('job_title') or 'Role'} at {ex.get('organization') or 'Organization not specified'} "
                    f"({ex.get('start_date') or '?'} - {ex.get('end_date') or '?'})",
                    body_style,
                )
            )
    else:
        story.append(_safe_p("- No work experience entries extracted.", body_style))
    story.append(Spacer(1, 8))

    # 4. Certifications & Achievements
    ca = cleaned.get("certifications_and_achievements") or {}
    certs = ca.get("certifications") or {}
    achs = ca.get("achievements") or {}
    story.append(_safe_p("4. Certifications & Achievement Evidence", h2_style))
    story.append(
        _safe_p(
            f"Certifications: {certs.get('total', 0)} | Achievements: {achs.get('total', 0)} "
            f"(Quantified: {achs.get('quantified_count', 0)})",
            body_style,
        )
    )
    for c in certs.get("entries", []):
        story.append(
            _safe_p(
                f"- {c.get('name')} (Issuer: {c.get('issuing_organization') or 'Not specified'}, Date: {c.get('issue_date') or 'Not specified'})",
                body_style,
            )
        )

    # Page break before quality & job match analysis for clean pagination
    story.append(PageBreak())

    # 5. Resume Quality Assessment
    qual = cleaned.get("resume_quality_assessment") or {}
    story.append(_safe_p("5. Resume Quality Assessment", h2_style))
    story.append(_safe_p(f"Overall Quality Score: {qual.get('overall_quality_score', 0.0)} / 100", body_style))
    q_rows = [["Quality Dimension", "Score (0-100)"]]
    for dim, val in (qual.get("dimension_scores") or {}).items():
        q_rows.append([dim, str(val)])
    if len(q_rows) > 1:
        story.append(_styled_table(q_rows, [4.8 * inch, 2.2 * inch], body_style))
    story.append(Spacer(1, 8))

    # 6. Job Match Analysis (if available)
    jm = cleaned.get("job_match_and_gap_analysis")
    if isinstance(jm, dict):
        story.append(_safe_p("6. Job Match Analysis", h2_style))
        story.append(_safe_p(f"Overall Match Score: {jm.get('overall_match_score', 0.0)} / 100", body_style))
        jm_rows = [["Match Dimension", "Score (0-100)"]]
        for dim, val in (jm.get("dimension_scores") or {}).items():
            jm_rows.append([dim, str(val)])
        if len(jm_rows) > 1:
            story.append(_styled_table(jm_rows, [4.8 * inch, 2.2 * inch], body_style))
        story.append(Spacer(1, 8))

    # 7. Comparison Summary (if available)
    if isinstance(comparison, dict) and comparison.get("candidates"):
        story.append(_safe_p("7. Resume Comparison Summary", h2_style))
        c_rows = [["Candidate", "Weighted Score", "Skills", "Demonstrated"]]
        for cand in comparison["candidates"]:
            c_rows.append([
                cand.get("label", ""),
                str(cand.get("weighted_criteria_score", 0.0)),
                str(len(cand.get("skills_all", []))),
                str(len(cand.get("demonstrated_skills", []))),
            ])
        story.append(_styled_table(c_rows, [2.6 * inch, 1.6 * inch, 1.4 * inch, 1.4 * inch], body_style))
        story.append(Spacer(1, 8))

    # 8. Recommendations
    recs = cleaned.get("improvement_recommendations") or []
    story.append(_safe_p("Recommendations", h2_style))
    if recs:
        for r in recs[:10]:
            story.append(_safe_p(f"- {r}", body_style))
    else:
        story.append(_safe_p("- No critical recommendations flagged.", body_style))

    try:
        doc.build(story, canvasmaker=_NumberedCanvas)
    except Exception as exc:
        raise ReportExportError(f"Failed to build PDF report: {exc}") from exc

    return buf.getvalue()
