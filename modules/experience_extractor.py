
"""
Work experience extraction module.

Uses curated job title dictionaries, regular expressions,
and resume section context to identify employment information.
"""

import re
from datetime import date

from data.experience_dictionary import (
    JOB_TITLE_DICTIONARY,
    EXPERIENCE_SECTION_HEADINGS,
    NON_EXPERIENCE_SECTION_HEADINGS,
    ORGANIZATION_KEYWORDS,
    CURRENT_EMPLOYMENT_TERMS,
)


class ExperienceExtractionError(Exception):
    """Raised when work experience extraction fails."""


MONTH_PATTERN = (
    r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
    r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|"
    r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
)

DATE_PATTERN = (
    rf"(?:"
    rf"(?:{MONTH_PATTERN})\.?\s+(?:19|20)\d{{2}}|"
    rf"(?:19|20)\d{{2}}\s+(?:{MONTH_PATTERN})\.?|"
    rf"(?:19|20)\d{{2}}|"
    rf"\d{{1,2}}/\d{{4}}"
    rf")"
)

DATE_RANGE_REGEX = re.compile(
    rf"(?P<start>{DATE_PATTERN})"
    rf"\s*(?:-|–|—|to|until)\s*"
    rf"(?P<end>{DATE_PATTERN}|Present|Current|Currently|Till Date|To Date|Ongoing)",
    re.IGNORECASE,
)


MONTHS = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def extract_job_titles(text):
    """Extract standardized job titles from resume text."""

    if not isinstance(text, str):
        raise ExperienceExtractionError("Input must be a string.")

    found_titles = set()

    for standard_title, aliases in JOB_TITLE_DICTIONARY.items():
        for alias in aliases:
            pattern = re.compile(
                r"(?<![A-Za-z0-9])"
                + re.escape(alias)
                + r"(?![A-Za-z0-9])",
                re.IGNORECASE,
            )

            if pattern.search(text):
                found_titles.add(standard_title)
                break

    return sorted(found_titles)


def extract_employment_dates(text):
    """
    Extract employment date ranges.

    Returns a list of dictionaries containing start date,
    end date, and whether the employment is current.
    """

    if not isinstance(text, str):
        raise ExperienceExtractionError("Input must be a string.")

    date_ranges = []

    for match in DATE_RANGE_REGEX.finditer(text):
        start = re.sub(r"\s+", " ", match.group("start")).strip()
        end = re.sub(r"\s+", " ", match.group("end")).strip()

        is_current = end.lower() in CURRENT_EMPLOYMENT_TERMS

        item = {
            "start_date": start,
            "end_date": end,
            "is_current": is_current,
        }

        if item not in date_ranges:
            date_ranges.append(item)

    return date_ranges


def extract_companies(text):
    """
    Identify likely organization names from resume lines.

    Uses organization-related keywords as clues.
    This is a heuristic, not a guarantee of company identity.
    """

    if not isinstance(text, str):
        raise ExperienceExtractionError("Input must be a string.")

    companies = []

    for line in text.splitlines():
        cleaned = re.sub(r"\s+", " ", line).strip()

        if not cleaned:
            continue

        lowered = cleaned.lower()

        if any(
            keyword in lowered
            for keyword in ORGANIZATION_KEYWORDS
        ):
            companies.append(cleaned)

    return list(dict.fromkeys(companies))


def extract_experience_sections(text):
    """
    Extract text found under work experience headings.

    Stops when a known non-experience section heading is found.
    """

    if not isinstance(text, str):
        raise ExperienceExtractionError("Input must be a string.")

    lines = text.splitlines()
    sections = []
    current_lines = []
    inside_section = False

    for line in lines:
        cleaned = line.strip()
        normalized = re.sub(r"[^a-z ]", "", cleaned.lower())
        normalized = re.sub(r"\s+", " ", normalized).strip()

        if not cleaned:
            if inside_section and current_lines:
                current_lines.append("")
            continue

        if normalized in EXPERIENCE_SECTION_HEADINGS:
            if current_lines:
                sections.append("\n".join(current_lines).strip())

            current_lines = []
            inside_section = True
            continue

        if normalized in NON_EXPERIENCE_SECTION_HEADINGS:
            if inside_section and current_lines:
                sections.append("\n".join(current_lines).strip())

            current_lines = []
            inside_section = False
            continue

        if inside_section:
            current_lines.append(cleaned)

    if inside_section and current_lines:
        sections.append("\n".join(current_lines).strip())

    return sections


def _parse_date(value):
    """Convert supported date formats into (year, month)."""

    value = value.strip().replace(".", "")

    if value.lower() in CURRENT_EMPLOYMENT_TERMS:
        today = date.today()
        return today.year, today.month

    numeric_month = re.fullmatch(r"(\d{1,2})/(\d{4})", value)

    if numeric_month:
        month = int(numeric_month.group(1))
        year = int(numeric_month.group(2))

        if 1 <= month <= 12:
            return year, month

        return None

    month_year = re.fullmatch(
        rf"({MONTH_PATTERN})\s+((?:19|20)\d{{2}})",
        value,
        re.IGNORECASE,
    )

    if month_year:
        month = MONTHS.get(month_year.group(1).lower())
        year = int(month_year.group(2))
        return year, month

    year_month = re.fullmatch(
        rf"((?:19|20)\d{{2}})\s+({MONTH_PATTERN})",
        value,
        re.IGNORECASE,
    )

    if year_month:
        year = int(year_month.group(1))
        month = MONTHS.get(year_month.group(2).lower())
        return year, month

    if re.fullmatch(r"(?:19|20)\d{2}", value):
        return int(value), 1

    return None


def calculate_experience_duration(start_date, end_date):
    """
    Calculate duration between two supported dates.

    Returns the duration in years and months.
    Returns None if either date cannot be parsed or the
    end date occurs before the start date.
    """

    start = _parse_date(start_date)
    end = _parse_date(end_date)

    if start is None or end is None:
        return None

    start_year, start_month = start
    end_year, end_month = end

    total_months = (
        (end_year - start_year) * 12
        + (end_month - start_month)
    )

    if total_months < 0:
        return None

    years, months = divmod(total_months, 12)

    return {
        "years": years,
        "months": months,
        "total_months": total_months,
    }


def extract_work_experience(text):
    """
    Extract a combined work experience summary.

    Returns job titles, companies, employment date ranges,
    experience sections, and individual durations.
    """

    if not isinstance(text, str):
        raise ExperienceExtractionError("Input must be a string.")

    if not text.strip():
        raise ExperienceExtractionError("Resume text cannot be empty.")

    sections = extract_experience_sections(text)

    # Prefer experience-section content when available.
    # Fall back to the entire text when no heading is detected.
    source_text = "\n".join(sections) if sections else text

    job_titles = extract_job_titles(source_text)
    companies = extract_companies(source_text)
    date_ranges = extract_employment_dates(source_text)

    for item in date_ranges:
        item["duration"] = calculate_experience_duration(
            item["start_date"],
            item["end_date"],
        )

    return {
        "job_titles": job_titles,
        "companies": companies,
        "employment_dates": date_ranges,
        "experience_sections": sections,
    }
