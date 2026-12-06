"""
Tests for Phase 10.3 Resume Comparison Engine.
"""

from analytics.resume_comparison import (
    DEFAULT_COMPARISON_WEIGHTS,
    ResumeComparisonError,
    compare_resumes,
)
from modules.resume_parser import parse_resume


def test_compare_two_candidates_and_fairness():
    res_a = """
    CANDIDATE ONE
    one@example.com | +1 555 111 2222

    SKILLS
    Python, FastAPI, Docker, PostgreSQL

    WORK EXPERIENCE
    Backend Engineer | AlphaCorp
    2021 - Present
    - Built Python and FastAPI services with Docker and PostgreSQL.
    - Reduced latency by 30%.

    EDUCATION
    Bachelor of Technology in Computer Science
    """

    res_b = """
    CANDIDATE TWO
    two@example.com

    SKILLS
    Python, React, TypeScript, AWS

    PROJECTS
    Cloud Dashboard
    - Built React and TypeScript dashboard deployed on AWS.

    CERTIFICATIONS
    AWS Certified Developer
    Issued by: Amazon Web Services
    Date: Mar 2024
    """

    parsed_a = parse_resume(res_a)
    parsed_b = parse_resume(res_b)

    comp = compare_resumes([
        {"label": "Candidate A", "parsed_resume": parsed_a},
        {"label": "Candidate B", "parsed_resume": parsed_b},
    ])

    assert comp["candidate_count"] == 2
    assert abs(sum(comp["weights_used"].values()) - 1.0) < 1e-3
    assert "Python" in comp["skill_overlap"]["shared_by_all"]

    cand_a, cand_b = comp["candidates"]
    assert cand_a["label"] == "Candidate A"
    assert "Docker" in cand_a["unique_skills"]
    assert "React" in cand_b["unique_skills"]
    assert len(cand_b["missing_information"]) >= 2
    assert set(cand_a["criterion_scores"].keys()) == set(DEFAULT_COMPARISON_WEIGHTS.keys())
    assert set(cand_a["score_explanations"].keys()) == set(DEFAULT_COMPARISON_WEIGHTS.keys())
    assert "Personal identifiers and sensitive attributes are excluded" in comp["fairness_notice"]
    print("Two-candidate comparison & fairness: PASSED")


def test_custom_weights_and_personal_identifier_invariance():
    base_body = """
    SKILLS
    Python, SQL
    EDUCATION
    Bachelor of Science in Computer Science
    """
    p1 = parse_resume("ALICE SMITH\nalice@test.com\n" + base_body)
    p2 = parse_resume("BOB JONES\nbob@test.com\n" + base_body)

    comp = compare_resumes(
        [
            {"label": "Resume 1", "parsed_resume": p1},
            {"label": "Resume 2", "parsed_resume": p2},
        ],
        weights={"technical_skills": 0.5, "education": 0.5},
    )
    c1, c2 = comp["candidates"]
    # Identical content with different names/emails must produce identical scores
    assert c1["criterion_scores"] == c2["criterion_scores"]
    assert c1["weighted_criteria_score"] == c2["weighted_criteria_score"]
    print("Custom weights & personal identifier invariance: PASSED")


def test_invalid_comparison_inputs():
    try:
        compare_resumes([{"label": "Only One", "parsed_resume": {"skills": {}}}])
        raise AssertionError("Expected ResumeComparisonError for < 2 candidates")
    except ResumeComparisonError:
        pass
    try:
        compare_resumes(
            [{"label": "A", "parsed_resume": {"a": 1}}, {"label": "B", "parsed_resume": {"b": 2}}],
            weights={"technical_skills": -1.0},
        )
        raise AssertionError("Expected ResumeComparisonError for negative weight")
    except ResumeComparisonError:
        pass
    print("Invalid comparison input handling: PASSED")


if __name__ == "__main__":
    print("\n========== RESUME COMPARISON TESTS ==========\n")
    test_compare_two_candidates_and_fairness()
    test_custom_weights_and_personal_identifier_invariance()
    test_invalid_comparison_inputs()
    print("\n========== ALL RESUME COMPARISON TESTS PASSED ==========\n")
