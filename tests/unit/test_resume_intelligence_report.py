"""
Tests for Phase 9.5 Resume Intelligence Report Generator.
"""

import json

from analytics.resume_intelligence_report import (
    IntelligenceReportError,
    generate_intelligence_report,
    render_intelligence_markdown,
)
from modules.resume_parser import parse_resume


def test_full_intelligence_report_with_and_without_jd():
    resume = """
    CARLOS MENDEZ
    carlos.mendez@example.com | +1 555 876 5432

    SKILLS
    Python, FastAPI, PostgreSQL, Docker

    WORK EXPERIENCE
    Software Engineer | CloudScale
    2021 - Present
    - Built Python FastAPI services backed by PostgreSQL and Docker.
    - Improved API throughput by 50%.

    EDUCATION
    Bachelor of Science in Computer Science

    CERTIFICATIONS
    Certified Kubernetes Administrator
    Issued by: CNCF
    Date: Feb 2024
    """
    jd = """
    Required:
    - 2+ years of Python experience
    - FastAPI, PostgreSQL, Docker
    """
    parsed = parse_resume(resume)

    report_no_jd = generate_intelligence_report(parsed)
    expected_keys = {
        "candidate_profile_summary",
        "education_summary",
        "experience_and_internships_summary",
        "projects_summary",
        "technical_skills_and_evidence_map",
        "certifications_and_achievements",
        "resume_quality_assessment",
        "job_match_and_gap_analysis",
        "improvement_recommendations",
        "extraction_warnings_and_limitations",
    }
    assert expected_keys.issubset(report_no_jd.keys())
    assert report_no_jd["job_match_and_gap_analysis"] is None
    assert str(report_no_jd["candidate_profile_summary"]["name"]).lower() == "carlos mendez"

    # Must be JSON serializable
    serialized = json.dumps(report_no_jd)
    assert len(serialized) > 200

    md_no_jd = render_intelligence_markdown(report_no_jd)
    assert "## 1. Candidate Profile Summary" in md_no_jd
    assert "No job description provided for matching." in md_no_jd

    report_with_jd = generate_intelligence_report(parsed, job_description=jd)
    assert report_with_jd["job_match_and_gap_analysis"] is not None
    md_with_jd = render_intelligence_markdown(report_with_jd)
    assert "Overall Match Score:" in md_with_jd
    print("Full intelligence report (with & without JD): PASSED")


def test_invalid_report_inputs():
    for bad in [None, {}, []]:
        try:
            generate_intelligence_report(bad)  # type: ignore[arg-type]
            raise AssertionError("Expected IntelligenceReportError")
        except IntelligenceReportError:
            pass
    try:
        render_intelligence_markdown({})
        raise AssertionError("Expected IntelligenceReportError")
    except IntelligenceReportError:
        pass
    print("Intelligence report invalid input handling: PASSED")


if __name__ == "__main__":
    print("\n========== RESUME INTELLIGENCE REPORT TESTS ==========\n")
    test_full_intelligence_report_with_and_without_jd()
    test_invalid_report_inputs()
    print("\n========== ALL RESUME INTELLIGENCE REPORT TESTS PASSED ==========\n")
