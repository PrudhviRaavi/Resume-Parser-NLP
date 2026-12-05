"""
Tests for Phase 9.3 Explainable Job Matching Engine.
"""

from analytics.explainable_job_matcher import (
    DIMENSION_WEIGHTS,
    ExplainableJobMatchError,
    explain_job_match,
)
from modules.resume_parser import parse_resume


def test_experienced_candidate_explainable_match():
    resume = """
    JORDAN LEE
    jordan@example.com

    SKILLS
    Python, Flask, PostgreSQL, Docker, Redis

    WORK EXPERIENCE
    Backend Engineer | DataFlow Inc
    2021 - Present
    - Built REST APIs using Python and Flask backed by PostgreSQL.
    - Containerized services with Docker for CI/CD deployments.

    EDUCATION
    Bachelor of Technology in Computer Science
    """
    jd = """
    Senior Backend Engineer
    Required:
    - 3+ years of experience in backend development
    - Python, Django, PostgreSQL, Docker
    - Bachelor's degree in Computer Science
    Preferred:
    - Kubernetes
    - AWS Certified Developer
    """
    parsed = parse_resume(resume)
    res = explain_job_match(parsed, jd)

    assert abs(sum(DIMENSION_WEIGHTS.values()) - 1.0) < 1e-9
    assert 0.0 <= res["overall_match_score"] <= 100.0
    assert set(res["dimension_scores"].keys()) == set(DIMENSION_WEIGHTS.keys())

    skill_statuses = {item["requirement"]: item["status"] for item in res["requirement_evidence"]["skills"]}
    assert skill_statuses["Python"] == "Strong evidence"
    assert skill_statuses["PostgreSQL"] == "Strong evidence"
    assert skill_statuses["Docker"] == "Strong evidence"
    # Django is related to Flask (found in resume) -> Partial evidence
    assert skill_statuses["Django"] == "Partial evidence"
    # Kubernetes is related to Docker (found in resume) -> Partial evidence
    assert skill_statuses["Kubernetes"] == "Partial evidence"

    assert res["requirement_evidence"]["experience"]["status"] == "Strong evidence"
    assert res["requirement_evidence"]["education"]["status"] == "Strong evidence"
    assert "do not predict hiring outcomes" in res["disclaimer"]
    print("Experienced candidate explainable match: PASSED")


def test_fresher_candidate_and_gaps():
    resume = """
    PRIYA NAIR
    priya@example.com

    SKILLS
    Python, SQL, Git

    INTERNSHIPS
    Software Engineering Intern | WebStart
    May 2024 - Aug 2024
    - Developed Python scripts for data cleaning.

    EDUCATION
    Bachelor of Science in Information Technology
    """
    jd = """
    Required:
    - 5+ years of experience
    - Python, Java, Kubernetes
    - AWS Certified Solutions Architect
    """
    parsed = parse_resume(resume)
    res = explain_job_match(parsed, jd)

    gaps = res["gap_analysis"]
    assert "Java" in gaps["missing_mandatory_skills"]
    assert len(gaps["missing_certifications"]) >= 1
    assert len(gaps["actionable_gaps"]) >= 2
    assert res["requirement_evidence"]["experience"]["status"] in {"Missing evidence", "Partial evidence"}
    assert res["dimension_scores"]["experience_relevance"] < 60.0
    print("Fresher candidate & gaps: PASSED")


def test_invalid_inputs():
    for bad_resume, bad_jd in [({}, "Python developer"), ({"skills": {}}, "   "), (None, "Python")]:
        try:
            explain_job_match(bad_resume, bad_jd)  # type: ignore[arg-type]
            raise AssertionError("Expected ExplainableJobMatchError")
        except ExplainableJobMatchError:
            pass
    print("Explainable job matcher invalid input handling: PASSED")


if __name__ == "__main__":
    print("\n========== EXPLAINABLE JOB MATCHER TESTS ==========\n")
    test_experienced_candidate_explainable_match()
    test_fresher_candidate_and_gaps()
    test_invalid_inputs()
    print("\n========== ALL EXPLAINABLE JOB MATCHER TESTS PASSED ==========\n")
