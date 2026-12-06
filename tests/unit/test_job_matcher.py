"""
Tests for Phase 7.3 Upgraded Job Description Matching.
"""

from pathlib import Path

from analytics.job_matcher import JobMatchError, analyze_job_match
from modules.resume_parser import parse_resume


def test_demonstrated_listed_and_missing_matches():
    text = Path("test_data/sample_resume.txt").read_text(encoding="utf-8")
    parsed = parse_resume(text)

    jd = """
    Requirements:
    - Strong experience with Python and React.
    - Familiarity with Docker.
    - Experience with Kubernetes is required.
    """
    result = analyze_job_match(parsed, jd)

    assert "Python" in result["matched_demonstrated"]
    assert "React" in result["matched_demonstrated"]
    assert "Docker" in result["matched_listed_only"]
    assert "Kubernetes" in result["missing_requirements"]

    # Evidence accuracy: Python should cite actual resume sentence(s)
    py_ev = next(e for e in result["requirement_evidence"] if e["requirement"] == "Python")
    assert py_ev["match_type"] == "matched_demonstrated"
    assert any("Python" in txt for txt in py_ev["resume_evidence"])

    k8s_ev = next(e for e in result["requirement_evidence"] if e["requirement"] == "Kubernetes")
    assert k8s_ev["match_type"] == "missing"
    assert k8s_ev["resume_evidence"] == []
    print("Demonstrated, listed-only, and missing matches: PASSED")


def test_supported_partial_and_unsupported_synonyms():
    synthetic = {
        "technical_skills": {
            "Programming Languages": ["Python"],
            "Frameworks & Libraries": ["React"],
            "Databases": ["PostgreSQL"],
        },
        "contextual_analysis": {
            "sentences": [
                {
                    "sentence_index": 0,
                    "section": "skills",
                    "text": "Python, React, PostgreSQL",
                    "skills": ["Python", "React", "PostgreSQL"],
                    "actions": [],
                    "organizations": [],
                },
                {
                    "sentence_index": 1,
                    "section": "summary",
                    "text": "Familiar with AWS cloud.",
                    "skills": ["AWS"],
                    "actions": [],
                    "organizations": [],
                },
            ],
        },
        "relationships": [],
    }

    jd = "Looking for SQL, AWS, Ruby, and Angular."
    res = analyze_job_match(synthetic, jd)

    assert "SQL" in res["partial_matches"]
    assert "AWS" in res["partial_matches"]
    # Unsupported cross-framework/language synonyms must NOT match.
    assert "Ruby" in res["missing_requirements"]
    assert "Angular" in res["missing_requirements"]
    print("Supported partial vs unsupported synonyms: PASSED")


def test_duplicate_requirements_and_scoring_formula():
    synthetic = {
        "technical_skills": {"Programming Languages": ["Python", "Java"]},
        "contextual_analysis": {
            "sentences": [
                {
                    "sentence_index": 0,
                    "section": "experience",
                    "text": "Developed backend with Python.",
                    "skills": ["Python"],
                    "actions": ["develop"],
                    "organizations": ["Acme"],
                },
                {
                    "sentence_index": 1,
                    "section": "skills",
                    "text": "Java",
                    "skills": ["Java"],
                    "actions": [],
                    "organizations": [],
                },
            ],
        },
        "relationships": [{"sentence_index": 0, "action": ["develop"], "skills": ["Python"], "organizations": ["Acme"]}],
    }

    jd = "Must know Python, python, Java, and Docker."
    res = analyze_job_match(synthetic, jd)

    # 3 unique skills: Python (1.0), Java (0.6), Docker (0.0) -> 1.6 / 3 = 53.33
    assert len(res["requirement_evidence"]) == 3
    assert res["match_score"] == 53.33
    assert "weight 1.0" in res["score_explanation"]
    assert "not hiring probability" in res["score_explanation"].lower()
    print("Duplicate requirements & scoring formula: PASSED")


def test_experience_and_education_comparisons():
    resume_with_details = {
        "technical_skills": {"Programming Languages": ["Python"]},
        "education": {"degrees": ["Bachelor of Technology"], "entries": [{"degree": "Bachelor of Technology"}]},
        "experience": [
            {"job_title": "Engineer", "organization": "Acme", "duration": {"total_months": 36}},
        ],
        "internships": [],
    }
    jd_meets = "Requires Bachelor of Technology and 2+ years of experience in Python."
    r1 = analyze_job_match(resume_with_details, jd_meets)
    assert r1["experience_comparison"]["status"] == "meets_requirement"
    assert r1["education_comparison"]["status"] == "meets_requirement"

    jd_high = "Requires Master of Science and 5+ years of experience in Python."
    r2 = analyze_job_match(resume_with_details, jd_high)
    assert r2["experience_comparison"]["status"] == "below_requirement"
    assert r2["education_comparison"]["status"] == "below_requirement"

    # Missing dates/education -> cannot_determine (never assume mismatch)
    sparse_resume = {"technical_skills": {"Programming Languages": ["Python"]}, "experience": [{"job_title": "Dev"}]}
    r3 = analyze_job_match(sparse_resume, jd_high)
    assert r3["experience_comparison"]["status"] == "cannot_determine"
    assert r3["education_comparison"]["status"] == "cannot_determine"
    assert len(r3["warnings"]) >= 1
    print("Experience and education comparisons: PASSED")


def test_insufficient_jd_and_invalid_inputs():
    resume = {"technical_skills": {"Programming Languages": ["Python"]}}
    no_tech_jd = "We are looking for a motivated team player with strong communication."
    res = analyze_job_match(resume, no_tech_jd)
    assert res["match_score"] is None
    assert any("No recognized technical skill" in w for w in res["warnings"])

    for bad_resume in ({}, None, "bad"):
        try:
            analyze_job_match(bad_resume, "Python developer")
            raise AssertionError("Expected JobMatchError")
        except JobMatchError:
            pass

    for bad_jd in ("", "   ", None, 123):
        try:
            analyze_job_match(resume, bad_jd)
            raise AssertionError("Expected JobMatchError")
        except JobMatchError:
            pass

    print("Insufficient JD & invalid input handling: PASSED")


if __name__ == "__main__":
    print("\n========== JOB MATCHER TESTS ==========\n")
    test_demonstrated_listed_and_missing_matches()
    test_supported_partial_and_unsupported_synonyms()
    test_duplicate_requirements_and_scoring_formula()
    test_experience_and_education_comparisons()
    test_insufficient_jd_and_invalid_inputs()
    print("\n========== ALL JOB MATCHER TESTS PASSED ==========")
