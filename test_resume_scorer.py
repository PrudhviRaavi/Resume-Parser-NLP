
from analytics.resume_scorer import (
    ResumeScoringError,
    calculate_resume_score,
    get_resume_score_feedback,
    SCORING_WEIGHTS,
)


def test_complete_resume_score():
    resume_data = {
        "personal_information": {"name": "John Smith"},
        "technical_skills": ["Python", "React"],
        "education": {"degree": "B.Tech"},
        "work_experience": {"companies": ["ABC Technologies"]},
        "projects": {"project_names": ["Resume Parser"]},
        "certifications": {"certification_names": ["AWS Certified"]},
        "achievements": ["Hackathon Winner"],
    }

    result = calculate_resume_score(resume_data)

    assert result["overall_score"] == 100
    assert result["maximum_score"] == 100
    assert result["missing_categories"] == []
    assert len(result["present_categories"]) == 7

    print("Complete resume scoring: PASSED")


def test_partial_resume_score():
    resume_data = {
        "personal_information": {"name": "John Smith"},
        "technical_skills": ["Python"],
        "education": {"degree": "B.Tech"},
        "projects": {"project_names": ["Resume Parser"]},
    }

    result = calculate_resume_score(resume_data)

    assert result["overall_score"] == 65
    assert "work_experience" in result["missing_categories"]
    assert "certifications" in result["missing_categories"]
    assert "achievements" in result["missing_categories"]

    print("Partial resume scoring: PASSED")


def test_empty_categories():
    resume_data = {
        "personal_information": {},
        "technical_skills": [],
        "education": {},
        "work_experience": {},
        "projects": {},
        "certifications": {},
        "achievements": [],
    }

    result = calculate_resume_score(resume_data)

    assert result["overall_score"] == 0
    assert len(result["missing_categories"]) == 7
    assert result["present_categories"] == []

    print("Empty category handling: PASSED")


def test_nested_empty_values():
    resume_data = {
        "personal_information": {
            "name": "",
            "email": None,
            "phone": "",
        }
    }

    result = calculate_resume_score(resume_data)

    assert result["overall_score"] == 0
    assert "personal_information" in result["missing_categories"]

    print("Nested empty value handling: PASSED")


def test_category_weights():
    assert sum(SCORING_WEIGHTS.values()) == 100

    resume_data = {
        "personal_information": {"name": "John Smith"},
    }

    result = calculate_resume_score(resume_data)

    assert result["category_scores"]["personal_information"]["weight"] == 15
    assert result["category_scores"]["personal_information"]["earned_score"] == 15
    assert result["category_scores"]["technical_skills"]["earned_score"] == 0

    print("Category weight calculation: PASSED")


def test_resume_score_feedback():
    assert get_resume_score_feedback(95) == (
        "Excellent resume completeness."
    )

    assert get_resume_score_feedback(80) == (
        "Good resume completeness. A few sections may need attention."
    )

    assert get_resume_score_feedback(60) == (
        "Moderate resume completeness. Consider adding missing sections."
    )

    assert get_resume_score_feedback(30) == (
        "Low resume completeness. Several important sections are missing."
    )

    assert get_resume_score_feedback(10) == (
        "Very low resume completeness. Add essential resume information."
    )

    print("Resume score feedback: PASSED")


def test_empty_resume_validation():
    try:
        calculate_resume_score({})
        assert False, "Empty resume data should be rejected."
    except ResumeScoringError:
        pass

    print("Empty resume validation: PASSED")


def test_invalid_resume_validation():
    invalid_values = [
        None,
        "invalid",
        [],
        123,
    ]

    for value in invalid_values:
        try:
            calculate_resume_score(value)
            assert False, "Invalid resume data should be rejected."
        except ResumeScoringError:
            pass

    print("Invalid resume validation: PASSED")


def test_invalid_feedback_score():
    invalid_scores = [
        -1,
        101,
        "85",
        None,
        True,
    ]

    for score in invalid_scores:
        try:
            get_resume_score_feedback(score)
            assert False, "Invalid score should be rejected."
        except ResumeScoringError:
            pass

    print("Invalid feedback score validation: PASSED")


if __name__ == "__main__":
    test_complete_resume_score()
    test_partial_resume_score()
    test_empty_categories()
    test_nested_empty_values()
    test_category_weights()
    test_resume_score_feedback()
    test_empty_resume_validation()
    test_invalid_resume_validation()
    test_invalid_feedback_score()

    print("\nAll resume scorer tests completed!")
