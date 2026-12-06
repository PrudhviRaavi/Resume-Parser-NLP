
from modules.project_extractor import (
    ProjectExtractionError,
    extract_project_sections,
    extract_project_names,
    extract_project_descriptions,
    extract_project_technologies,
    extract_project_links,
    extract_project_information,
)


SAMPLE_RESUME = """
JOHN SMITH

PROJECTS

Resume Parser NLP
Developed an NLP-based resume parser using Python and spaCy.
Extracts candidate information, skills, education and experience.

AI Career Navigator
Built an AI-powered career guidance application using Python and React.
Integrated personalized recommendations and career insights.
GitHub: https://github.com/example/ai-career-navigator
Live Demo: https://career-navigator.vercel.app

BillGuard AI
Created a bill analysis application using React, TypeScript and FastAPI.
Implemented OCR-based bill extraction and tariff anomaly detection.
Source Code: https://github.com/example/bill-guard-ai

EDUCATION

Bachelor of Technology
ABC University
"""


def test_project_section_extraction():
    sections = extract_project_sections(SAMPLE_RESUME)

    assert len(sections) == 1
    assert "Resume Parser NLP" in sections[0]
    assert "AI Career Navigator" in sections[0]
    assert "BillGuard AI" in sections[0]
    assert "ABC University" not in sections[0]

    print("Project section extraction: PASSED")


def test_project_name_extraction():
    names = extract_project_names(SAMPLE_RESUME)

    assert "Resume Parser NLP" in names
    assert "AI Career Navigator" in names
    assert "BillGuard AI" in names
    assert len(names) == 3

    print("Project name extraction: PASSED")


def test_project_description_extraction():
    descriptions = extract_project_descriptions(SAMPLE_RESUME)

    assert len(descriptions) == 3

    assert any(
        "NLP-based resume parser" in description
        for description in descriptions
    )

    assert any(
        "career guidance application" in description
        for description in descriptions
    )

    assert any(
        "bill analysis application" in description
        for description in descriptions
    )

    print("Project description extraction: PASSED")


def test_project_technology_extraction():
    technologies = extract_project_technologies(SAMPLE_RESUME)

    assert "Python" in technologies
    assert "React" in technologies
    assert "FastAPI" in technologies
    assert "TypeScript" in technologies
    assert len(technologies) == len(set(technologies))

    print("Project technology extraction: PASSED")


def test_project_link_extraction():
    links = extract_project_links(SAMPLE_RESUME)

    urls = [link["url"] for link in links]
    link_types = [link["type"] for link in links]

    assert "https://github.com/example/ai-career-navigator" in urls
    assert "https://career-navigator.vercel.app" in urls
    assert "https://github.com/example/bill-guard-ai" in urls

    assert "Source Code" in link_types
    assert "Live Demo" in link_types

    print("Project link extraction: PASSED")


def test_duplicate_project_names():
    text = """
    PROJECTS

    BillGuard AI
    Developed a bill analysis application.

    BillGuard AI
    Built additional features for the application.
    """

    names = extract_project_names(text)

    assert names.count("BillGuard AI") == 1

    print("Duplicate project name handling: PASSED")


def test_missing_project_section():
    text = """
    JOHN SMITH

    EDUCATION

    Bachelor of Technology
    ABC University
    """

    sections = extract_project_sections(text)

    assert sections == []

    print("Missing project section handling: PASSED")


def test_combined_project_extraction():
    result = extract_project_information(SAMPLE_RESUME)

    assert "project_names" in result
    assert "project_descriptions" in result
    assert "technologies" in result
    assert "project_links" in result
    assert "project_sections" in result

    assert len(result["project_names"]) == 3
    assert len(result["project_descriptions"]) == 3
    assert len(result["project_links"]) == 3

    print("Combined project extraction: PASSED")


def test_empty_input():
    functions = [
        extract_project_sections,
        extract_project_names,
        extract_project_descriptions,
        extract_project_technologies,
        extract_project_links,
        extract_project_information,
    ]

    for function in functions:
        try:
            function("")
            assert False, f"{function.__name__} should reject empty input"
        except ProjectExtractionError:
            pass

    print("Empty input validation: PASSED")


def test_invalid_input():
    functions = [
        extract_project_sections,
        extract_project_names,
        extract_project_descriptions,
        extract_project_technologies,
        extract_project_links,
        extract_project_information,
    ]

    for function in functions:
        try:
            function(None)
            assert False, f"{function.__name__} should reject invalid input"
        except ProjectExtractionError:
            pass

    print("Invalid input validation: PASSED")


def test_skill_subsections_not_extracted_as_projects():
    text = """
    PROJECTS

    Resume Intelligence Platform
    - Built an offline hybrid NLP resume parser with Python and spaCy.

    Cloud Metrics Collector
    - Built a distributed telemetry collector using FastAPI and Docker.

    TECHNICAL SKILLS
    Languages: Python, Java, SQL
    Databases: PostgreSQL, MongoDB
    Developer Tools: Git, Docker, VS Code
    Cloud Technologies: AWS, GCP
    Soft Skills: Leadership, Communication
    """
    names = extract_project_names(text)
    assert "Resume Intelligence Platform" in names
    assert "Cloud Metrics Collector" in names
    for bad in ("Languages", "Databases", "Developer Tools", "Cloud Technologies", "Soft Skills"):
        assert not any(bad.lower() in n.lower() for n in names), f"Unexpected skill subsection in projects: {names}"

    # Also test when skill subheadings appear inside or adjacent to projects without a TECHNICAL SKILLS header
    text_unclosed = """
    PROJECTS

    Smart Search Engine
    - Implemented BM25 indexing in Python.

    Languages: Python, C++
    Databases: PostgreSQL, Redis
    Developer Tools: Git, Docker
    Cloud Technologies: AWS
    Soft Skills: Teamwork
    """
    names2 = extract_project_names(text_unclosed)
    assert names2 == ["Smart Search Engine"]
    print("Skill subsections excluded from projects: PASSED")


if __name__ == "__main__":
    test_project_section_extraction()
    test_project_name_extraction()
    test_project_description_extraction()
    test_project_technology_extraction()
    test_project_link_extraction()
    test_duplicate_project_names()
    test_missing_project_section()
    test_combined_project_extraction()
    test_empty_input()
    test_invalid_input()
    test_skill_subsections_not_extracted_as_projects()

    print("\nAll project extractor tests completed!")
