"""
End-to-End User Workflow Tests (Phase 10.11 Task 3: Workflows A-H).
"""

import json
from io import BytesIO

import pymupdf
from docx import Document

from analytics.dashboard_helpers import run_jd_analytics, run_resume_analytics
from analytics.explainable_job_matcher import (
    ExplainableJobMatchError,
    explain_job_match,
)
from analytics.multi_job_matcher import evaluate_candidate_against_jobs
from analytics.report_exporter import (
    export_report_json,
    export_report_markdown,
    export_report_pdf,
)
from analytics.resume_comparison import compare_resumes
from analytics.resume_intelligence_report import generate_intelligence_report
from modules.document_reader import DocumentReadError, extract_text
from modules.privacy_security import PrivacySecurityError, validate_upload_security
from modules.resume_parser import parse_resume

_SYNTHETIC_RESUME = """
ELENA ROSTOVA
elena.rostova@example.com | +1 555 444 3333

SKILLS
Python, FastAPI, Docker, PostgreSQL, AWS

WORK EXPERIENCE
Senior Backend Engineer | CloudScale
2021 - Present
- Designed Python and FastAPI microservices using PostgreSQL and Docker on AWS.
- Reduced API latency by 40% across 100,000+ daily requests.

PROJECTS
Telemetry Pipeline
- Built distributed metrics collector in Python and Docker.

EDUCATION
Master of Science in Computer Science, ETH Zürich

CERTIFICATIONS
AWS Certified Developer
Issued by: Amazon Web Services
Date: Feb 2024
"""


def _make_pdf(text: str) -> bytes:
    pdf = pymupdf.open()
    page = pdf.new_page()
    y = 50
    for line in text.strip().splitlines():
        page.insert_text((50, y), line.strip(), fontsize=10)
        y += 14
    out = pdf.tobytes()
    pdf.close()
    return out


def _make_docx(text: str) -> bytes:
    doc = Document()
    for line in text.strip().splitlines():
        if line.strip():
            doc.add_paragraph(line.strip())
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_workflows_a_b_c_txt_pdf_docx():
    # Workflow A (TXT)
    bundle_txt = run_resume_analytics(_SYNTHETIC_RESUME)
    parsed_txt = bundle_txt["parsed"]
    assert parsed_txt["personal_information"]["email"] == "elena.rostova@example.com"
    assert bundle_txt["skill_analysis"]["total_unique_skills"] >= 5
    assert len(parsed_txt["education"]["entries"]) >= 1
    assert len(parsed_txt["experience"]) >= 1
    assert len(parsed_txt["projects"]["entries"]) >= 1
    assert len(parsed_txt["certifications"]["entries"]) >= 1
    assert bundle_txt["intelligence_report"]["resume_quality_assessment"]["overall_quality_score"] >= 70.0

    # Workflow B (PDF)
    pdf_bytes = _make_pdf(_SYNTHETIC_RESUME)
    meta_pdf = validate_upload_security("elena_resume.pdf", pdf_bytes)
    txt_from_pdf = extract_text(meta_pdf["safe_filename"], pdf_bytes)
    bundle_pdf = run_resume_analytics(txt_from_pdf)
    assert bundle_pdf["skill_analysis"]["total_unique_skills"] >= 5

    # Workflow C (DOCX)
    docx_bytes = _make_docx(_SYNTHETIC_RESUME)
    meta_docx = validate_upload_security("elena_resume.docx", docx_bytes)
    txt_from_docx = extract_text(meta_docx["safe_filename"], docx_bytes)
    bundle_docx = run_resume_analytics(txt_from_docx)
    assert bundle_docx["skill_analysis"]["total_unique_skills"] >= 5
    print("Workflows A, B, C (TXT, PDF, DOCX): PASSED")


