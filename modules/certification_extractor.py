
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
    result = _extract_named_sections(
        text,
        CERTIFICATION_SECTION_HEADINGS,
        NON_CERTIFICATION_SECTION_HEADINGS
        + ACHIEVEMENT_SECTION_HEADINGS,
    )
    if result:
        return result

    try:
        from modules.nlp.section_detector import (
            detect_sections,
            extract_section_content,
        )
        detected = detect_sections(text)
        return [
            s for s in extract_section_content(detected, "certifications") if s.strip()
        ]
    except Exception:
        return []


def extract_achievement_sections(text):
    """Extract achievement sections from resume text."""
    result = _extract_named_sections(
        text,
        ACHIEVEMENT_SECTION_HEADINGS,
        NON_ACHIEVEMENT_SECTION_HEADINGS,
    )
    if result:
        return result

    try:
        from modules.nlp.section_detector import (
            detect_sections,
            extract_section_content,
        )
        detected = detect_sections(text)
        return [
            s for s in extract_section_content(detected, "achievements") if s.strip()
        ]
    except Exception:
        return []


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


_BULLET_LINE_RE = re.compile(r"^[•●▪◦‣*+\-\d.)]+\s+")


def _split_cert_blocks(lines):
    """Split paragraph lines into individual certification blocks."""
    if not lines:
        return []
    if len(lines) > 1 and all(
        "|" in ln or DATE_PATTERN.search(ln) or _BULLET_LINE_RE.match(ln)
        for ln in lines
    ):
        return [[ln] for ln in lines]

    blocks = []
    current = []
    for ln in lines:
        if _BULLET_LINE_RE.match(ln) and current:
            blocks.append(current)
            current = [ln]
        else:
            current.append(ln)
    if current:
        blocks.append(current)
    return blocks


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

            for block in _split_cert_blocks(lines):
                title = _clean_entry_title(block[0])
                if "|" in title:
                    title = title.split("|", 1)[0].strip()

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
    """Extract achievement and award titles (including bulleted sentences)."""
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

            # Merge wrapped continuation lines onto their preceding bullet line.
            bullet_re = re.compile(r"^[•●▪◦‣*+\-\d.)]+\s+")
            has_bullets = any(bullet_re.match(ln) for ln in lines)
            if has_bullets:
                merged_bullets = []
                for ln in lines:
                    if bullet_re.match(ln):
                        merged_bullets.append(ln)
                    elif merged_bullets:
                        merged_bullets[-1] = f"{merged_bullets[-1]} {ln}"
                    else:
                        merged_bullets.append(ln)
                candidate_lines = merged_bullets
            else:
                candidate_lines = [lines[0]]

            for raw_ln in candidate_lines:
                title = _clean_entry_title(raw_ln)
                if not title or len(title) > 200:
                    continue
                if _is_heading(title, ACHIEVEMENT_TITLE_EXCLUSIONS):
                    continue
                if re.match(r"^(https?://|www\.)", title, re.IGNORECASE):
                    continue
                if title not in titles:
                    titles.append(title)

    return titles


def extract_achievement_descriptions(text):
    """Extract descriptions associated with non-bulleted achievement titles."""
    _validate_text(text)

    sections = extract_achievement_sections(text)

    descriptions = []
    bullet_re = re.compile(r"^[•●▪◦‣*+\-\d.)]+\s+")

    for section in sections:
        for paragraph in _split_paragraphs(section):
            lines = [
                line.strip()
                for line in paragraph.splitlines()
                if line.strip()
            ]

            if len(lines) < 2:
                continue

            # Bulleted achievement lines (and their wrapped continuations) are
            # already extracted completely by extract_achievement_titles().
            if bullet_re.match(lines[0]):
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

            if description and description not in descriptions:
                descriptions.append(description)

    return descriptions


def _parse_certification_entries(sections):
    """Parse structured certification entries from certification sections."""
    entries = []
    issuer_label_pattern = re.compile(
        r"^(?:issued by|offered by|provided by|certified by|"
        r"issuer|issuing organization|issuing organisation|"
        r"provider|organization|organisation)\s*[:\-]\s*(.+)$",
        re.IGNORECASE,
    )
    expiry_pattern = re.compile(
        r"(?:expir(?:es|y)|valid\s+(?:until|thru|through))\s*[:\-]?\s*"
        r"((?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
        r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
        r"\.?\s+\d{4}|\d{1,2}[/-]\d{4}|\d{4})",
        re.IGNORECASE,
    )

    for section in sections:
        for paragraph in _split_paragraphs(section):
            lines = [ln.strip() for ln in paragraph.splitlines() if ln.strip()]
            if not lines:
                continue

            blocks = _split_cert_blocks(lines)

            for block in blocks:
                first_line = block[0]
                if "|" in first_line:
                    parts = [p.strip() for p in first_line.split("|") if p.strip()]
                    name = _clean_entry_title(parts[0])
                    issuer = None
                    issue_date = None
                    for part in parts[1:]:
                        if DATE_PATTERN.fullmatch(part.strip()):
                            issue_date = part.strip()
                        elif issuer is None and not URL_PATTERN.search(part):
                            issuer = part.strip()
                else:
                    name = _clean_entry_title(first_line)
                    issuer = None
                    issue_date = None

                if not _is_valid_title(name, CERTIFICATION_TITLE_EXCLUSIONS):
                    continue

                block_text = "\n".join(block)
                expiry_match = expiry_pattern.search(block_text)
                expiry_date = expiry_match.group(1).strip() if expiry_match else None

                if issuer is None:
                    for ln in block[1:]:
                        m = issuer_label_pattern.match(ln)
                        if m:
                            issuer = m.group(1).strip()
                            break

                if issue_date is None:
                    for m in DATE_PATTERN.finditer(block_text):
                        candidate = m.group(0).strip()
                        if candidate != expiry_date:
                            issue_date = candidate
                            break

                url_match = URL_PATTERN.search(block_text)
                url = url_match.group(0).rstrip(".,;:") if url_match else None

                entries.append({
                    "name": name,
                    "issuer": issuer,
                    "issue_date": issue_date,
                    "expiry_date": expiry_date,
                    "url": url,
                })

    return entries


def extract_certification_information(text):
    """Extract all certification and achievement information."""
    _validate_text(text)

    cert_sections = extract_certification_sections(text)

    return {
        "certification_names": extract_certification_names(text),
        "issuing_organizations": extract_issuing_organizations(text),
        "certification_dates": extract_certification_dates(text),
        "certification_links": extract_certification_links(text),
        "achievement_titles": extract_achievement_titles(text),
        "achievement_descriptions": extract_achievement_descriptions(text),
        "certification_sections": cert_sections,
        "achievement_sections": extract_achievement_sections(text),
        "entries": _parse_certification_entries(cert_sections),
    }
