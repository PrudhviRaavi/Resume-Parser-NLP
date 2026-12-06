
from modules.education_extractor import (
    extract_degrees,
    extract_institutions,
    extract_academic_years,
    extract_academic_scores,
    extract_education_information,
    EducationExtractionError,
)


def test_degree_extraction():
    text = """
    B.Tech in Artificial Intelligence and Data Science
    MBA
    Master of Science
    """

    degrees = extract_degrees(text)

    assert "Bachelor of Technology" in degrees
    assert "Master of Business Administration" in degrees
    assert "Master of Science" in degrees

    print("Degree extraction: PASSED")


def test_degree_case_insensitive():
    text = "b.tech, MBA and bsc"

    degrees = extract_degrees(text)

    assert "Bachelor of Technology" in degrees
    assert "Master of Business Administration" in degrees
    assert "Bachelor of Science" in degrees

    print("Case-insensitive degree matching: PASSED")


def test_partial_degree_matching():
    text = "The word technology should not trigger degree detection."

    degrees = extract_degrees(text)

    assert "Bachelor of Technology" not in degrees

    print("Partial degree matching: PASSED")


def test_institution_extraction():
    text = """
    Education
    ABC Institute of Technology
    XYZ University
    NRI Junior College
    """

    institutions = extract_institutions(text)

    assert "ABC Institute of Technology" in institutions
    assert "XYZ University" in institutions
    assert "NRI Junior College" in institutions

    print("Institution extraction: PASSED")


def test_academic_year_extraction():
    text = """
    B.Tech: 2024 - 2028
    Class XII: 2022
    """

    years = extract_academic_years(text)

    assert "2024-2028" in years
    assert "2022" in years

    print("Academic year extraction: PASSED")


def test_academic_score_extraction():
    text = """
    CGPA: 9.10
    GPA: 3.8/4.0
    Percentage: 91%
    Class XII: 83.5 percent
    """

    scores = extract_academic_scores(text)

    assert {"type": "CGPA", "value": "9.10"} in scores
    assert {"type": "GPA", "value": "3.8/4.0"} in scores
    assert {"type": "Percentage", "value": "91"} in scores
    assert {"type": "Percentage", "value": "83.5"} in scores

    print("Academic score extraction: PASSED")


def test_duplicate_removal():
    text = "B.Tech B.Tech b.tech"

    degrees = extract_degrees(text)

    assert degrees.count("Bachelor of Technology") == 1

    print("Duplicate degree removal: PASSED")


def test_combined_education_extraction():
    text = """
    EDUCATION

    Bachelor of Technology in Computer Science
    ABC Institute of Technology
    2024 - 2028
    CGPA: 9.10

    Class XII
    NRI Junior College
    2022
    Percentage: 83.5%
    """

    result = extract_education_information(text)

    assert "Bachelor of Technology" in result["degrees"]
    assert "ABC Institute of Technology" in result["institutions"]
    assert "NRI Junior College" in result["institutions"]
    assert "2024-2028" in result["academic_years"]
    assert {"type": "CGPA", "value": "9.10"} in result["academic_scores"]

    assert len(result["education_entries"]) > 0

    print("Combined education extraction: PASSED")


def test_empty_input():
    try:
        extract_education_information("")
        assert False, "Expected EducationExtractionError"
    except EducationExtractionError:
        pass

    print("Empty input validation: PASSED")


def test_invalid_input():
    try:
        extract_education_information(None)
        assert False, "Expected EducationExtractionError"
    except EducationExtractionError:
        pass

    print("Invalid input validation: PASSED")


def test_international_institutions_and_field_of_study():
    edu_text = """
    EDUCATION
    Bachelor of Technology in Computer Science
    Amrita Vishwa Vidyapeetham | 2020 - 2024
    CGPA: 8.9/10

    M.Sc. in Data Science
    ETH Zürich | 2024 - 2026

    B.Tech. in Computer Science (Cybersecurity)
    """
    res = extract_education_information(edu_text)
    entries = res["entries"]
    assert len(entries) == 3

    assert entries[0]["degree"] == "Bachelor of Technology"
    assert entries[0]["field_of_study"] == "Computer Science"
    assert entries[0]["institution"] == "Amrita Vishwa Vidyapeetham"

    assert entries[1]["degree"] == "Master of Science"
    assert entries[1]["field_of_study"] == "Data Science"
    assert entries[1]["institution"] == "ETH Zürich"

    assert entries[2]["degree"] == "Bachelor of Technology"
    assert entries[2]["field_of_study"] == "Computer Science (Cybersecurity)"
    assert entries[2]["institution"] is None

    abbr = extract_education_information("EDUCATION\nB.Tech in Computer Science\nNIT Surathkal | 2018 - 2022")
    assert any("NIT Surathkal" in inst for inst in abbr["institutions"])

    print("International institutions & field of study: PASSED")


if __name__ == "__main__":
    test_degree_extraction()
    test_degree_case_insensitive()
    test_partial_degree_matching()
    test_institution_extraction()
    test_academic_year_extraction()
    test_academic_score_extraction()
    test_duplicate_removal()
    test_combined_education_extraction()
    test_empty_input()
    test_invalid_input()
    test_international_institutions_and_field_of_study()

    print("\nAll education extractor tests completed!")
