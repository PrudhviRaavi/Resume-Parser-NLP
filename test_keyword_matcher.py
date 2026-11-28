
from analytics.keyword_matcher import (
    KeywordMatchingError,
    match_job_description,
    get_match_feedback,
)


SAMPLE_RESUME = """
John Smith

Technical Skills

Python
React
FastAPI

Projects

Resume Parser
Developed an NLP application using Python and FastAPI.
Built the frontend using React.
"""


SAMPLE_JOB_DESCRIPTION = """
We are looking for a developer with experience in:

Python
React
FastAPI
TypeScript

The candidate should be able to develop scalable applications.
"""


def test_basic_keyword_matching():
    result = match_job_description(
        SAMPLE_RESUME,
        SAMPLE_JOB_DESCRIPTION,
    )

    assert "Python" in result["matched_skills"]
    assert "React" in result["matched_skills"]
    assert "FastAPI" in result["matched_skills"]

    assert result["matched_count"] == 3

    print("Basic keyword matching: PASSED")


def test_missing_skill_identification():
    result = match_job_description(
        SAMPLE_RESUME,
        SAMPLE_JOB_DESCRIPTION,
    )

    assert "TypeScript" in result["missing_skills"]

    print("Missing skill identification: PASSED")


def test_match_percentage():
    result = match_job_description(
        SAMPLE_RESUME,
        SAMPLE_JOB_DESCRIPTION,
    )

    expected_percentage = round(
        (
            result["matched_count"]
            / result["total_required_skills"]
        ) * 100,
        2,
    )

    assert result["match_percentage"] == expected_percentage

    print("Match percentage calculation: PASSED")


def test_case_insensitive_matching():
    resume = """
    Technical Skills

    PYTHON
    react
    FASTAPI
    """

    job_description = """
    Required Skills

    python
    REACT
    fastapi
    """

    result = match_job_description(
        resume,
        job_description,
    )

    assert result["matched_count"] == 3
    assert result["missing_skills"] == []
    assert result["match_percentage"] == 100.0

    print("Case-insensitive matching: PASSED")


def test_duplicate_skill_handling():
    resume = """
    Python
    Python
    React
    React
    FastAPI
    """

    job_description = """
    Python
    Python
    React
    FastAPI
    """

    result = match_job_description(
        resume,
        job_description,
    )

    assert result["total_required_skills"] == 3
    assert result["matched_count"] == 3
    assert result["match_percentage"] == 100.0

    print("Duplicate skill handling: PASSED")


def test_resume_without_required_skills():
    resume = """
    John Smith

    Interested in learning and problem solving.
    """

    job_description = """
    Required technical skills:

    Python
    React
    FastAPI
    """

    result = match_job_description(
        resume,
        job_description,
    )

    assert result["matched_skills"] == []
    assert result["missing_count"] == result["total_required_skills"]
    assert result["match_percentage"] == 0.0

    print("Resume without required skills: PASSED")


def test_match_feedback():
    assert get_match_feedback(90) == (
        "Strong technical keyword match."
    )

    assert get_match_feedback(70) == (
        "Good technical keyword match. Some skills may be missing."
    )

    assert get_match_feedback(50) == (
        "Moderate technical keyword match. Consider improving skill alignment."
    )

    assert get_match_feedback(20) == (
        "Low technical keyword match. Several required skills are missing."
    )

    print("Match feedback: PASSED")


def test_empty_resume_validation():
    try:
        match_job_description(
            "",
            SAMPLE_JOB_DESCRIPTION,
        )
        assert False, "Empty resume text should be rejected."
    except KeywordMatchingError:
        pass

    print("Empty resume validation: PASSED")


def test_empty_job_description_validation():
    try:
        match_job_description(
            SAMPLE_RESUME,
            "",
        )
        assert False, "Empty job description should be rejected."
    except KeywordMatchingError:
        pass

    print("Empty job description validation: PASSED")


def test_invalid_input_validation():
    invalid_values = [
        None,
        123,
        [],
        {},
    ]

    for value in invalid_values:
        try:
            match_job_description(
                value,
                SAMPLE_JOB_DESCRIPTION,
            )
            assert False, "Invalid resume input should be rejected."
        except KeywordMatchingError:
            pass

        try:
            match_job_description(
                SAMPLE_RESUME,
                value,
            )
            assert False, "Invalid job description should be rejected."
        except KeywordMatchingError:
            pass

    print("Invalid input validation: PASSED")


def test_job_description_without_recognized_skills():
    job_description = """
    We need a candidate with good communication,
    teamwork and leadership abilities.
    """

    try:
        match_job_description(
            SAMPLE_RESUME,
            job_description,
        )
        assert False, "Job description without recognized skills should be rejected."
    except KeywordMatchingError:
        pass

    print("Unrecognized job skills validation: PASSED")


def test_invalid_match_feedback():
    invalid_scores = [
        -1,
        101,
        "80",
        None,
        True,
    ]

    for score in invalid_scores:
        try:
            get_match_feedback(score)
            assert False, "Invalid match percentage should be rejected."
        except KeywordMatchingError:
            pass

    print("Invalid match feedback validation: PASSED")


if __name__ == "__main__":
    test_basic_keyword_matching()
    test_missing_skill_identification()
    test_match_percentage()
    test_case_insensitive_matching()
    test_duplicate_skill_handling()
    test_resume_without_required_skills()
    test_match_feedback()
    test_empty_resume_validation()
    test_empty_job_description_validation()
    test_invalid_input_validation()
    test_job_description_without_recognized_skills()
    test_invalid_match_feedback()

    print("\nAll keyword matcher tests completed!")
