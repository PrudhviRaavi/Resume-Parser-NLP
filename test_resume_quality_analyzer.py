"""
Tests for Phase 9.4 Resume Quality & Evidence Intelligence.
"""

from analytics.resume_quality_analyzer import (
    QUALITY_DIMENSION_WEIGHTS,
    ResumeQualityError,
    analyze_resume_quality,
)
from modules.resume_parser import parse_resume


def test_strong_evidence_resume_quality():
    resume = """
    MAYA PATEL
    maya.patel@example.com | +1 555 234 5678

    SKILLS
    Python, FastAPI, PostgreSQL, Docker

    WORK EXPERIENCE
    Backend Engineer | FinScale
    2022 - Present
    - Built FastAPI microservices in Python backed by PostgreSQL and Docker.
    - Reduced API latency by 40% across 100,000+ daily requests.

    PROJECTS
    Cloud Metrics Collector
    - Built a distributed telemetry collector using Python, FastAPI, and Docker.

    EDUCATION
    Bachelor of Technology in Computer Science

    CERTIFICATIONS
    AWS Certified Developer
    Issued by: Amazon Web Services
    Date: Jan 2024
    """
    parsed = parse_resume(resume)
    res = analyze_resume_quality(parsed)

    assert abs(sum(QUALITY_DIMENSION_WEIGHTS.values()) - 1.0) < 1e-9
    assert set(res["dimension_scores"].keys()) == set(QUALITY_DIMENSION_WEIGHTS.keys())
    assert len(res["dimension_scores"]) == 10
    assert res["overall_quality_score"] >= 75.0
    assert res["dimension_scores"]["completeness"] == 100.0
    assert res["dimension_scores"]["certification_completeness"] == 100.0
    assert "do not reward length over substance" in res["disclaimer"]
    print("Strong evidence resume quality: PASSED")


def test_weak_resume_with_listed_only_and_incomplete_cert():
    resume = """
    SAMUEL BROOKS
    sam@example.com

    SKILLS
    Python, Rust, Kubernetes, Terraform, GraphQL, Kafka

    CERTIFICATIONS
    Kubernetes Certificate

    ACHIEVEMENTS
    - Best performer.
    - Best performer.
    """
    parsed = parse_resume(resume)
    res = analyze_resume_quality(parsed)

    assert res["dimension_scores"]["skill_evidence_quality"] < 40.0
    assert res["dimension_scores"]["certification_completeness"] == 0.0
    assert res["dimension_scores"]["duplicate_content"] < 100.0
    assert len(res["evidence_based_recommendations"]) >= 3
    print("Weak resume quality & evidence gaps: PASSED")


def test_invalid_quality_inputs():
    for bad in [None, {}, "text"]:
        try:
            analyze_resume_quality(bad)  # type: ignore[arg-type]
            raise AssertionError("Expected ResumeQualityError")
        except ResumeQualityError:
            pass
    print("Resume quality invalid input handling: PASSED")


if __name__ == "__main__":
    print("\n========== RESUME QUALITY ANALYZER TESTS ==========\n")
    test_strong_evidence_resume_quality()
    test_weak_resume_with_listed_only_and_incomplete_cert()
    test_invalid_quality_inputs()
    print("\n========== ALL RESUME QUALITY ANALYZER TESTS PASSED ==========\n")
