
import re

from data.project_dictionary import (
    PROJECT_SECTION_HEADINGS,
    NON_PROJECT_SECTION_HEADINGS,
    PROJECT_LINK_KEYWORDS,
    PROJECT_DESCRIPTION_KEYWORDS,
    PROJECT_TITLE_EXCLUSIONS,
)

from modules.skill_extractor import extract_technical_skills


class ProjectExtractionError(Exception):
    """Custom exception for project extraction errors."""
    pass


def _normalize_heading(text):
    """Normalize a heading for comparison."""
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    return re.sub(r"\s+", " ", text)


def _is_heading(line, headings):
    """Check whether a line matches one of the supplied headings."""
    normalized = _normalize_heading(line)
    normalized_headings = {
        _normalize_heading(heading) for heading in headings
    }
    return normalized in normalized_headings


def extract_project_sections(text):
    """Extract the contents of detected Projects sections."""
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    sections = []
    current_section = []
    inside_project_section = False

    for line in text.splitlines():
        cleaned_line = line.strip()

        if _is_heading(cleaned_line, PROJECT_SECTION_HEADINGS):
            if inside_project_section and current_section:
                sections.append("\n".join(current_section).strip())

            current_section = []
            inside_project_section = True
            continue

        if inside_project_section:
            if _is_heading(cleaned_line, NON_PROJECT_SECTION_HEADINGS):
                if current_section:
                    sections.append("\n".join(current_section).strip())

                current_section = []
                inside_project_section = False
                continue

            current_section.append(line)

    if inside_project_section and current_section:
        sections.append("\n".join(current_section).strip())

    return [section for section in sections if section]


def _get_project_text(text):
    """Return detected project sections or the full text as fallback."""
    sections = extract_project_sections(text)

    if sections:
        return "\n\n".join(sections)

    return text


def _clean_project_title(line):
    """Clean a possible project title."""
    line = line.strip()

    line = re.sub(r"^[\s\d.)\-*•▪●]+", "", line)

    line = re.sub(
        r"^(project name|project)\s*:\s*",
        "",
        line,
        flags=re.IGNORECASE,
    )

    # Remove a technology-stack suffix, if present.
    line = re.split(
        r"\s+\|\s+|\s+—\s+|\s+–\s+",
        line,
        maxsplit=1,
    )[0]

    return line.strip(" :-|")


def _is_project_title_candidate(line):
    """Determine whether a line is likely to be a project title."""
    original = line.strip()

    if not original:
        return False

    # Project descriptions commonly begin with bullet characters.
    if original.startswith(("-", "*", "•", "▪", "●", "‣", "◦")):
        return False

    cleaned = _clean_project_title(original)

    if not cleaned:
        return False
        # Ignore lines containing URLs, including labeled links.
    if re.search(r"(https?://|www\.)", cleaned, re.IGNORECASE):
        return False

    normalized = _normalize_heading(cleaned)

    excluded_titles = {
        _normalize_heading(item)
        for item in PROJECT_TITLE_EXCLUSIONS
    }

    if normalized in excluded_titles:
        return False

    if len(cleaned) > 100:
        return False

    if cleaned.endswith((".", "!", "?", ";")):
        return False

    if re.match(r"^(https?://|www\.)", cleaned, re.IGNORECASE):
        return False

    # Ignore link labels and metadata lines.
    link_labels = {
        _normalize_heading(item)
        for item in PROJECT_LINK_KEYWORDS
    }

    if normalized in link_labels:
        return False

    if re.match(
        r"^(technologies|tech stack|tools used|description|"
        r"skills summary|relevant coursework)\s*:",
        cleaned,
        re.IGNORECASE,
    ):
        return False

    # Description lines usually begin with action words.
    description_starters = {
        item.lower()
        for item in PROJECT_DESCRIPTION_KEYWORDS
    }

    first_word = re.match(r"[A-Za-z]+", cleaned)

    if first_word and first_word.group(0).lower() in description_starters:
        return False

    return True


def _extract_project_entries(text):
    """Split project text into title and associated content entries."""
    lines = text.splitlines()

    title_positions = []

    for index, line in enumerate(lines):
        if _is_project_title_candidate(line):
            title_positions.append(index)

    entries = []

    for position, start in enumerate(title_positions):
        end = (
            title_positions[position + 1]
            if position + 1 < len(title_positions)
            else len(lines)
        )

        title = _clean_project_title(lines[start])

        if not title:
            continue

        content_lines = []

        for line in lines[start + 1:end]:
            cleaned = line.strip()

            if not cleaned:
                continue

            # Exclude standalone link labels and raw URLs from descriptions.
            normalized = _normalize_heading(cleaned)

            link_labels = {
                _normalize_heading(item)
                for item in PROJECT_LINK_KEYWORDS
            }

            if normalized in link_labels:
                continue

            if re.match(r"^(https?://|www\.)", cleaned, re.IGNORECASE):
                continue

            content_lines.append(cleaned)

        entries.append({
            "title": title,
            "description": " ".join(content_lines).strip(),
        })

    return entries


def extract_project_names(text):
    """Extract unique project names."""
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    project_text = _get_project_text(text)
    entries = _extract_project_entries(project_text)

    names = []

    for entry in entries:
        title = entry["title"]

        if title not in names:
            names.append(title)

    return names


def extract_project_descriptions(text):
    """Extract descriptions associated with detected project titles."""
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    project_text = _get_project_text(text)
    entries = _extract_project_entries(project_text)

    return [
        entry["description"]
        for entry in entries
        if entry["description"]
    ]


def _flatten_skill_results(skill_results):
    """Flatten the category-based skill extractor output."""
    skills = []

    if isinstance(skill_results, dict):
        for value in skill_results.values():
            if isinstance(value, list):
                skills.extend(value)
            elif isinstance(value, str):
                skills.append(value)

    elif isinstance(skill_results, list):
        skills.extend(skill_results)

    return skills


def extract_project_technologies(text):
    """Extract technologies mentioned in project-related text."""
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    project_text = _get_project_text(text)

    skill_results = extract_technical_skills(project_text)
    technologies = _flatten_skill_results(skill_results)

    return sorted(set(technologies), key=str.lower)


def extract_project_links(text):
    """Extract GitHub, GitLab, Bitbucket and live project links."""
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    project_text = _get_project_text(text)

    url_pattern = re.compile(
        r"(?:https?://|www\.)[^\s<>\]\[()]+",
        re.IGNORECASE,
    )

    links = []
    seen_urls = set()

    for match in url_pattern.finditer(project_text):
        url = match.group(0).rstrip(".,;:")

        if url in seen_urls:
            continue

        seen_urls.add(url)
        lowered_url = url.lower()

        if any(
            keyword in lowered_url
            for keyword in ["github.com", "gitlab.com", "bitbucket.org"]
        ):
            link_type = "Source Code"

        elif any(
            keyword in lowered_url
            for keyword in ["vercel.app", "netlify.app", "pages.dev"]
        ):
            link_type = "Live Demo"

        else:
            link_type = "Project Link"

        links.append({
            "url": url,
            "type": link_type,
        })

    return links


def extract_project_information(text):
    """Extract all available project information from resume text."""
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    return {
        "project_names": extract_project_names(text),
        "project_descriptions": extract_project_descriptions(text),
        "technologies": extract_project_technologies(text),
        "project_links": extract_project_links(text),
        "project_sections": extract_project_sections(text),
    }
