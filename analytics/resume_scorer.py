
class ResumeScoringError(Exception):
    """Custom exception for resume scoring errors."""
    pass


SCORING_WEIGHTS = {
    "personal_information": 15,
    "technical_skills": 20,
    "education": 15,
    "work_experience": 20,
    "projects": 15,
    "certifications": 10,
    "achievements": 5,
}


def _validate_resume_data(resume_data):
    """Validate the extracted resume data."""

    if not isinstance(resume_data, dict):
        raise ResumeScoringError(
            "Resume data must be a dictionary."
        )

    if not resume_data:
        raise ResumeScoringError(
            "Resume data cannot be empty."
        )


IGNORED_SCORING_KEYS = {
    "experience_sections",
    "project_sections",
    "certification_sections",
    "achievement_sections",
    "academic_years",
    "education_entries",
}


def _is_present(value):
    """Recursively check whether a value contains meaningful extracted information."""

    if value is None:
        return False

    if isinstance(value, str):
        return bool(value.strip())

    if isinstance(value, dict):
        return any(
            _is_present(item)
            for key, item in value.items()
            if key not in IGNORED_SCORING_KEYS
        )

    if isinstance(value, (list, tuple, set)):
        return any(_is_present(item) for item in value)

    if isinstance(value, bool):
        return value

    if isinstance(value, (int, float)):
        return value != 0

    return bool(value)


def calculate_resume_score(resume_data):
    """
    Calculate a resume completeness score out of 100.

    Expected input structure:

    {
        "personal_information": {...},
        "technical_skills": [...],
        "education": {...},
        "work_experience": {...},
        "projects": {...},
        "certifications": {...},
        "achievements": [...]
    }

    Each category receives its configured weight when
    meaningful extracted information is present.
    """

    _validate_resume_data(resume_data)

    category_presence = {
        category: _is_present(resume_data.get(category))
        for category in SCORING_WEIGHTS
    }

    category_scores = {}
    total_score = 0

    for category, weight in SCORING_WEIGHTS.items():
        earned_score = weight if category_presence[category] else 0

        category_scores[category] = {
            "weight": weight,
            "earned_score": earned_score,
            "present": category_presence[category],
        }

        total_score += earned_score

    present_categories = [
        category
        for category, present in category_presence.items()
        if present
    ]

    missing_categories = [
        category
        for category, present in category_presence.items()
        if not present
    ]

    return {
        "overall_score": total_score,
        "maximum_score": 100,
        "category_scores": category_scores,
        "present_categories": present_categories,
        "missing_categories": missing_categories,
    }


def get_resume_score_feedback(score):
    """Generate feedback based on the resume completeness score."""

    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ResumeScoringError(
            "Score must be a numeric value."
        )

    if not 0 <= score <= 100:
        raise ResumeScoringError(
            "Score must be between 0 and 100."
        )

    if score >= 90:
        return "Excellent resume completeness."

    elif score >= 75:
        return "Good resume completeness. A few sections may need attention."

    elif score >= 50:
        return "Moderate resume completeness. Consider adding missing sections."

    elif score >= 25:
        return "Low resume completeness. Several important sections are missing."

    return "Very low resume completeness. Add essential resume information."
