
from modules.certification_extractor import (
    CertificationExtractionError,
    extract_certification_sections,
    extract_achievement_sections,
    extract_certification_names,
    extract_issuing_organizations,
    extract_certification_dates,
    extract_certification_links,
    extract_achievement_titles,
    extract_achievement_descriptions,
    extract_certification_information,
)


SAMPLE_RESUME = """
JOHN SMITH

CERTIFICATIONS

AWS Certified Cloud Practitioner
Issued by: Amazon Web Services
March 2025
Certificate: https://example.com/aws-certificate

Google Data Analytics Professional Certificate
Issued by: Google
June 2024
Certificate: https://example.com/google-certificate

EDUCATION

Bachelor of Technology
ABC University

ACHIEVEMENTS

First Place - College Hackathon
Won first place among 50 participating teams.
Developed an innovative AI-based solution.

Dean's List Award
Recognized for academic excellence during the semester.

SKILLS

Python, Java, React
"""


def test_certification_section_extraction():
    sections = extract_certification_sections(SAMPLE_RESUME)

    assert len(sections) == 1
    assert "AWS Certified Cloud Practitioner" in sections[0]
    assert "Google Data Analytics Professional Certificate" in sections[0]
    assert "ABC University" not in sections[0]

    print("Certification section extraction: PASSED")


def test_achievement_section_extraction():
    sections = extract_achievement_sections(SAMPLE_RESUME)

    assert len(sections) == 1
    assert "First Place - College Hackathon" in sections[0]
    assert "Dean's List Award" in sections[0]
    assert "Python, Java, React" not in sections[0]

    print("Achievement section extraction: PASSED")


def test_certification_name_extraction():
    names = extract_certification_names(SAMPLE_RESUME)

    assert "AWS Certified Cloud Practitioner" in names
    assert "Google Data Analytics Professional Certificate" in names
    assert len(names) == 2

    print("Certification name extraction: PASSED")


def test_issuing_organization_extraction():
    organizations = extract_issuing_organizations(SAMPLE_RESUME)

    assert "Amazon Web Services" in organizations
    assert "Google" in organizations
    assert len(organizations) == 2

    print("Issuing organization extraction: PASSED")


def test_certification_date_extraction():
    dates = extract_certification_dates(SAMPLE_RESUME)

    assert "March 2025" in dates
    assert "June 2024" in dates
    assert len(dates) == 2

    print("Certification date extraction: PASSED")


def test_certification_link_extraction():
    links = extract_certification_links(SAMPLE_RESUME)

    urls = [link["url"] for link in links]

    assert "https://example.com/aws-certificate" in urls
    assert "https://example.com/google-certificate" in urls
    assert len(links) == 2

    print("Certification link extraction: PASSED")


def test_achievement_title_extraction():
    titles = extract_achievement_titles(SAMPLE_RESUME)

    assert "First Place - College Hackathon" in titles
    assert "Dean's List Award" in titles
    assert len(titles) == 2

    print("Achievement title extraction: PASSED")


def test_achievement_description_extraction():
    descriptions = extract_achievement_descriptions(SAMPLE_RESUME)

    assert len(descriptions) == 2

    assert any(
        "50 participating teams" in description
        for description in descriptions
    )

    assert any(
        "academic excellence" in description
        for description in descriptions
    )

    print("Achievement description extraction: PASSED")


def test_duplicate_certification_handling():
    text = """
    CERTIFICATIONS

    AWS Certified Cloud Practitioner
    Issued by: Amazon Web Services

    AWS Certified Cloud Practitioner
    Issued by: Amazon Web Services
    """

    names = extract_certification_names(text)

    assert names.count("AWS Certified Cloud Practitioner") == 1

    print("Duplicate certification handling: PASSED")


def test_missing_sections():
    text = """
    JOHN SMITH

    EDUCATION

    Bachelor of Technology
    ABC University
    """

    assert extract_certification_sections(text) == []
    assert extract_achievement_sections(text) == []

    print("Missing section handling: PASSED")


def test_combined_certification_extraction():
    result = extract_certification_information(SAMPLE_RESUME)

    expected_keys = [
        "certification_names",
        "issuing_organizations",
        "certification_dates",
        "certification_links",
        "achievement_titles",
        "achievement_descriptions",
        "certification_sections",
        "achievement_sections",
    ]

    for key in expected_keys:
        assert key in result

    assert len(result["certification_names"]) == 2
    assert len(result["achievement_titles"]) == 2
    assert len(result["certification_links"]) == 2

    print("Combined certification extraction: PASSED")


def test_empty_input():
    functions = [
        extract_certification_sections,
        extract_achievement_sections,
        extract_certification_names,
        extract_issuing_organizations,
        extract_certification_dates,
        extract_certification_links,
        extract_achievement_titles,
        extract_achievement_descriptions,
        extract_certification_information,
    ]

    for function in functions:
        try:
            function("")
            assert False, f"{function.__name__} should reject empty input"
        except CertificationExtractionError:
            pass

    print("Empty input validation: PASSED")


def test_invalid_input():
    functions = [
        extract_certification_sections,
        extract_achievement_sections,
        extract_certification_names,
        extract_issuing_organizations,
        extract_certification_dates,
        extract_certification_links,
        extract_achievement_titles,
        extract_achievement_descriptions,
        extract_certification_information,
    ]

    for function in functions:
        try:
            function(None)
            assert False, f"{function.__name__} should reject invalid input"
        except CertificationExtractionError:
            pass

    print("Invalid input validation: PASSED")


def test_bulleted_and_wrapped_achievements_no_duplication():
    text = """
    ACHIEVEMENTS
    - Winner of National Hackathon 2024 among 150 participating teams.
    - Published an IEEE conference paper on neural document parsing and
      achieved 95% F1 accuracy across multi-format documents.
    - Winner of National Hackathon 2024 among 150 participating teams.
    """
    info = extract_certification_information(text)
    titles = info["achievement_titles"]
    descs = info["achievement_descriptions"]

    assert len(titles) == 2
    assert any("150 participating teams" in t for t in titles)
    assert any("95% F1 accuracy across multi-format documents" in t for t in titles)
    assert descs == []
    print("Bulleted & wrapped achievements deduplication: PASSED")


def test_dense_bulleted_certs_after_metadata():
    text = """
    CERTIFICATIONS
    Certified Kubernetes Administrator
    Issued by: CNCF
    Date: March 2024
    URL: https://training.linuxfoundation.org/cert/cka-123
    - Google Data Analytics Professional Certificate | Coursera | 2023
    - AWS Cloud Practitioner | Amazon Web Services | 2022
    """
    info = extract_certification_information(text)
    names = [e["name"] for e in info["entries"]]
    assert "Certified Kubernetes Administrator" in names
    assert "Google Data Analytics Professional Certificate" in names
    assert "AWS Cloud Practitioner" in names
    print("Dense bulleted certifications after metadata: PASSED")


if __name__ == "__main__":
    test_certification_section_extraction()
    test_achievement_section_extraction()
    test_certification_name_extraction()
    test_issuing_organization_extraction()
    test_certification_date_extraction()
    test_certification_link_extraction()
    test_achievement_title_extraction()
    test_achievement_description_extraction()
    test_duplicate_certification_handling()
    test_missing_sections()
    test_combined_certification_extraction()
    test_empty_input()
    test_invalid_input()
    test_bulleted_and_wrapped_achievements_no_duplication()
    test_dense_bulleted_certs_after_metadata()

    print("\nAll certification extractor tests completed!")
