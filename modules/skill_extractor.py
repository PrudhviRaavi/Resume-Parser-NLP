
"""
Technical skills extraction module.

Identifies technical skills in resume text using a curated
dictionary and case-insensitive regular-expression matching.
"""

import re
from collections import defaultdict

from data.skills_dictionary import SKILLS_DICTIONARY


class SkillExtractionError(Exception):
    """Raised when technical skill extraction fails."""


def _build_skill_patterns():
    """
    Build regex patterns for all skills and their aliases.

    Alphanumeric lookarounds prevent partial matches inside
    unrelated words while supporting symbols in names such as
    C++, C#, .NET and CI/CD.
    """

    patterns = []

    for category, skills in SKILLS_DICTIONARY.items():
        for standard_name, aliases in skills.items():

            all_names = {
                name.strip().lower(): name.strip()
                for name in [standard_name] + aliases
            }

            for alias in all_names.values():
                alias = alias.strip()

                if not alias:
                    continue

                pattern = re.compile(
                    r"(?<![A-Za-z0-9])"
                    + re.escape(alias)
                    + r"(?![A-Za-z0-9])",
                    re.IGNORECASE,
                )

                patterns.append({
                    "category": category,
                    "skill": standard_name,
                    "alias": alias,
                    "pattern": pattern,
                })

    return patterns


SKILL_PATTERNS = _build_skill_patterns()

# Pattern to identify URLs and email addresses so words inside them
# (e.g. github.com/user/react-app) do not produce false-positive skills.
URL_OR_EMAIL_PATTERN = re.compile(
    r"(?:https?://\S+|www\.\S+|"
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|"
    r"\b(?:github\.com|gitlab\.com|linkedin\.com|bitbucket\.org|"
    r"vercel\.app|netlify\.app|herokuapp\.com|onrender\.com)/\S+)",
    re.IGNORECASE,
)


def find_ignored_spans(text: str):
    """Return character spans of URLs and email addresses in text."""
    return [match.span() for match in URL_OR_EMAIL_PATTERN.finditer(text)]


def extract_technical_skills(text):
    """
    Extract unique technical skills from resume text.

    Args:
        text (str): Original or cleaned resume text.

    Returns:
        dict: Categories containing lists of unique skills.
    """

    if not isinstance(text, str):
        raise SkillExtractionError("Input must be a string.")

    if not text.strip():
        raise SkillExtractionError("Resume text cannot be empty.")

    extracted = defaultdict(set)
    matches = []
    ignored_spans = find_ignored_spans(text)

    # Find all dictionary matches outside URLs and email addresses.
    for item in SKILL_PATTERNS:
        for match in item["pattern"].finditer(text):
            inside_ignored = any(
                match.start() < span_end and match.end() > span_start
                for span_start, span_end in ignored_spans
            )
            if inside_ignored:
                continue

            matches.append({
                "start": match.start(),
                "end": match.end(),
                "category": item["category"],
                "skill": item["skill"],
            })

    # Prefer longer matches when two skills overlap.
    matches.sort(
        key=lambda item: (
            item["start"],
            -(item["end"] - item["start"]),
        )
    )

    accepted_matches = []
    last_end = -1

    for match in matches:
        if match["start"] >= last_end:
            accepted_matches.append(match)
            last_end = match["end"]

            extracted[match["category"]].add(match["skill"])

    # Return categories in dictionary order.
    result = {}

    for category in SKILLS_DICTIONARY:
        skills = extracted.get(category, set())

        if skills:
            result[category] = sorted(
                skills,
                key=str.lower,
            )

    return result


def get_skill_statistics(skills):
    """
    Calculate summary statistics from extracted skills.

    Args:
        skills (dict): Output of extract_technical_skills().

    Returns:
        dict: Skill count, category count and category breakdown.
    """

    if not isinstance(skills, dict):
        raise SkillExtractionError(
            "Skills must be provided as a dictionary."
        )

    category_counts = {
        category: len(skill_list)
        for category, skill_list in skills.items()
    }

    total_skills = sum(category_counts.values())

    return {
        "total_unique_skills": total_skills,
        "total_categories": len(skills),
        "category_counts": category_counts,
    }
