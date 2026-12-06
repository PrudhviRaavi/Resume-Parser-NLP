"""
Tests for Phase 9.2 Certification & Achievement Intelligence.
"""

from analytics.achievement_analyzer import (
    AchievementAnalysisError,
    analyze_certifications_and_achievements,
)
from modules.resume_parser import parse_resume


def test_certifications_and_measurable_achievements():
    resume = """
    ALEX MORGAN
    alex@example.com

    WORK EXPERIENCE
    Backend Engineer | CloudTech
    2022 - Present
    - Improved application performance by 35%.
    - Reduced processing time from 10 seconds to 6 seconds.
    - Led a team of 5 developers to deliver microservices.

    CERTIFICATIONS
    Certified Kubernetes Administrator
    Issued by: CNCF
    Date: March 2024
    Expires: March 2027
    Credential ID: CNCF-99881
    URL: https://training.linuxfoundation.org/cert/cka-1

    Python Foundations Certificate

    ACHIEVEMENTS
    - Winner of National Hackathon 2024 among 150 teams.

    PUBLICATIONS
    Published IEEE paper on neural document parsing.
    """
    parsed = parse_resume(resume)
    res = analyze_certifications_and_achievements(parsed)

    certs = res["certifications"]
    assert certs["total"] == 2
    cka = certs["entries"][0]
    assert cka["issuing_organization"] == "CNCF"
    assert cka["credential_id"] == "CNCF-99881"
    assert cka["expiration_date"] == "March 2027"
    assert cka["is_complete"] is True
    assert len(certs["incomplete_certifications"]) == 1

    achs = res["achievements"]
    assert achs["total"] >= 5
    assert achs["quantified_count"] >= 3
    cats = set(achs["category_distribution"].keys())
    assert "Quantified result" in cats
    assert "Competition or hackathon" in cats
    assert "Research or publication" in cats
    assert "Leadership" in cats
    print("Certifications & measurable achievements: PASSED")


def test_duplicates_unclear_and_invalid_inputs():
    synthetic = {
        "certifications": {"entries": [{"name": "Cert A", "issuer": None, "issue_date": None}]},
        "achievements": {"achievement_titles": ["Won award.", "Won award.", "Improved system speed."]},
        "contextual_analysis": {"sentences": []},
        "publications": [],
    }
    res = analyze_certifications_and_achievements(synthetic)
    qc = res["quality_checks"]
    assert len(qc["duplicate_achievements"]) == 1
    assert "Won award." in qc["unclear_statements"]
    assert len(qc["incomplete_certifications"]) == 1

    for bad in ({}, None, "bad", []):
        try:
            analyze_certifications_and_achievements(bad)
            raise AssertionError("Expected AchievementAnalysisError")
        except AchievementAnalysisError:
            pass
    print("Duplicates, unclear checks & invalid inputs: PASSED")


if __name__ == "__main__":
    print("\n========== ACHIEVEMENT ANALYZER TESTS ==========\n")
    test_certifications_and_measurable_achievements()
    test_duplicates_unclear_and_invalid_inputs()
    print("\n========== ALL ACHIEVEMENT ANALYZER TESTS PASSED ==========")
