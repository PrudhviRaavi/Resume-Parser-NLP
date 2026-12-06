"""
Tests for Phase 10.4 Advanced Candidate-to-Job Matching Engine.
"""

from analytics.multi_job_matcher import (
    MultiJobMatchError,
    evaluate_candidate_against_jobs,
)
from modules.resume_parser import parse_resume


def test_multi_job_matching_and_custom_weights():
    resume = """
    ALEX RIVERA
    alex@example.com

    SKILLS
    Python, FastAPI, PostgreSQL, Docker

    WORK EXPERIENCE
    Backend Developer | DataCore
    2021 - Present
    - Built Python FastAPI services with PostgreSQL and Docker.

    EDUCATION
    Bachelor of Science in Computer Science
    """

    jobs = [
        {
            "job_id": "backend_py",
            "title": "Python Backend Engineer",
            "job_description": """
            Required:
            - 2+ years of experience
            - Python, FastAPI, PostgreSQL, Docker
            - Bachelor's degree in Computer Science
            """,
        },
        {
            "job_id": "frontend_react",
            "title": "Frontend React Engineer",
            "job_description": """
            Required:
            - 3+ years of experience
            - React, TypeScript, CSS, GraphQL
            """,
        },
    ]

    parsed = parse_resume(resume)
    res = evaluate_candidate_against_jobs(
        parsed,
        jobs,
        weights={
            "technical_skill_match": 0.60,
            "experience_relevance": 0.20,
            "education_relevance": 0.10,
            "certification_relevance": 0.05,
            "project_evidence": 0.05,
        },
    )

    assert res["job_count"] == 2
    assert abs(sum(res["weights_used"].values()) - 1.0) < 1e-3
    top_job, second_job = res["job_evaluations"]
    assert top_job["job_id"] == "backend_py"
    assert top_job["weighted_match_score"] > second_job["weighted_match_score"]
    assert "Python" in top_job["strongest_evidence"]["skills"]
    assert "React" in second_job["missing_requirements"]["mandatory_skills"]
    assert len(second_job["suggested_truthful_improvements"]) >= 1
    assert "do not predict hiring decisions" in res["disclaimer"]
    print("Multi-job matching & custom weights: PASSED")


def test_multi_job_invalid_inputs():
    parsed = parse_resume("JOHN DOE\njohn@example.com\nSKILLS\nPython")
    for bad_jobs in [[], [{"title": "Empty", "job_description": "   "}]]:
        try:
            evaluate_candidate_against_jobs(parsed, bad_jobs)
            raise AssertionError("Expected MultiJobMatchError")
        except MultiJobMatchError:
            pass
    try:
        evaluate_candidate_against_jobs(parsed, [{"job_description": "Python"}], weights={"technical_skill_match": -0.5})
        raise AssertionError("Expected MultiJobMatchError for negative weights")
    except MultiJobMatchError:
        pass
    print("Multi-job invalid input handling: PASSED")


if __name__ == "__main__":
    print("\n========== MULTI-JOB MATCHER TESTS ==========\n")
    test_multi_job_matching_and_custom_weights()
    test_multi_job_invalid_inputs()
    print("\n========== ALL MULTI-JOB MATCHER TESTS PASSED ==========\n")