def test_workflows_d_e_job_and_multi_job_matching():
    parsed = parse_resume(_SYNTHETIC_RESUME)
    jd1 = "Required: 3+ years Python, FastAPI, Docker, PostgreSQL. Preferred: AWS."
    jd2 = "Required: 4+ years React, TypeScript, CSS, GraphQL."
    jd3 = "Required: 2+ years Python, AWS, Kubernetes, Terraform."

    # Workflow D
    jd_bundle = run_jd_analytics(parsed, jd1)
    ex = jd_bundle["explainable_job_match"]
    assert ex["overall_match_score"] >= 70.0
    assert len(ex["requirement_evidence"]["skills"]) >= 4

    # Workflow E (3 JDs)
    multi = evaluate_candidate_against_jobs(
        parsed,
        [
            {"job_id": "j1", "title": "Python Backend", "job_description": jd1},
            {"job_id": "j2", "title": "Frontend React", "job_description": jd2},
            {"job_id": "j3", "title": "Cloud Engineer", "job_description": jd3},
        ],
    )
    assert multi["job_count"] == 3
    scores = {ev["job_id"]: ev["weighted_match_score"] for ev in multi["job_evaluations"]}
    assert scores["j1"] > scores["j3"] > scores["j2"]
    print("Workflows D, E (Explainable & 3-Job Matching): PASSED")


def test_workflow_f_three_resume_comparison():
    p1 = parse_resume(_SYNTHETIC_RESUME)
    p2 = parse_resume("MARCUS CHEN\nmarcus@example.com\nSKILLS\nPython, React, TypeScript\nEDUCATION\nB.Tech Computer Science")
    p3 = parse_resume("SOPHIA PATEL\nsophia@example.com\nSKILLS\nPython, Java, Kubernetes\nWORK EXPERIENCE\nSRE | NetOps\n2020 - 2024\n- Managed Kubernetes clusters.")

    comp = compare_resumes([
        {"label": "Candidate 1", "parsed_resume": p1},
        {"label": "Candidate 2", "parsed_resume": p2},
        {"label": "Candidate 3", "parsed_resume": p3},
    ])
    assert comp["candidate_count"] == 3
    assert "Python" in comp["skill_overlap"]["shared_by_all"]
    assert "FastAPI" in comp["candidates"][0]["unique_skills"]
    assert "React" in comp["candidates"][1]["unique_skills"]
    assert "Java" in comp["candidates"][2]["unique_skills"]
    print("Workflow F (3-Resume Comparison): PASSED")


def test_workflows_g_h_export_and_invalid_inputs():
    parsed = parse_resume(_SYNTHETIC_RESUME)
    report = generate_intelligence_report(parsed, job_description="Required: Python, Docker")

    # Workflow G: JSON, Markdown, PDF with default PII redaction
    j_str = export_report_json(report)
    assert "elena.rostova@example.com" not in j_str
    assert json.loads(j_str)["candidate_profile_summary"]["email"] == "[Redacted]"

    md_str = export_report_markdown(report)
    assert "elena.rostova@example.com" not in md_str

    pdf_bytes = export_report_pdf(report)
    assert pdf_bytes.startswith(b"%PDF")
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as pdf:
        pdf_txt = "\n".join(p.get_text("text") for p in pdf)
        assert "elena.rostova@example.com" not in pdf_txt
        assert "Resume Quality Assessment" in pdf_txt

    # Workflow H: Invalid inputs
    for fname, data in [("empty.pdf", b""), ("bad.txt", b"hello"), ("bad.pdf", b"%PDF-bad"), ("bad.docx", b"PK\x03\x04bad")]:
        try:
            validate_upload_security(fname, data)
            extract_text(fname, data)
            raise AssertionError(f"Expected validation/read error for {fname}")
        except (PrivacySecurityError, DocumentReadError):
            pass

    try:
        explain_job_match(parsed, "")
        raise AssertionError("Expected ExplainableJobMatchError")
    except ExplainableJobMatchError:
        pass
    print("Workflows G, H (Exports & Invalid Inputs): PASSED")


if __name__ == "__main__":
    print("\n========== E2E USER WORKFLOW TESTS ==========\n")
    test_workflows_a_b_c_txt_pdf_docx()
    test_workflows_d_e_job_and_multi_job_matching()
    test_workflow_f_three_resume_comparison()
    test_workflows_g_h_export_and_invalid_inputs()
    print("\n========== ALL E2E USER WORKFLOW TESTS PASSED ==========\n")
