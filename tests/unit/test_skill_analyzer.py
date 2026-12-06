"""
Tests for Phase 7.2 Advanced Skill Analysis.
"""

from pathlib import Path

from analytics.skill_analyzer import SkillAnalysisError, analyze_skills
from modules.resume_parser import parse_resume


def test_real_sample_resume_skill_analysis():
    text = Path("test_data/sample_resume.txt").read_text(encoding="utf-8")
    parsed = parse_resume(text)
    analysis = analyze_skills(parsed)

    assert analysis["total_unique_skills"] >= 10
    assert "Python" in analysis["both_listed_and_demonstrated"]
    assert "React" in analysis["both_listed_and_demonstrated"]
    assert "FastAPI" in analysis["both_listed_and_demonstrated"]
    assert "Docker" in analysis["listed_only"]
    assert "spaCy" in analysis["demonstrated_only"]
    assert "spaCy" in analysis["demonstrated"]
    assert "Python" in analysis["multi_section_skills"]

    python_rec = next(s for s in analysis["skills"] if s["skill"] == "Python")
    assert python_rec["status"] == "both"
    assert python_rec["evidence_quality"] == "contextual_usage"
    assert "Skills" in python_rec["sections"]
    assert "Internships" in python_rec["sections"]
    assert "Projects" in python_rec["sections"]
    assert "develop" in python_rec["actions"]
    assert "BrightTech Solutions" in python_rec["organizations"]
    assert any("Developed REST APIs using Python" in ev["text"] for ev in python_rec["evidence"])

    print("Sample resume skill analysis: PASSED")


def test_listed_vs_demonstrated_and_duplicates():
    synthetic = {
        "technical_skills": {
            "Programming Languages": ["Python", "Java"],
            "Databases": ["Redis"],
        },
        "contextual_analysis": {
            "sentences": [
                {
                    "sentence_index": 0,
                    "section": "skills",
                    "text": "Python, Java, Redis",
                    "classification": "skill_statement",
                    "skills": ["Python", "Java", "Redis"],
                    "actions": [],
                    "organizations": [],
                },
                {
                    "sentence_index": 1,
                    "section": "experience",
                    "text": "Built microservices using Python and Docker.",
                    "classification": "responsibility",
                    "skills": ["Python", "Docker"],
                    "actions": ["build"],
                    "organizations": ["Acme Corp"],
                },
                {
                    "sentence_index": 2,
                    "section": "experience",
                    "text": "Built microservices using Python and Docker.",
                    "classification": "responsibility",
                    "skills": ["Python", "Docker"],
                    "actions": ["build"],
                    "organizations": ["Acme Corp"],
                },
                {
                    "sentence_index": 3,
                    "section": "projects",
                    "text": "Used Redis for caching.",
                    "classification": "project_description",
                    "skills": ["Redis"],
                    "actions": [],
                    "organizations": [],
                },
            ],
        },
        "relationships": [
            {"sentence_index": 1, "action": ["build"], "skills": ["Python", "Docker"], "organizations": ["Acme Corp"]},
        ],
    }

    analysis = analyze_skills(synthetic)
    assert analysis["total_unique_skills"] == 4
    assert analysis["listed_only"] == ["Java"]
    assert analysis["demonstrated_only"] == ["Docker"]
    assert analysis["both_listed_and_demonstrated"] == ["Python", "Redis"]

    # Duplicate identical evidence sentence should be deduplicated.
    docker_rec = next(s for s in analysis["skills"] if s["skill"] == "Docker")
    assert docker_rec["mention_count"] == 1
    assert docker_rec["evidence_quality"] == "contextual_usage"
    assert docker_rec["category"] == "Tools & Platforms"

    print("Listed vs demonstrated and duplicate removal: PASSED")


def test_unknown_skills_and_missing_context():
    synthetic = {
        "technical_skills": {
            "Programming Languages": ["Python"],
            "Custom Domain": ["ProprietaryToolX"],
        },
        "experience": [
            {"job_title": "Engineer", "organization": "Beta", "technologies": ["Python", "UnknownFramework"]},
        ],
        "projects": {
            "entries": [{"title": "App", "technologies": ["UnknownFramework"]}],
        },
    }

    analysis = analyze_skills(synthetic)
    assert analysis["total_unique_skills"] == 3
    assert "ProprietaryToolX" in analysis["listed_only"]
    assert "UnknownFramework" in analysis["demonstrated_only"]
    assert "Python" in analysis["both_listed_and_demonstrated"]

    unknown_rec = next(s for s in analysis["skills"] if s["skill"] == "UnknownFramework")
    assert unknown_rec["category"] == "Other / Uncategorized"
    assert unknown_rec["sections"] == ["Experience", "Projects"]
    print("Unknown skills and missing context: PASSED")


def test_empty_and_malformed_inputs():
    malformed = {
        "technical_skills": "not_a_dict",
        "contextual_analysis": {"sentences": "not_a_list"},
        "relationships": 123,
        "experience": "broken",
    }
    res = analyze_skills(malformed)
    assert res["total_unique_skills"] == 0
    assert res["skills"] == []

    for bad in ({}, None, "invalid", [], 99):
        try:
            analyze_skills(bad)
            raise AssertionError(f"Expected SkillAnalysisError for {bad!r}")
        except SkillAnalysisError:
            pass

    print("Empty and malformed input handling: PASSED")


if __name__ == "__main__":
    print("\n========== SKILL ANALYZER TESTS ==========\n")
    test_real_sample_resume_skill_analysis()
    test_listed_vs_demonstrated_and_duplicates()
    test_unknown_skills_and_missing_context()
    test_empty_and_malformed_inputs()
    print("\n========== ALL SKILL ANALYZER TESTS PASSED ==========")
