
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
from modules.nlp.section_detector import (
    detect_sections,
    extract_section_content,
)
from modules.nlp.context_analyzer import (
    ACHIEVEMENT_PATTERN,
    ROLE_HINT_REGEX,
    _is_experience_heading_line,
    _extract_org_from_experience_heading,
    _is_bullet_line,
)
from modules.skill_extractor import extract_technical_skills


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
    rf"(?:19|20)\d{{2}}/(?:0?[1-9]|1[0-2])|"
    rf"\d{{1,2}}/\d{{4}}|"
    rf"(?:19|20)\d{{2}}"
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

    year_numeric_month = re.fullmatch(r"((?:19|20)\d{2})/(\d{1,2})", value)

    if year_numeric_month:
        year = int(year_numeric_month.group(1))
        month = int(year_numeric_month.group(2))

        if 1 <= month <= 12:
            return year, month

        return None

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


def _infer_employment_type(section_category: str, heading: str) -> str:
    """Infer employment type from section category and heading text."""
    lowered = heading.lower()
    if section_category == "internships" or "intern" in lowered:
        return "Internship"
    if "contract" in lowered or "contractor" in lowered:
        return "Contract"
    if "part-time" in lowered or "part time" in lowered:
        return "Part-time"
    if "freelance" in lowered:
        return "Freelance"
    return "Full-time"


def _extract_title_from_heading(heading: str) -> str | None:
    """Extract job title from an experience heading while preserving seniority prefixes."""
    cleaned = DATE_RANGE_REGEX.sub("", heading).strip(" |,-–—")
    parts = [
        p.strip(" ,-|–—")
        for p in re.split(r"\s*(?:\||—|–|@|\bat\b)\s*", cleaned, flags=re.IGNORECASE)
        if p.strip(" ,-|–—")
    ]
    for part in parts:
        if extract_job_titles(part):
            return part

    if parts:
        return parts[0]

    titles = extract_job_titles(heading)
    return titles[0] if titles else None


def _has_role_hint(line: str) -> bool:
    """Return True if line contains a dictionary job title or general role noun."""
    return bool(extract_job_titles(line) or ROLE_HINT_REGEX.search(line))


def _is_org_only_heading(line: str) -> bool:
    """Return True if a heading line looks like an organization name without a role."""
    cleaned = DATE_RANGE_REGEX.sub("", line).strip(" |,-–—")
    if not cleaned or _has_role_hint(cleaned):
        return False
    if re.search(r"\s(?:\||@|—|–|at)\s", cleaned, re.IGNORECASE):
        return False
    return True


