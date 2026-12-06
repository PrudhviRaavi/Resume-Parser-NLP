"""
Tests for Phase 9.1 Semantic Skill Intelligence.
"""

from pathlib import Path

from analytics.semantic_skill_analyzer import (
    SemanticSkillError,
    analyze_semantic_skills,
)
from modules.resume_parser import parse_resume


def test_sample_resume_semantic_skills():
    text = Path("test_data/sample_resume.txt").read_text(encoding="utf-8")
    parsed = parse_resume(text)
    res = analyze_semantic_skills(parsed)

    assert res["total_unique_skills"] >= 10
    domains = res["semantic_domain_distribution"]
    assert "Frontend development" in domains
    assert "Backend development" in domains
    assert "Databases" in domains
    assert "Cloud and DevOps" in domains

    react = next(s for s in res["skills"] if s["skill"] == "React")
    assert react["semantic_category"] == "Frontend development"
    assert react["is_demonstrated"] is True
    assert any(ev["start_char"] is not None for ev in react["evidence"])

    rel_map = {r["skill"]: r for r in res["skill_relationships"]}
    assert rel_map["React"]["semantic_role"] == "Frontend UI Library"
    assert rel_map["FastAPI"]["ecosystem"] == "Backend development"
    assert "Python" in rel_map["FastAPI"]["related_skills_in_resume"]
    print("Sample resume semantic skills: PASSED")


def test_overlap_redundancy_and_distinct_technologies():
    text = """
    TECHNICAL SKILLS
    Databases: MySQL, PostgreSQL
    Frameworks: PyTorch, TensorFlow, React, react.js
    AI: sklearn, Scikit-learn

    WORK EXPERIENCE
    Backend Developer | Acme
    2023 - Present
    - Built models with sklearn and PyTorch.
    """
    parsed = parse_resume(text)
    res = analyze_semantic_skills(parsed)
    overlap = res["overlap_and_redundancy"]

    # Distinct technologies must remain separate, not merged
    names = {s["skill"] for s in res["skills"]}
    assert {"MySQL", "PostgreSQL", "PyTorch", "TensorFlow"}.issubset(names)
    assert any(g["cluster"] == "Relational Databases" for g in overlap["related_distinct_technologies"])
    assert any(v["skill"] == "Scikit-learn" for v in overlap["equivalent_naming_variations"])
    assert "MySQL" in overlap["skills_without_usage_evidence"]
    print("Overlap, redundancy & distinct technologies: PASSED")


def test_invalid_inputs():
    for bad in ({}, None, "bad", []):
        try:
            analyze_semantic_skills(bad)
            raise AssertionError("Expected SemanticSkillError")
        except SemanticSkillError:
            pass
    print("Invalid input handling: PASSED")


if __name__ == "__main__":
    print("\n========== SEMANTIC SKILL ANALYZER TESTS ==========\n")
    test_sample_resume_semantic_skills()
    test_overlap_redundancy_and_distinct_technologies()
    test_invalid_inputs()
    print("\n========== ALL SEMANTIC SKILL TESTS PASSED ==========")
