"""
Tests for Phase 7.4 Resume Improvement Suggestions Engine.
"""

from pathlib import Path

from analytics.job_matcher import analyze_job_match
from analytics.resume_suggestions import (
    ResumeSuggestionError,
    generate_resume_suggestions,
)
from modules.resume_parser import parse_resume


REQUIRED_KEYS = {
    "suggestion_id",
    "category",
    "priority",
    "title",
    "issue",
    "recommendation",
    "rationale",
    "evidence",
    "related_section",
}


def test_sample_resume_with_jd_suggestions():
    text = Path("test_data/sample_resume.txt").read_text(encoding="utf-8")
    parsed = parse_resume(text)
    jd = "Requires Python, Docker, and Kubernetes."
    job_match = analyze_job_match(parsed, jd)

    res = generate_resume_suggestions(parsed, job_match=job_match)

    assert res["total_suggestions"] == len(res["suggestions"])
    assert sum(res["priority_distribution"].values()) == res["total_suggestions"]
    assert sum(res["category_distribution"].values()) == res["total_suggestions"]
    assert "JD-Specific Improvements" in res["category_distribution"]
    assert "Skill Evidence" in res["category_distribution"]

    for item in res["suggestions"]:
        assert REQUIRED_KEYS.issubset(item.keys())
        assert item["priority"] in {"high", "medium", "low"}
        assert item["evidence"] is not None

    # Priorities must be ordered high -> medium -> low.
    order = {"high": 0, "medium": 1, "low": 2}
    ranks = [order[s["priority"]] for s in res["suggestions"]]
    assert ranks == sorted(ranks)
    print("Sample resume + JD suggestions: PASSED")


def test_missing_incomplete_and_validation_issues():
    synthetic = {
        "personal_information": {"name": None, "email": None, "phone": None, "location": "Cybersecurity"},
        "technical_skills": {},
        "education": {"entries": [], "degrees": []},
        "experience": [],
        "internships": [],
        "projects": {"entries": [], "project_names": []},
        "sections": [
            {"category": "education", "content": "Unparsed edu"},
        ],
    }

    res = generate_resume_suggestions(synthetic)
    categories = set(res["category_distribution"].keys())
    assert "Extraction / Data Quality" in categories
    assert "Resume Completeness" in categories
    assert res["priority_distribution"]["high"] >= 3
    print("Missing/incomplete & validation issues: PASSED")


def test_weak_projects_and_experience_entries():
    synthetic = {
        "personal_information": {"name": "Alex Doe", "email": "alex@example.com"},
        "technical_skills": {"Programming Languages": ["Python"]},
        "education": {"entries": [{"degree": "B.Tech", "institution": "State Univ"}], "degrees": ["B.Tech"]},
        "experience": [
            {
                "job_title": "Software Engineer",
                "organization": None,
                "start_date": "2023",
                "end_date": "2024",
                "responsibilities": ["Worked on backend APIs."],
                "achievements": [],
            },
            {
                "job_title": "Developer",
                "organization": "Acme",
                "start_date": "2021",
                "end_date": "2022",
                "responsibilities": [],
                "achievements": [],
            },
        ],
        "internships": [],
        "projects": {
            "entries": [
                {"title": "Empty Project", "description": "", "technologies": []},
                {"title": "Brief Project", "description": "Built app.", "technologies": []},
            ],
        },
    }

    res = generate_resume_suggestions(synthetic)
    cats = res["category_distribution"]
    assert cats.get("Project Improvements", 0) >= 3
    assert cats.get("Experience Improvements", 0) >= 3

    # Ensure no duplicate titles exist.
    titles = [s["title"] for s in res["suggestions"]]
    assert len(titles) == len(set(titles))
    print("Weak projects & experience entries: PASSED")


def test_malformed_optional_and_invalid_inputs():
    minimal = {
        "personal_information": {"name": "Sam", "email": "sam@example.com"},
        "technical_skills": {"Programming Languages": ["Python"]},
    }
    res = generate_resume_suggestions(minimal, job_match="not_a_dict")
    assert res["total_suggestions"] >= 1
    assert any("job_match" in w for w in res["warnings"])

    for bad in ({}, None, "invalid", [], 42):
        try:
            generate_resume_suggestions(bad)
            raise AssertionError(f"Expected ResumeSuggestionError for {bad!r}")
        except ResumeSuggestionError:
            pass

    print("Malformed optional & invalid input handling: PASSED")


if __name__ == "__main__":
    print("\n========== RESUME SUGGESTIONS TESTS ==========\n")
    test_sample_resume_with_jd_suggestions()
    test_missing_incomplete_and_validation_issues()
    test_weak_projects_and_experience_entries()
    test_malformed_optional_and_invalid_inputs()
    print("\n========== ALL SUGGESTIONS TESTS PASSED ==========")
