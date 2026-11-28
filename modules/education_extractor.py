
"""
Education information extraction module.

Extracts degree names, institutions, academic years and scores
from resume text using dictionaries and regular expressions.
"""

import re

from data.education_dictionary import (
    DEGREE_DICTIONARY,
    INSTITUTION_KEYWORDS,
)


class EducationExtractionError(Exception):
    """Raised when education information extraction fails."""


def extract_degrees(text):
    """Identify standardized degree names in resume text."""

    if not isinstance(text, str):
        raise EducationExtractionError("Input must be a string.")

    degrees_found = set()

    for standard_name, aliases in DEGREE_DICTIONARY.items():
        for alias in aliases:
            pattern = re.compile(
                r"(?<![A-Za-z0-9])"
                + re.escape(alias)
                + r"(?![A-Za-z0-9])",
                re.IGNORECASE,
            )

            if pattern.search(text):
                degrees_found.add(standard_name)
                break

    return sorted(degrees_found)


def extract_institutions(text):
    """
    Identify likely educational institution names
    while ignoring achievement and description bullets.
    """

    if not isinstance(text, str):
        raise EducationExtractionError("Input must be a string.")

    institutions = []

    for line in text.splitlines():
        cleaned_line = re.sub(r"\s+", " ", line).strip()

        if not cleaned_line:
            continue

        # Ignore bullet-point descriptions and achievements.
        if re.match(r"^[\s•●▪◦‣*\-]", cleaned_line):
            continue

        lowered_line = cleaned_line.lower()

        if any(
            keyword in lowered_line
            for keyword in INSTITUTION_KEYWORDS
        ):
            institutions.append(cleaned_line)

    return list(dict.fromkeys(institutions))



def extract_academic_years(text):
    """
    Extract academic years only from the Education section.

    Supports:
    2024 - 2028
    Jul 2024 - May 2028
    2022
    """

    if not isinstance(text, str):
        raise EducationExtractionError("Input must be a string.")

    lines = text.splitlines()

    education_lines = []
    inside_education = False
    education_heading_found = False

    stop_headings = {
        "experience",
        "work experience",
        "professional experience",
        "internships",
        "projects",
        "skills",
        "skills summary",
        "technical skills",
        "certifications",
        "achievements",
        "leadership and achievements",
        "awards",
    }

    for line in lines:
        cleaned_line = line.strip()
        normalized_line = cleaned_line.lower().strip(" :#")

        if normalized_line == "education":
            inside_education = True
            education_heading_found = True
            continue

        if inside_education and normalized_line in stop_headings:
            break

        if inside_education:
            education_lines.append(cleaned_line)

    # Preserve compatibility with resumes that have no Education heading.
    if not education_heading_found:
        education_text = text
    else:
        education_text = "\n".join(education_lines)

    year_pattern = re.compile(
        r"(?<!\d)"
        r"(?:(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
        r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|"
        r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+)?"
        r"((?:19|20)\d{2})"
        r"(?:\s*[-–—]\s*"
        r"(?:(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
        r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|"
        r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+)?"
        r"((?:19|20)\d{2}))?"
        r"(?!\d)",
        re.IGNORECASE,
    )

    years = []

    for match in year_pattern.finditer(education_text):
        start_year = match.group(1)
        end_year = match.group(2)

        value = (
            f"{start_year}-{end_year}"
            if end_year
            else start_year
        )

        years.append(value)

    return list(dict.fromkeys(years))


def extract_academic_scores(text):
    """
    Extract CGPA, GPA and percentage values.

    Supports examples such as:
        CGPA: 9.10
        GPA - 3.8/4.0
        Percentage: 91%
        85.5 percent
        8.7 CGPA
    """

    if not isinstance(text, str):
        raise EducationExtractionError("Input must be a string.")

    scores = []

    number = r"\d{1,3}(?:\.\d+)?(?:\s*/\s*\d{1,3}(?:\.\d+)?)?"

    patterns = [
        (
            "CGPA",
            re.compile(
                rf"\bCGPA\b\s*[:=\-]?\s*({number})",
                re.IGNORECASE,
            ),
        ),
        (
            "GPA",
            re.compile(
                rf"\bGPA\b\s*[:=\-]?\s*({number})",
                re.IGNORECASE,
            ),
        ),
        (
            "CGPA",
            re.compile(
                rf"({number})\s*[-]?\s*\bCGPA\b",
                re.IGNORECASE,
            ),
        ),
        (
            "GPA",
            re.compile(
                rf"({number})\s*[-]?\s*\bGPA\b",
                re.IGNORECASE,
            ),
        ),
        (
            "Percentage",
            re.compile(
                rf"\b(?:percentage|percent)\b\s*[:=\-]?\s*({number})\s*%?",
                re.IGNORECASE,
            ),
        ),
        (
            "Percentage",
            re.compile(
                rf"({number})\s*%",
                re.IGNORECASE,
            ),
        ),
        (
            "Percentage",
            re.compile(
                rf"({number})\s+\bpercent\b",
                re.IGNORECASE,
            ),
        ),
    ]

    for score_type, pattern in patterns:
        for match in pattern.finditer(text):
            value = re.sub(r"\s+", "", match.group(1))

            item = {
                "type": score_type,
                "value": value,
            }

            if item not in scores:
                scores.append(item)

    return scores


def extract_education_information(text):
    """
    Extract all supported education information.

    Returns:
        dict: Degrees, institutions, academic years,
              academic scores and education-related lines.
    """

    if not isinstance(text, str):
        raise EducationExtractionError("Input must be a string.")

    if not text.strip():
        raise EducationExtractionError("Resume text cannot be empty.")

    degrees = extract_degrees(text)
    institutions = extract_institutions(text)
    years = extract_academic_years(text)
    scores = extract_academic_scores(text)

    education_entries = []

    for line in text.splitlines():
        cleaned_line = re.sub(r"\s+", " ", line).strip()

        if not cleaned_line:
            continue

        lowered_line = cleaned_line.lower()

        has_institution = any(
            keyword in lowered_line
            for keyword in INSTITUTION_KEYWORDS
        )

        has_degree = any(
            degree.lower() in lowered_line
            for degree in degrees
        )

        has_year = bool(
            re.search(r"(?<!\d)(?:19|20)\d{2}(?!\d)", cleaned_line)
        )

        has_score = bool(
            re.search(
                r"\b(?:cgpa|gpa|percentage|percent)\b|%",
                cleaned_line,
                re.IGNORECASE,
            )
        )

        if has_institution or has_degree or has_year or has_score:
            education_entries.append(cleaned_line)

    return {
        "degrees": degrees,
        "institutions": institutions,
        "academic_years": years,
        "academic_scores": scores,
        "education_entries": list(dict.fromkeys(education_entries)),
    }
