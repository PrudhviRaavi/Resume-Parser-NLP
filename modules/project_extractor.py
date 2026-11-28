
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
    return normalized in {
        _normalize_heading(heading) for heading in headings
    }


def extract_project_sections(text):
    """
    Extract the Projects section from resume text.

    Returns a list of detected project section contents.
    """
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    lines = text.splitlines()
    sections = []
    current_section = []
    inside_project_section = False

    for line in lines:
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

    line = re.sub(r"^[\-\*\•\▪\●\d\.\)\s]+", "", line)

    line = re.sub(
        r"^(project name|project)\s*:\s*",
        "",
        line,
        flags=re.IGNORECASE,
    )

    line = re.split(
        r"\s+\|\s+|\s+—\s+|\s+–\s+",
        line,
        maxsplit=1,
    )[0]

    return line.strip(" :-|")


def _is_project_title_candidate(line):
    """Determine whether a line could represent a project title."""
    cleaned = _clean_project_title(line)

    if not cleaned:
        return False

    normalized = _normalize_heading(cleaned)

    if normalized in {
        _normalize_heading(item)
        for item in PROJECT_TITLE_EXCLUSIONS
    }:
        return False

    if len(cleaned) > 100:
        return False

    if cleaned.endswith((".", "!", "?", ";")):
        return False

    if re.match(r"^(https?://|www\.)", cleaned, re.IGNORECASE):
        return False

    if re.match(
        r"^(technologies|tech stack|tools used|description)\s*:",
        cleaned,
        re.IGNORECASE,
    ):
        return False

    return True


def extract_project_names(text):
    """
    Extract possible project names from project text.

    Uses paragraph boundaries and title-line heuristics.
    """
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    project_text = _get_project_text(text)

    paragraphs = re.split(r"\n\s*\n", project_text)

    project_names = []

    for paragraph in paragraphs:
        lines = [
            line.strip()
            for line in paragraph.splitlines()
            if line.strip()
        ]

        if not lines:
            continue

        first_line = lines[0]

        if _is_project_title_candidate(first_line):
            title = _clean_project_title(first_line)

            if title and title not in project_names:
                project_names.append(title)

    return project_names


def extract_project_descriptions(text):
    """
    Extract project description paragraphs.

    The first line of each detected project paragraph is treated as
    the project title; remaining lines form its description.
    """
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    project_text = _get_project_text(text)
    paragraphs = re.split(r"\n\s*\n", project_text)

    descriptions = []

    for paragraph in paragraphs:
        lines = [
            line.strip()
            for line in paragraph.splitlines()
            if line.strip()
        ]

        if len(lines) < 2:
            continue

        if not _is_project_title_candidate(lines[0]):
            continue

        description_lines = lines[1:]

        description = " ".join(description_lines)

        description = re.sub(
            r"\s+",
            " ",
            description,
        ).strip()

        if description:
            descriptions.append(description)

    return descriptions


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
    """
    Extract technologies mentioned in project-related text
    using the existing technical skills extractor.
    """
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    project_text = _get_project_text(text)

    skill_results = extract_technical_skills(project_text)
    technologies = _flatten_skill_results(skill_results)

    return sorted(set(technologies), key=str.lower)


def extract_project_links(text):
    """
    Extract GitHub, GitLab, Bitbucket and live project links.
    """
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
    """
    Extract all available project information from resume text.
    """
    if not isinstance(text, str):
        raise ProjectExtractionError("Input must be a string.")

    if not text.strip():
        raise ProjectExtractionError("Input text cannot be empty.")

    project_text = _get_project_text(text)

    project_names = extract_project_names(project_text)
    descriptions = extract_project_descriptions(project_text)
    technologies = extract_project_technologies(project_text)
    links = extract_project_links(project_text)

    return {
        "project_names": project_names,
        "project_descriptions": descriptions,
        "technologies": technologies,
        "project_links": links,
        "project_sections": extract_project_sections(text),
    }
