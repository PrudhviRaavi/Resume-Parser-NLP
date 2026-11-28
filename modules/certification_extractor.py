
import re

from data.certification_dictionary import (
    CERTIFICATION_SECTION_HEADINGS,
    ACHIEVEMENT_SECTION_HEADINGS,
    NON_CERTIFICATION_SECTION_HEADINGS,
    NON_ACHIEVEMENT_SECTION_HEADINGS,
    ISSUER_KEYWORDS,
    CERTIFICATION_TITLE_EXCLUSIONS,
    ACHIEVEMENT_TITLE_EXCLUSIONS,
)


class CertificationExtractionError(Exception):
    """Custom exception for certification extraction errors."""
    pass


URL_PATTERN = re.compile(
    r"(?:https?://|www\.)[^\s<>\]\[()]+",
    re.IGNORECASE,
)

DATE_PATTERN = re.compile(
    r"\b(?:"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
    r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|"
    r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\.?\s+\d{4}"
    r"|"
    r"\d{1,2}[/-]\d{4}"
    r"|"
    r"\d{4}"
    r")\b",
    re.IGNORECASE,
)


def _validate_text(text):
    """Validate the input text."""
    if not isinstance(text, str):
        raise CertificationExtractionError(
            "Input must be a string."
        )

    if not text.strip():
        raise CertificationExtractionError(
            "Input text cannot be empty."
        )


def _normalize_heading(text):
    """Normalize section headings for comparison."""
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    return re.sub(r"\s+", " ", text)


def _is_heading(line, headings):
    """Check whether a line matches a known heading."""
    normalized = _normalize_heading(line)

    normalized_headings = {
        _normalize_heading(heading)
        for heading in headings
    }

    return normalized in normalized_headings


def _extract_named_sections(text, target_headings, stop_headings):
    """Extract sections matching the supplied headings."""
    _validate_text(text)

    lines = text.splitlines()

    sections = []
    current_lines = []
    inside_section = False

    for line in lines:
        cleaned_line = line.strip()

        if _is_heading(cleaned_line, target_headings):
            if inside_section and current_lines:
                sections.append(
                    "\n".join(current_lines).strip()
                )

            current_lines = []
            inside_section = True
            continue

        if inside_section:
            if _is_heading(cleaned_line, stop_headings):
                if current_lines:
                    sections.append(
                        "\n".join(current_lines).strip()
                    )

                current_lines = []
                inside_section = False
                continue

            current_lines.append(line)

    if inside_section and current_lines:
        sections.append(
            "\n".join(current_lines).strip()
        )

    return [
        section
        for section in sections
        if section
    ]


def extract_certification_sections(text):
    """Extract certification sections from resume text."""
    return _extract_named_sections(
        text,
        CERTIFICATION_SECTION_HEADINGS,
        NON_CERTIFICATION_SECTION_HEADINGS
        + ACHIEVEMENT_SECTION_HEADINGS,
    )


def extract_achievement_sections(text):
    """Extract achievement sections from resume text."""
    return _extract_named_sections(
        text,
        ACHIEVEMENT_SECTION_HEADINGS,
        NON_ACHIEVEMENT_SECTION_HEADINGS,
    )


def _split_paragraphs(text):
    """Split section content into non-empty paragraphs."""
    return [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", text)
        if paragraph.strip()
    ]


def _clean_entry_title(line):
    """Clean a certification or achievement title."""
    line = line.strip()

    line = re.sub(
        r"^[\-\*\•\▪\●\d\.\)\s]+",
        "",
        line,
    )

    line = re.sub(
        r"^(certification|certificate|achievement|award)\s*:\s*",
        "",
        line,
        flags=re.IGNORECASE,
    )

    return line.strip(" :-|")


def _is_valid_title(line, exclusions):
    """Check whether a line can be an entry title."""
    title = _clean_entry_title(line)

    if not title:
        return False

    if len(title) > 150:
        return False

    if title.endswith((".", "!", "?", ";")):
        return False

    if _is_heading(title, exclusions):
        return False

    if re.match(
        r"^(https?://|www\.)",
        title,
        re.IGNORECASE,
    ):
        return False

    return True


