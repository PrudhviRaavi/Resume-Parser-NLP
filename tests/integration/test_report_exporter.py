"""
Tests for Phase 10.6 Professional Report Export (JSON, Markdown, PDF).
"""

import json

import pymupdf

from analytics.report_exporter import (
    ReportExportError,
    export_report_json,
    export_report_markdown,
    export_report_pdf,
)
from analytics.resume_comparison import compare_resumes
from analytics.resume_intelligence_report import generate_intelligence_report
from modules.resume_parser import parse_resume


def test_exports_and_privacy_redaction():
    resume = """
    ÉLODIE LAURENT
    elodie.laurent@example.com | +41 44 555 1234

    SKILLS
    Python, FastAPI, Docker, PostgreSQL

    WORK EXPERIENCE
    Software Engineer | Alpine Systems
    2022 - Present
    - Built Python and FastAPI APIs with Docker and PostgreSQL.
    - Improved throughput by 35%.

    EDUCATION
    Master of Science in Computer Science, ETH Zürich

    CERTIFICATIONS
    AWS Certified Developer
    Issued by: Amazon Web Services
    Date: Jan 2024
    """
    jd = "Required: Python, FastAPI, Docker, 2+ years of experience."
    parsed = parse_resume(resume)
    report = generate_intelligence_report(parsed, job_description=jd)
    comp = compare_resumes([
        {"label": "Candidate A", "parsed_resume": parsed},
        {"label": "Candidate B", "parsed_resume": parse_resume("ALEX\nSKILLS\nPython")},
    ])

    # 1. JSON export (redacted by default)
    json_redacted = export_report_json(report, comparison=comp, include_personal_info=False)
    data_redacted = json.loads(json_redacted)
    assert data_redacted["candidate_profile_summary"]["email"] == "[Redacted]"
    assert data_redacted["resume_comparison"]["candidate_count"] == 2

    json_full = export_report_json(report, include_personal_info=True)
    assert "elodie.laurent@example.com" in json_full

    # 2. Markdown export
    md_redacted = export_report_markdown(report, comparison=comp, include_personal_info=False)
    assert "elodie.laurent@example.com" not in md_redacted
    assert "## 1. Candidate Profile Summary" in md_redacted
    assert "## 11. Resume Comparison Summary" in md_redacted

    # 3. PDF export & validation with PyMuPDF
    pdf_bytes = export_report_pdf(report, comparison=comp, include_personal_info=False)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000

    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as pdf:
        assert len(pdf) >= 2
        pdf_text = "\n".join(page.get_text("text") for page in pdf)
        assert "Resume Intelligence Report" in pdf_text
        assert "elodie.laurent@example.com" not in pdf_text
        assert "Resume Quality Assessment" in pdf_text
        assert "Job Match Analysis" in pdf_text
        assert "Page 1 of" in pdf_text

    # 4. Unicode TTF PDF export when include_personal_info=True
    pdf_unicode = export_report_pdf(report, include_personal_info=True)
    with pymupdf.open(stream=pdf_unicode, filetype="pdf") as pdf_u:
        u_text = "\n".join(page.get_text("text") for page in pdf_u)
        assert "ETH Zürich" in u_text or "Zürich" in u_text
        assert "elodie.laurent@example.com" in u_text

    print("JSON, Markdown, PDF export & privacy redaction: PASSED")


def test_invalid_export_inputs():
    for fn in (export_report_json, export_report_markdown, export_report_pdf):
        try:
            fn({})
            raise AssertionError("Expected ReportExportError")
        except ReportExportError:
            pass
    print("Report exporter invalid input handling: PASSED")


if __name__ == "__main__":
    print("\n========== REPORT EXPORTER TESTS ==========\n")
    test_exports_and_privacy_redaction()
    test_invalid_export_inputs()
    print("\n========== ALL REPORT EXPORTER TESTS PASSED ==========\n")
