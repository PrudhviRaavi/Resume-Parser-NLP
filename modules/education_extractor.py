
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
from modules.nlp.section_detector import (
    detect_sections,
    extract_section_content,
)


class EducationExtractionError(Exception):
    """Raised when education information extraction fails."""


def _get_education_source_text(text: str) -> str:
    """Return detected education section content, or full text only if no sections exist."""
    try:
        sections = detect_sections(text)
        edu_sections = extract_section_content(sections, "education")
        if edu_sections:
            return "\n\n".join(edu_sections)
        if sections:
            # Other sections exist, so this resume genuinely has no Education section.
            return ""
    except Exception:
        pass
    return text


def _extract_field_of_study(line: str) -> str | None:
    """Extract field of study from a degree line if clearly stated."""
    stripped = line.strip()

    # Prefer explicit "in <Specialization>" so "Bachelor of Technology in Computer Science"
    # extracts "Computer Science" rather than "Technology in Computer Science".
    in_match = re.search(
        r"\bin\s+([^\W\d_][^\n|]{1,80})$",
        stripped,
        re.IGNORECASE,
    )
    if in_match:
        candidate = re.split(r"\s*(?:\||,|\d{4})", in_match.group(1))[0].strip(" .,-|")
        lowered = candidate.lower()
        if candidate and not any(kw in lowered for kw in INSTITUTION_KEYWORDS):
            return candidate

    # Fallback to "of <Field>" only when not part of a generic degree title word.
    degree_title_words = {
        "technology", "science", "engineering", "arts", "commerce",
        "computer applications", "business administration", "philosophy",
    }
    of_match = re.search(
        r"\bof\s+([^\W\d_][^\n|]{1,80})$",
        stripped,
        re.IGNORECASE,
    )
    if of_match:
        candidate = re.split(r"\s*(?:\||,|\d{4})", of_match.group(1))[0].strip(" .,-|")
        lowered = candidate.lower()
        if (
            candidate
            and lowered not in degree_title_words
            and not any(kw in lowered for kw in INSTITUTION_KEYWORDS)
        ):
            return candidate

    # e.g. "B.Tech (Computer Science)"
    paren = re.search(r"\(([^\W\d_][^()]{1,50})\)", stripped)
    if paren:
        candidate = paren.group(1).strip()
        if candidate and not any(kw in candidate.lower() for kw in INSTITUTION_KEYWORDS):
            return candidate

    return None


def extract_degrees(text):
    """Identify standardized degree names in resume text."""

    if not isinstance(text, str):
        raise EducationExtractionError("Input must be a string.")

    from modules.skill_extractor import find_ignored_spans

    ignored_spans = find_ignored_spans(text)
    degrees_found = set()

    for standard_name, aliases in DEGREE_DICTIONARY.items():
        for alias in aliases:
            flags = 0 if len(alias) <= 2 else re.IGNORECASE
            pattern = re.compile(
                r"(?<![A-Za-z0-9])"
                + re.escape(alias)
                + r"(?![A-Za-z0-9])",
                flags,
            )

            for match in pattern.finditer(text):
                if any(
                    match.start() < end and match.end() > start
                    for start, end in ignored_spans
                ):
                    continue
                degrees_found.add(standard_name)
                break

    return sorted(degrees_found)


_INSTITUTION_ABBREV_RE = re.compile(
    r"\b(?:IIT|NIT|IIIT|BITS|MIT|ETH|DTU|NSUT|IIITD)\b"
)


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
        ) or _INSTITUTION_ABBREV_RE.search(cleaned_line):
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

    education_text = _get_education_source_text(text)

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

    source_text = _get_education_source_text(text)

    degrees = extract_degrees(source_text)
    institutions = extract_institutions(source_text)
    years = extract_academic_years(text)
    scores = extract_academic_scores(source_text)

    education_entries = []

    for line in source_text.splitlines():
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

    # Build structured education entry objects grouped by degree/blank lines.
    structured_entries = []
    current_lines: list[str] = []

    def _finalize_edu_entry(entry_lines: list[str]):
        if not entry_lines:
            return None
        block = "\n".join(entry_lines)
        entry_degrees = extract_degrees(block)
        entry_insts = extract_institutions(block)
        entry_years = extract_academic_years(block)
        entry_scores = extract_academic_scores(block)

        field_of_study = None
        for ln in entry_lines:
            if extract_degrees(ln):
                field_of_study = _extract_field_of_study(ln)
                if field_of_study:
                    break

        institution_name = None
        if entry_insts:
            # Strip trailing "| 2022 - 2026" or dates from institution line
            institution_name = re.split(
                r"\s*\|\s*(?:19|20)\d{2}|\s*\|\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)",
                entry_insts[0],
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0].strip(" |,-")
        elif entry_degrees:
            # Context-based fallback: inside a degree entry, a non-degree, non-score,
            # non-bullet line paired with academic years (e.g. "ETH Zürich | 2020 - 2022")
            # is likely the institution name.
            for ln in entry_lines:
                if extract_degrees(ln) or extract_academic_scores(ln):
                    continue
                if re.match(r"^[•●▪◦‣*\-]", ln):
                    continue
                cleaned_cand = re.split(
                    r"\s*\|\s*(?:19|20)\d{2}|\s*\|\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)",
                    ln,
                    maxsplit=1,
                    flags=re.IGNORECASE,
                )[0].strip(" |,-")
                if (
                    cleaned_cand
                    and not re.fullmatch(r"[\d\s\-–—]+", cleaned_cand)
                    and 1 <= len(cleaned_cand.split()) <= 8
                ):
                    institution_name = cleaned_cand
                    break

        start_year = None
        end_year = None
        if entry_years:
            parts = entry_years[0].split("-")
            start_year = parts[0]
            end_year = parts[1] if len(parts) > 1 else None

        score_info = entry_scores[0] if entry_scores else None

        return {
            "degree": entry_degrees[0] if entry_degrees else None,
            "field_of_study": field_of_study,
            "institution": institution_name,
            "start_year": start_year,
            "end_year": end_year,
            "graduation_year": end_year or start_year,
            "score": score_info["value"] if score_info else None,
            "score_type": score_info["type"] if score_info else None,
            "details": entry_lines,
        }

    for raw_line in source_text.splitlines():
        cleaned = re.sub(r"\s+", " ", raw_line).strip()
        if not cleaned:
            if current_lines:
                entry = _finalize_edu_entry(current_lines)
                if entry and any([entry["degree"], entry["institution"], entry["score"], entry["start_year"]]):
                    structured_entries.append(entry)
                current_lines = []
            continue

        # Start a new entry if a new degree appears and current_lines already has a degree
        if current_lines and extract_degrees(cleaned) and extract_degrees("\n".join(current_lines)):
            entry = _finalize_edu_entry(current_lines)
            if entry and any([entry["degree"], entry["institution"], entry["score"], entry["start_year"]]):
                structured_entries.append(entry)
            current_lines = [cleaned]
        else:
            current_lines.append(cleaned)

    if current_lines:
        entry = _finalize_edu_entry(current_lines)
        if entry and any([entry["degree"], entry["institution"], entry["score"], entry["start_year"]]):
            structured_entries.append(entry)

    return {
        "degrees": degrees,
        "institutions": institutions,
        "academic_years": years,
        "academic_scores": scores,
        "education_entries": list(dict.fromkeys(education_entries)),
        "entries": structured_entries,
    }