def extract_certification_names(text):
    """Extract certification titles."""
    _validate_text(text)

    sections = extract_certification_sections(text)

    names = []

    for section in sections:
        for paragraph in _split_paragraphs(section):
            lines = [
                line.strip()
                for line in paragraph.splitlines()
                if line.strip()
            ]

            if not lines:
                continue

            title = _clean_entry_title(lines[0])

            if _is_valid_title(
                title,
                CERTIFICATION_TITLE_EXCLUSIONS,
            ):
                if title not in names:
                    names.append(title)

    return names


def extract_issuing_organizations(text):
    """Extract certification issuing organizations."""
    _validate_text(text)

    sections = extract_certification_sections(text)

    organizations = []

    issuer_pattern = re.compile(
        r"^(?:issued by|offered by|provided by|certified by|"
        r"issuer|issuing organization|issuing organisation|"
        r"provider|organization|organisation)"
        r"\s*[:\-]\s*(.+)$",
        re.IGNORECASE,
    )

    for section in sections:
        for paragraph in _split_paragraphs(section):
            for line in paragraph.splitlines():
                cleaned = line.strip()

                match = issuer_pattern.match(cleaned)

                if match:
                    organization = match.group(1).strip()

                    if organization and organization not in organizations:
                        organizations.append(organization)

    return organizations


def extract_certification_dates(text):
    """Extract dates mentioned in certification sections."""
    _validate_text(text)

    sections = extract_certification_sections(text)

    dates = []

    for section in sections:
        for match in DATE_PATTERN.finditer(section):
            date_value = match.group(0).strip()

            if date_value not in dates:
                dates.append(date_value)

    return dates


def extract_certification_links(text):
    """Extract links from certification sections."""
    _validate_text(text)

    sections = extract_certification_sections(text)

    links = []
    seen_links = set()

    for section in sections:
        for match in URL_PATTERN.finditer(section):
            url = match.group(0).rstrip(".,;:")

            if url not in seen_links:
                seen_links.add(url)

                links.append({
                    "url": url,
                    "type": "Certificate Link",
                })

    return links


def extract_achievement_titles(text):
    """Extract achievement and award titles."""
    _validate_text(text)

    sections = extract_achievement_sections(text)

    titles = []

    for section in sections:
        for paragraph in _split_paragraphs(section):
            lines = [
                line.strip()
                for line in paragraph.splitlines()
                if line.strip()
            ]

            if not lines:
                continue

            title = _clean_entry_title(lines[0])

            if _is_valid_title(
                title,
                ACHIEVEMENT_TITLE_EXCLUSIONS,
            ):
                if title not in titles:
                    titles.append(title)

    return titles


def extract_achievement_descriptions(text):
    """Extract descriptions associated with achievements."""
    _validate_text(text)

    sections = extract_achievement_sections(text)

    descriptions = []

    for section in sections:
        for paragraph in _split_paragraphs(section):
            lines = [
                line.strip()
                for line in paragraph.splitlines()
                if line.strip()
            ]

            if len(lines) < 2:
                continue

            if not _is_valid_title(
                lines[0],
                ACHIEVEMENT_TITLE_EXCLUSIONS,
            ):
                continue

            description = " ".join(lines[1:])

            description = re.sub(
                r"\s+",
                " ",
                description,
            ).strip()

            if description:
                descriptions.append(description)

    return descriptions


def extract_certification_information(text):
    """Extract all certification and achievement information."""
    _validate_text(text)

    return {
        "certification_names": extract_certification_names(text),
        "issuing_organizations": extract_issuing_organizations(text),
        "certification_dates": extract_certification_dates(text),
        "certification_links": extract_certification_links(text),
        "achievement_titles": extract_achievement_titles(text),
        "achievement_descriptions": extract_achievement_descriptions(text),
        "certification_sections": extract_certification_sections(text),
        "achievement_sections": extract_achievement_sections(text),
    }
