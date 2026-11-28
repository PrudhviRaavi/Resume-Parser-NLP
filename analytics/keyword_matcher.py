
import re

from modules.skill_extractor import extract_technical_skills


class KeywordMatchingError(Exception):
    """Custom exception for job keyword matching errors."""
    pass


def _validate_text(value, field_name):
    """Validate resume or job description text."""

    if not isinstance(value, str):
        raise KeywordMatchingError(
            f"{field_name} must be a string."
        )

    if not value.strip():
        raise KeywordMatchingError(
            f"{field_name} cannot be empty."
        )


def _flatten_skills(value):
    """Convert nested skill extractor results into a flat list."""

    skills = []

    if isinstance(value, str):
        if value.strip():
            skills.append(value.strip())

    elif isinstance(value, dict):
        for item in value.values():
            skills.extend(_flatten_skills(item))

    elif isinstance(value, (list, tuple, set)):
        for item in value:
            skills.extend(_flatten_skills(item))

    return skills


def _normalize_skill(skill):
    """Normalize a skill for case-insensitive comparison."""

    return re.sub(
        r"\s+",
        " ",
        skill.strip().casefold(),
    )


def _extract_unique_skills(text):
    """Extract and deduplicate technical skills from text."""

    extracted = extract_technical_skills(text)
    flattened = _flatten_skills(extracted)

    unique_skills = []
    seen = set()

    for skill in flattened:
        normalized = _normalize_skill(skill)

        if normalized and normalized not in seen:
            seen.add(normalized)
            unique_skills.append(skill.strip())

    return unique_skills


def get_match_feedback(match_percentage):
    """Generate feedback based on the keyword match percentage."""

    if (
        isinstance(match_percentage, bool)
        or not isinstance(match_percentage, (int, float))
    ):
        raise KeywordMatchingError(
            "Match percentage must be a numeric value."
        )

    if not 0 <= match_percentage <= 100:
        raise KeywordMatchingError(
            "Match percentage must be between 0 and 100."
        )

    if match_percentage >= 80:
        return "Strong technical keyword match."

    elif match_percentage >= 60:
        return "Good technical keyword match. Some skills may be missing."

    elif match_percentage >= 40:
        return "Moderate technical keyword match. Consider improving skill alignment."

    return "Low technical keyword match. Several required skills are missing."


def match_job_description(resume_text, job_description):
    """
    Compare resume technical skills with job description skills.

    Args:
        resume_text: Extracted text from the candidate's resume.
        job_description: Text describing the target job.

    Returns:
        A dictionary containing matched skills, missing skills,
        match percentage and feedback.

    The percentage is calculated as:

        (Matched required skills / Total required skills) * 100

    Only technical skills recognized by the existing skills
    dictionary are included in this calculation.
    """

    _validate_text(resume_text, "Resume text")
    _validate_text(job_description, "Job description")

    resume_skills = _extract_unique_skills(resume_text)
    required_skills = _extract_unique_skills(job_description)

    if not required_skills:
        raise KeywordMatchingError(
            "No recognized technical skills found in the job description."
        )

    resume_skill_map = {
        _normalize_skill(skill): skill
        for skill in resume_skills
    }

    matched_skills = []
    missing_skills = []

    for required_skill in required_skills:
        normalized = _normalize_skill(required_skill)

        if normalized in resume_skill_map:
            matched_skills.append(required_skill)
        else:
            missing_skills.append(required_skill)

    total_required = len(required_skills)
    matched_count = len(matched_skills)
    missing_count = len(missing_skills)

    match_percentage = round(
        (matched_count / total_required) * 100,
        2,
    )

    return {
        "resume_skills": resume_skills,
        "required_skills": required_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "total_required_skills": total_required,
        "matched_count": matched_count,
        "missing_count": missing_count,
        "match_percentage": match_percentage,
        "feedback": get_match_feedback(match_percentage),
    }
