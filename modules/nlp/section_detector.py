
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

from data.section_dictionary import HEADING_TO_CATEGORY
from modules.nlp.nlp_engine import process_text


class SectionDetectionError(Exception):
    """Custom exception for resume section detection."""
    pass


# Common formatting prefixes found in resume headings.
HEADING_PREFIX_PATTERN = re.compile(
    r"^\s*(?:"
    r"(?:section\s+)?\d+(?:\.\d+)*[\s.)\-:]+|"
    r"[•●▪◦‣*+\-]\s*"
    r")",
    re.IGNORECASE,
)

# Formatting suffixes commonly used after headings.
HEADING_SUFFIX_PATTERN = re.compile(
    r"[\s:|—–\-]+$"
)

# Detects headings that contain too much sentence-like content.
SENTENCE_ENDING_PATTERN = re.compile(r"[.!?]$")


def normalize_heading(text: str) -> str:
    """
    Normalize a possible section heading for dictionary matching.

    Removes formatting, punctuation and excess whitespace.
    """
    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize("NFKC", text)
    text = text.strip()

    text = HEADING_PREFIX_PATTERN.sub("", text)
    text = HEADING_SUFFIX_PATTERN.sub("", text)

    text = text.lower()
    text = re.sub(r"[^\w\s&/+.-]", " ", text)
    text = re.sub(r"[_]+", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip(" .:-|")


def _is_heading_candidate(line: str) -> bool:
    """
    Check whether a line is structurally suitable as a heading.

    This is only a preliminary check. Dictionary matching is
    performed separately.
    """
    if not isinstance(line, str):
        return False

    stripped = line.strip()

    if not stripped:
        return False

    if len(stripped) > 100:
        return False

    if SENTENCE_ENDING_PATTERN.search(stripped):
        return False

    normalized = normalize_heading(stripped)

    if not normalized:
        return False

    # Avoid interpreting long paragraphs as headings.
    if len(normalized.split()) > 7:
        return False

    return True


def detect_heading(line: str) -> Optional[Dict[str, str]]:
    """
    Detect a known resume section heading.

    Returns:
        A dictionary containing the original heading and its
        standardized category, or None if no match is found.
    """
    if not _is_heading_candidate(line):
        return None

    normalized = normalize_heading(line)
    category = HEADING_TO_CATEGORY.get(normalized)

    if category is None:
        return None

    return {
        "heading": line.strip(),
        "normalized_heading": normalized,
        "category": category,
    }


def _get_line_records(text: str) -> List[Dict[str, Any]]:
    """
    Split text into lines while preserving original character positions.
    """
    records = []
    current_position = 0

    for line in text.splitlines(keepends=True):
        line_content = line.rstrip("\r\n")

        if line_content.strip():
            leading_whitespace = len(line_content) - len(
                line_content.lstrip()
            )

            trailing_whitespace = len(line_content) - len(
                line_content.rstrip()
            )

            start_char = current_position + leading_whitespace
            end_char = current_position + len(line_content) - trailing_whitespace

            records.append({
                "text": line_content.strip(),
                "start_char": start_char,
                "end_char": end_char,
            })

        current_position += len(line)

    return records


def detect_sections(text: str) -> List[Dict[str, Any]]:
    """
    Detect resume sections and extract their content.

    Section content continues until the next recognized heading.
    Original character positions refer to the input text.

    Returns:
        A list of section records containing heading, category,
        content and character positions.
    """
    if not isinstance(text, str):
        raise SectionDetectionError("Input must be a string.")

    if not text.strip():
        raise SectionDetectionError("Resume text cannot be empty.")

    try:
        # Run the shared NLP pipeline to validate/process the input.
        # The line-based detector retains exact source positions.
        doc = process_text(text)

        lines = _get_line_records(text)
        detected_headings = []

        for line in lines:
            heading_info = detect_heading(line["text"])

            if heading_info:
                detected_headings.append({
                    **heading_info,
                    "start_char": line["start_char"],
                    "end_char": line["end_char"],
                })

        sections = []

        for index, heading in enumerate(detected_headings):
            content_start = heading["end_char"]

            if index + 1 < len(detected_headings):
                content_end = detected_headings[index + 1]["start_char"]
            else:
                content_end = len(text)

            content = text[content_start:content_end].strip()

            sections.append({
                "heading": heading["heading"],
                "normalized_heading": heading["normalized_heading"],
                "category": heading["category"],
                "content": content,
                "start_char": heading["start_char"],
                "end_char": heading["end_char"],
                "content_start_char": content_start,
                "content_end_char": content_end,
            })

        return sections

    except SectionDetectionError:
        raise

    except Exception as error:
        raise SectionDetectionError(
            f"Unable to detect resume sections: {error}"
        ) from error


def group_sections_by_category(
    sections: List[Dict[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Group detected sections by their standardized category.

    Multiple sections with the same category are preserved.
    """
    grouped = {}

    for section in sections:
        category = section["category"]

        if category not in grouped:
            grouped[category] = []

        grouped[category].append(section)

    return grouped


def extract_section_content(
    sections: List[Dict[str, Any]],
    category: str
) -> List[str]:
    """
    Return the content of all sections matching a category.
    """
    return [
        section["content"]
        for section in sections
        if section["category"] == category
    ]
