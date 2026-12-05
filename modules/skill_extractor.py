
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

# Pattern to identify URLs, bare portfolio hosts, and email addresses so words inside them
# (e.g. github.com/user/react-app, kiran-dev.netlify.app) do not produce false-positive skills.
URL_OR_EMAIL_PATTERN = re.compile(
    r"(?:https?://\S+|www\.\S+|"
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|"
    r"\b[A-Za-z0-9-]+\.(?:github\.io|netlify\.app|vercel\.app|pages\.dev|"
    r"herokuapp\.com|onrender\.com)(?:/\S*)?|"
    r"\b(?:github\.com|gitlab\.com|linkedin\.com|bitbucket\.org|"
    r"vercel\.app|netlify\.app|herokuapp\.com|onrender\.com)/\S+)",
    re.IGNORECASE,
)

# Link labels like "GitHub: https://..." or "GitLab: ..."
LINK_LABEL_PATTERN = re.compile(
    r"^[ \t]*(?:github|gitlab|bitbucket)\s*:(?=\s*\S)",
    re.IGNORECASE | re.MULTILINE,
)

# Explicit certification issuer metadata lines
CERT_ISSUER_LINE_PATTERN = re.compile(
    r"^[ \t]*(?:issued\s+by|offered\s+by|provided\s+by|certified\s+by|"
    r"issuer|issuing\s+organi[sz]ation|provider)\s*[:\-]\s*.+$",
    re.IGNORECASE | re.MULTILINE,
)

# Ambiguous English words that are also technical skill aliases
AMBIGUOUS_WORD_ALIASES = {"go", "express", "render"}

_TECH_LIST_LINE_PREFIX = re.compile(
    r"^\s*(?:[•●▪◦‣*+\-]\s*)?(?:technical\s+skills|skills|core\s+stack|"
    r"technologies|tech\s+stack|tools|tools\s+used|stack|"
    r"programming(?:\s+languages)?|frameworks|databases|platforms)\s*:",
    re.IGNORECASE,
)
_TECH_PREPOSITION_BEFORE = re.compile(
    r"\b(?:using|with|via|on|in|and|or)\s+$",
    re.IGNORECASE,
)
_TECH_NOUN_AFTER = re.compile(
    r"^\s+(?:microservices?|services?|backend|server|apis?|frameworks?|"
    r"apps?|applications?|code|runtime|cloud|hosting|deployment|language)\b",
    re.IGNORECASE,
)


def find_ignored_spans(text: str):
    """Return character spans of URLs, email addresses, link labels, and cert issuers."""
    spans = [match.span() for match in URL_OR_EMAIL_PATTERN.finditer(text)]
    spans.extend(match.span() for match in LINK_LABEL_PATTERN.finditer(text))
    spans.extend(match.span() for match in CERT_ISSUER_LINE_PATTERN.finditer(text))

    # Also ignore middle "| <Issuer> |" metadata on pipe-delimited certification lines
    # when inside a certifications section or when trailing part is a year.
    in_cert_section = False
    offset = 0
    for raw_line in text.splitlines(keepends=True):
        stripped = raw_line.strip().lower().strip(" :#")
        if stripped in {
            "certifications", "certificates", "credentials",
            "professional certifications", "technical certifications",
            "licenses and certifications", "certifications and licenses",
        }:
            in_cert_section = True
        elif stripped in {
            "education", "experience", "work experience", "projects",
            "skills", "technical skills", "achievements", "leadership and achievements",
            "summary", "professional summary", "publications", "languages", "interests",
        }:
            in_cert_section = False
        elif in_cert_section and "|" in raw_line:
            pipe_parts = list(re.finditer(r"\|([^|\r\n]+)\|", raw_line))
            for m in pipe_parts:
                spans.append((offset + m.start(1), offset + m.end(1)))
        offset += len(raw_line)

    return spans


def _is_ambiguous_match_valid(text: str, start: int, end: int) -> bool:
    """
    Validate ambiguous English-word skill aliases (go, express, render)
    using surrounding list/technical context and spaCy POS tags.
    """
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    if line_end == -1:
        line_end = len(text)
    line = text[line_start:line_end]

    # 1. Explicit skill/tech list line (e.g. "Skills: go, express, render")
    if _TECH_LIST_LINE_PREFIX.match(line):
        return True

    before = text[max(line_start, start - 30):start]
    after = text[end:min(line_end, end + 30)]

    # 2. Punctuation list context (comma, slash, pipe) without trailing prose object
    if re.match(r"^\s*[,/|&]", after) or (
        re.search(r"[,/|&]\s*$", before)
        and re.match(r"^\s*(?:$|[,/|&.;]|\band\b|\bor\b)", after, re.IGNORECASE)
    ):
        return True

    # 3. Technical preposition + technical noun or non-verb POS
    has_tech_prep = bool(_TECH_PREPOSITION_BEFORE.search(before))
    has_tech_noun = bool(_TECH_NOUN_AFTER.match(after))
    if has_tech_noun:
        return True

    # Reject "go to ..." ordinary verb phrase immediately
    if text[start:end].lower() == "go" and re.match(r"^\s+to\b", after, re.IGNORECASE):
        return False

    # Use spaCy POS tagging on the line to distinguish ordinary verbs/adjectives
    try:
        from modules.nlp.nlp_engine import process_text
        doc = process_text(line)
        rel_start = start - line_start
        rel_end = end - line_start
        for tok in doc:
            if tok.idx == rel_start and (tok.idx + len(tok.text)) == rel_end:
                if tok.pos_ == "VERB":
                    # Allow "with express", "on render", "in go" only if preceded by
                    # strong tool prepositions (not "and go to" or "always express").
                    if re.search(r"\b(?:using|with|via|on)\s+$", before, re.IGNORECASE):
                        return True
                    return False
                if tok.pos_ == "ADJ" and not has_tech_prep:
                    return False
                return True
    except Exception:
        pass

    return has_tech_prep


def find_skill_matches(text: str):
    """
    Find non-overlapping technical skill matches with character offsets,
    filtering URLs, emails, link labels, cert issuers, and ambiguous prose.
    """
    matches = []
    ignored_spans = find_ignored_spans(text)

    for item in SKILL_PATTERNS:
        alias_lower = item["alias"].lower()
        is_ambiguous = alias_lower in AMBIGUOUS_WORD_ALIASES
        for match in item["pattern"].finditer(text):
            inside_ignored = any(
                match.start() < span_end and match.end() > span_start
                for span_start, span_end in ignored_spans
            )
            if inside_ignored:
                continue

            if is_ambiguous and not _is_ambiguous_match_valid(text, match.start(), match.end()):
                continue

            matches.append({
                "skill": item["skill"],
                "category": item["category"],
                "matched_text": match.group(),
                "start_char": match.start(),
                "end_char": match.end(),
            })

    # Deduplicate identical spans
    unique_matches = {
        (m["start_char"], m["end_char"], m["skill"], m["category"]): m
        for m in matches
    }
    matches = list(unique_matches.values())

    # Prefer longer matches when multiple skills overlap.
    matches.sort(
        key=lambda item: (
            item["start_char"],
            -(item["end_char"] - item["start_char"]),
        )
    )

    accepted = []
    last_end = -1
    for match in matches:
        if match["start_char"] >= last_end:
            accepted.append(match)
            last_end = match["end_char"]

    return accepted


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
    for match in find_skill_matches(text):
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