def _parse_experience_section_entries(section_text: str, section_category: str) -> list[dict]:
    """Parse an experience or internship section into distinct structured entries."""
    entries = []
    current_entry = None
    shared_organization: str | None = None

    def _finalize(entry):
        if not entry:
            return None
        # Skip phantom entries that have neither dates nor bullets nor organization.
        if (
            entry["organization"] is None
            and entry["start_date"] is None
            and not entry["responsibilities"]
            and not entry["achievements"]
            and _is_org_only_heading(entry["raw_heading"])
        ):
            return None
        combined_text = "\n".join(
            [entry["raw_heading"]]
            + entry["responsibilities"]
            + entry["achievements"]
        )
        try:
            tech_dict = extract_technical_skills(combined_text)
            technologies = sorted(
                {skill for skills in tech_dict.values() for skill in skills},
                key=str.lower,
            )
        except Exception:
            technologies = []

        duration = (
            calculate_experience_duration(entry["start_date"], entry["end_date"])
            if entry["start_date"] and entry["end_date"]
            else None
        )

        return {
            "job_title": entry["job_title"],
            "organization": entry["organization"],
            "employment_type": entry["employment_type"],
            "start_date": entry["start_date"],
            "end_date": entry["end_date"],
            "is_current": entry["is_current"],
            "duration": duration,
            "responsibilities": entry["responsibilities"],
            "achievements": entry["achievements"],
            "technologies": technologies,
        }

    for raw_line in section_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        is_bullet = _is_bullet_line(line)
        date_matches = extract_employment_dates(line)
        is_date_only = bool(date_matches) and len(DATE_RANGE_REGEX.sub("", line).strip(" |,-–—")) == 0

        # Handle shared-company promotion header:
        # Line 1 was org-only (e.g. "TechNova Systems"), Line 2 is a role title.
        if (
            current_entry is not None
            and not is_bullet
            and not is_date_only
            and current_entry["organization"] is None
            and current_entry["start_date"] is None
            and not current_entry["responsibilities"]
            and not current_entry["achievements"]
            and _is_org_only_heading(current_entry["raw_heading"])
            and _has_role_hint(line)
        ):
            shared_organization = DATE_RANGE_REGEX.sub("", current_entry["raw_heading"]).strip(" |,-–—")
            date_info = date_matches[0] if date_matches else None
            current_entry["raw_heading"] = f"{shared_organization} | {line}"
            current_entry["job_title"] = _extract_title_from_heading(line)
            current_entry["organization"] = shared_organization
            current_entry["employment_type"] = _infer_employment_type(section_category, line)
            if date_info:
                current_entry["start_date"] = date_info["start_date"]
                current_entry["end_date"] = date_info["end_date"]
                current_entry["is_current"] = date_info["is_current"]
            continue

        # Handle 2-line headings: Role on line 1, Organization (and optional date) on line 2.
        if (
            current_entry is not None
            and not is_bullet
            and not is_date_only
            and current_entry["organization"] is None
            and not current_entry["responsibilities"]
            and not current_entry["achievements"]
            and len(line) <= 80
            and not line.endswith((".", "!", "?", ";"))
            and not _has_role_hint(line)
        ):
            cleaned_org = DATE_RANGE_REGEX.sub("", line).strip(" |,-–—")
            if cleaned_org:
                current_entry["organization"] = cleaned_org
                shared_organization = cleaned_org
                current_entry["raw_heading"] = (
                    f"{current_entry['raw_heading']} | {line}".strip(" |")
                )
            if date_matches and current_entry["start_date"] is None:
                date_info = date_matches[0]
                current_entry["start_date"] = date_info["start_date"]
                current_entry["end_date"] = date_info["end_date"]
                current_entry["is_current"] = date_info["is_current"]
            continue

        if not is_bullet and not is_date_only and _is_experience_heading_line(line):
            if current_entry is not None:
                finalized = _finalize(current_entry)
                if finalized:
                    entries.append(finalized)

            date_info = date_matches[0] if date_matches else None
            org = _extract_org_from_experience_heading(line, [])
            if org:
                shared_organization = org
            elif shared_organization and _has_role_hint(line) and _is_org_only_heading(line) is False:
                # Role-only heading following a shared company header inherits shared_organization.
                if not re.search(r"\s(?:\||@|—|–|at)\s", line, re.IGNORECASE):
                    org = shared_organization

            current_entry = {
                "raw_heading": line,
                "job_title": _extract_title_from_heading(line),
                "organization": org,
                "employment_type": _infer_employment_type(section_category, line),
                "start_date": date_info["start_date"] if date_info else None,
                "end_date": date_info["end_date"] if date_info else None,
                "is_current": date_info["is_current"] if date_info else False,
                "responsibilities": [],
                "achievements": [],
            }
            continue

        # Handle date line immediately following a heading.
        if current_entry is not None and is_date_only and current_entry["start_date"] is None:
            date_info = date_matches[0]
            current_entry["start_date"] = date_info["start_date"]
            current_entry["end_date"] = date_info["end_date"]
            current_entry["is_current"] = date_info["is_current"]
            saw_blank = False
            continue

        # Handle bullet or description line.
        if current_entry is None:
            # Start an implicit entry if bullets appear without a clear heading.
            current_entry = {
                "raw_heading": "",
                "job_title": _extract_title_from_heading(line) if not is_bullet else None,
                "organization": None,
                "employment_type": "Internship" if section_category == "internships" else "Full-time",
                "start_date": date_matches[0]["start_date"] if date_matches else None,
                "end_date": date_matches[0]["end_date"] if date_matches else None,
                "is_current": date_matches[0]["is_current"] if date_matches else False,
                "responsibilities": [],
                "achievements": [],
            }
            if is_bullet:
                cleaned_bullet = re.sub(r"^[•●▪◦‣*+\-]\s*", "", line).strip()
                if ACHIEVEMENT_PATTERN.search(cleaned_bullet):
                    current_entry["achievements"].append(cleaned_bullet)
                else:
                    current_entry["responsibilities"].append(cleaned_bullet)
        else:
            cleaned_bullet = re.sub(r"^[•●▪◦‣*+\-]\s*", "", line).strip()
            if cleaned_bullet:
                if ACHIEVEMENT_PATTERN.search(cleaned_bullet):
                    current_entry["achievements"].append(cleaned_bullet)
                else:
                    current_entry["responsibilities"].append(cleaned_bullet)

        saw_blank = False

    if current_entry is not None:
        finalized = _finalize(current_entry)
        if finalized:
            entries.append(finalized)

    return entries


def extract_work_experience(text):
    """
    Extract a combined work experience summary.

    Returns job titles, companies, employment date ranges,
    experience sections, and structured experience entries.
    """

    if not isinstance(text, str):
        raise ExperienceExtractionError("Input must be a string.")

    if not text.strip():
        raise ExperienceExtractionError("Resume text cannot be empty.")

    sections = extract_experience_sections(text)

    # Also use section_detector for broader heading coverage and internships.
    structured_entries = []
    detected_exp_texts = []
    try:
        detected = detect_sections(text)
        for cat in ("experience", "internships"):
            for content in extract_section_content(detected, cat):
                detected_exp_texts.append(content)
                structured_entries.extend(
                    _parse_experience_section_entries(content, cat)
                )
    except Exception:
        pass

    # Prefer experience-section content when available.
    # Fall back to the entire text only when no resume sections are detected at all.
    has_any_sections = False
    try:
        has_any_sections = bool(detect_sections(text))
    except Exception:
        pass

    if sections:
        source_text = "\n".join(sections)
    elif detected_exp_texts:
        source_text = "\n".join(detected_exp_texts)
    elif has_any_sections:
        source_text = ""
    else:
        source_text = text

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
        "experience_sections": sections if sections else detected_exp_texts,
        "entries": structured_entries,
    }
