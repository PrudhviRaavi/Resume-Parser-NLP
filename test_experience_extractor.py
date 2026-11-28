
from modules.experience_extractor import (
    extract_job_titles,
    extract_employment_dates,
    extract_companies,
    extract_experience_sections,
    calculate_experience_duration,
    extract_work_experience,
    ExperienceExtractionError,
)


def test_job_title_extraction():
    text = """
    Software Engineer
    Frontend Developer
    AI/ML Intern
    Data Analyst
    """

    titles = extract_job_titles(text)

    assert "Software Engineer" in titles
    assert "Frontend Developer" in titles
    assert "AI/ML Intern" in titles
    assert "Data Analyst" in titles

    print("Job title extraction: PASSED")


def test_case_insensitive_job_titles():
    text = "SOFTWARE ENGINEER, frontend developer, DATA ANALYST"

    titles = extract_job_titles(text)

    assert "Software Engineer" in titles
    assert "Frontend Developer" in titles
    assert "Data Analyst" in titles

    print("Case-insensitive job title matching: PASSED")


def test_employment_date_extraction():
    text = """
    Jan 2025 - Jun 2025
    2024 - 2026
    01/2023 - 12/2023
    """

    dates = extract_employment_dates(text)

    assert len(dates) == 3

    assert dates[0]["start_date"] == "Jan 2025"
    assert dates[0]["end_date"] == "Jun 2025"

    assert dates[1]["start_date"] == "2024"
    assert dates[1]["end_date"] == "2026"

    assert dates[2]["start_date"] == "01/2023"
    assert dates[2]["end_date"] == "12/2023"

    print("Employment date extraction: PASSED")


def test_current_employment_detection():
    text = "Software Developer | Jan 2025 - Present"

    dates = extract_employment_dates(text)

    assert len(dates) == 1
    assert dates[0]["is_current"] is True

    print("Current employment detection: PASSED")


def test_company_extraction():
    text = """
    ABC Technologies
    XYZ Solutions
    Global Software Services
    """

    companies = extract_companies(text)

    assert "ABC Technologies" in companies
    assert "XYZ Solutions" in companies
    assert "Global Software Services" in companies

    print("Company extraction: PASSED")


def test_experience_section_extraction():
    text = """
    EDUCATION

    ABC University

    WORK EXPERIENCE

    Software Developer
    ABC Technologies
    Jan 2025 - Present

    PROJECTS

    Resume Parser
    Python and NLP
    """

    sections = extract_experience_sections(text)

    assert len(sections) == 1
    assert "Software Developer" in sections[0]
    assert "ABC Technologies" in sections[0]
    assert "Resume Parser" not in sections[0]

    print("Experience section extraction: PASSED")


def test_experience_duration():
    duration = calculate_experience_duration(
        "Jan 2024",
        "Jan 2025",
    )

    assert duration == {
        "years": 1,
        "months": 0,
        "total_months": 12,
    }

    print("Experience duration calculation: PASSED")


def test_experience_duration_with_months():
    duration = calculate_experience_duration(
        "Jan 2024",
        "Jun 2025",
    )

    assert duration == {
        "years": 1,
        "months": 5,
        "total_months": 17,
    }

    print("Duration with additional months: PASSED")


def test_invalid_duration():
    duration = calculate_experience_duration(
        "Jan 2025",
        "Jan 2024",
    )

    assert duration is None

    print("Invalid duration handling: PASSED")




def test_combined_experience_extraction():
    text = """
    WORK EXPERIENCE

    Software Developer
    ABC Technologies
    Jan 2025 - Present

    Data Analyst Intern
    XYZ Solutions
    Jun 2024 - Dec 2024

    EDUCATION

    ABC University
    """

    result = extract_work_experience(text)

    assert "Software Developer" in result["job_titles"]
    assert "Software Engineer" not in result["job_titles"]

    assert "Data Analyst Intern" in result["job_titles"]
    assert "ABC Technologies" in result["companies"]
    assert "XYZ Solutions" in result["companies"]

    assert len(result["employment_dates"]) == 2
    assert len(result["experience_sections"]) == 1

    print("Combined experience extraction: PASSED")


def test_empty_input():
    try:
        extract_work_experience("")
        assert False, "Expected ExperienceExtractionError"
    except ExperienceExtractionError:
        pass

    print("Empty input validation: PASSED")


def test_invalid_input():
    try:
        extract_work_experience(None)
        assert False, "Expected ExperienceExtractionError"
    except ExperienceExtractionError:
        pass

    print("Invalid input validation: PASSED")


if __name__ == "__main__":
    test_job_title_extraction()
    test_case_insensitive_job_titles()
    test_employment_date_extraction()
    test_current_employment_detection()
    test_company_extraction()
    test_experience_section_extraction()
    test_experience_duration()
    test_experience_duration_with_months()
    test_invalid_duration()
    test_combined_experience_extraction()
    test_empty_input()
    test_invalid_input()

    print("\nAll experience extractor tests completed!")
