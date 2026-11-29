
import re
from typing import Optional


# =========================================================
# 1. EMAIL EXTRACTION
# =========================================================

def extract_email(text: str) -> Optional[str]:
    """Extract the first valid-looking email address."""

    pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"

    matches = re.findall(pattern, text)

    return matches[0] if matches else None


# =========================================================
# 2. PHONE NUMBER EXTRACTION
# =========================================================


def extract_phone(text: str) -> Optional[str]:
    """Extract Indian or international phone numbers."""

    if not isinstance(text, str):
        return None

    pattern = (
        r"(?<!\d)"
        r"(?:\+\d{1,3}[\s.-]?)?"
        r"(?:\(?\d{2,5}\)?[\s.-]?)?"
        r"(?:\d[\s.-]?){5,10}"
        r"(?!\d)"
    )

    for match in re.finditer(pattern, text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)

        if 10 <= len(digits) <= 13:
            return candidate

    return None


# =========================================================
# 3. LINKEDIN PROFILE EXTRACTION
# =========================================================

def extract_linkedin(text: str) -> Optional[str]:
    """Extract a LinkedIn profile URL."""

    if not isinstance(text, str):
        return None

    pattern = (
        r"(?:https?://)?(?:www\.)?"
        r"linkedin\.com/"
        r"(?:in/)?"
        r"[A-Za-z0-9_.-]+/?"
    )

    match = re.search(pattern, text, re.IGNORECASE)

    return match.group(0).rstrip(".,;:") if match else None

# =========================================================
# 4. GITHUB PROFILE EXTRACTION
# =========================================================

def extract_github(text: str) -> Optional[str]:
    """Extract a GitHub profile URL."""

    if not isinstance(text, str):
        return None

    pattern = (
        r"(?:https?://)?(?:www\.)?"
        r"github\.com/[A-Za-z0-9_-]+/?"
    )

    match = re.search(pattern, text, re.IGNORECASE)

    if match:
        return match.group(0).rstrip(".,;:")

    return None


# =========================================================
# 5. PORTFOLIO & LOCATION EXTRACTION
# =========================================================

NON_PORTFOLIO_DOMAINS = (
    "linkedin.com",
    "github.com",
    "coursera.org",
    "udemy.com",
    "edx.org",
    "credly.com",
    "amazonaws.com",
    "google.com",
)


def _extract_header_lines(text: str, max_lines: int = 12) -> list[str]:
    """Return top header lines before the first non-personal-info section heading."""
    try:
        from data.section_dictionary import HEADING_TO_CATEGORY
        from modules.nlp.section_detector import normalize_heading
    except Exception:
        HEADING_TO_CATEGORY = {}
        normalize_heading = lambda s: s.strip().lower()

    header_lines = []
    for raw_ln in text.splitlines():
        stripped = raw_ln.strip()
        if not stripped:
            continue
        if re.fullmatch(r"-+\s*Page\s+\d+\s*-+", stripped, re.IGNORECASE):
            continue
        cat = HEADING_TO_CATEGORY.get(normalize_heading(stripped))
        if cat and cat != "personal_info":
            break
        header_lines.append(stripped)
        if len(header_lines) >= max_lines:
            break
    return header_lines


def extract_portfolio(text: str) -> Optional[str]:
    """Extract a personal website or portfolio URL if present."""
    if not isinstance(text, str) or not text.strip():
        return None

    header_lines = _extract_header_lines(text, max_lines=15)
    header_text = "\n".join(header_lines)

    # 1. Explicitly labeled portfolio / website URL in header (with or without scheme).
    labeled = re.search(
        r"(?:portfolio|website|personal\s+site|blog)\s*[:\-]\s*"
        r"((?:https?://|www\.)[^\s<>\]\[(),;]+|[a-z0-9][a-z0-9.-]*\.[a-z]{2,}(?:/[^\s<>\]\[(),;]*)?)",
        header_text,
        re.IGNORECASE,
    )
    if labeled:
        return labeled.group(1).rstrip(".,;:")

    # 2. Standalone non-social URL in the header area.
    for match in re.finditer(r"(?:https?://|www\.)[^\s<>\]\[(),;]+", header_text, re.IGNORECASE):
        url = match.group(0).rstrip(".,;:")
        lowered = url.lower()
        if not any(domain in lowered for domain in NON_PORTFOLIO_DOMAINS):
            return url

    # 3. Bare portfolio hosts without scheme (e.g. user.github.io, behance.net/user).
    bare_host = re.search(
        r"\b(?:[a-z0-9-]+\.(?:github\.io|vercel\.app|netlify\.app|pages\.dev|webflow\.io|carrd\.co)|"
        r"(?:behance\.net|dribbble\.com|kaggle\.com)/[A-Za-z0-9_.-]+)\b",
        header_text,
        re.IGNORECASE,
    )
    if bare_host:
        return bare_host.group(0).rstrip(".,;:")

    return None


NON_LOCATION_TERMS = {
    "cybersecurity", "cyber security", "computer science", "artificial intelligence",
    "machine learning", "deep learning", "data science", "information technology",
    "software engineering", "cloud computing", "blockchain", "iot", "nlp",
    "b.tech", "btech", "m.tech", "mtech", "b.e", "b.sc", "bsc", "m.sc", "msc",
    "bca", "mca", "mba", "phd", "cse", "ece", "eee", "ai", "ml",
}


def extract_location(text: str) -> Optional[str]:
    """Extract candidate location from explicit labels or header GPE/LOC entities."""
    if not isinstance(text, str) or not text.strip():
        return None

    # 1. Explicit Location / Address label.
    labeled = re.search(
        r"^(?:location|address|city|based\s+in)\s*[:\-]\s*(.+)$",
        text,
        re.IGNORECASE | re.MULTILINE,
    )
    if labeled:
        candidate = labeled.group(1).strip(" |,-")
        if candidate and len(candidate) <= 80:
            return candidate

    # 2. Header area (stop at the first non-personal-info section heading).
    header_lines = _extract_header_lines(text, max_lines=10)
    if not header_lines:
        return None

    candidate_name = extract_name(text) or ""
    name_tokens = {tok.lower() for tok in candidate_name.split() if tok}

    header_text = "\n".join(header_lines)
    try:
        from modules.nlp.nlp_engine import process_text
        from modules.skill_extractor import SKILL_PATTERNS

        doc = process_text(header_text)
        locations = []
        for ent in doc.ents:
            if ent.label_ not in {"GPE", "LOC"}:
                continue
            ent_text = ent.text.strip()
            lowered = ent_text.lower()
            if re.search(r"https?://|www\.|@", ent_text, re.IGNORECASE):
                continue
            if lowered in NON_LOCATION_TERMS or lowered in name_tokens:
                continue
            if any(item["pattern"].fullmatch(ent_text) for item in SKILL_PATTERNS):
                continue
            locations.append(ent_text)

        if locations:
            return ", ".join(dict.fromkeys(locations[:2]))
    except Exception:
        pass

    return None


# =========================================================
# 6. NAME EXTRACTION
# =========================================================

def extract_name(text: str) -> Optional[str]:
    """
    Extract a likely candidate name from the beginning
    of a resume.

    Uses spaCy PERSON entities from the first section
    as a fallback.
    """

    if not text or not text.strip():
        return None

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    heading_exclusions = {
        "RESUME",
        "CURRICULUM VITAE",
        "CV",
        "PROFILE",
        "SUMMARY",
        "OBJECTIVE",
        "CONTACT",
        "PERSONAL INFORMATION",
        "PERSONAL DETAILS",
    }

    # Look at the first five non-empty lines.
    for line in lines[:5]:
        # If contact info is on the same line separated by | or •, inspect the first segment.
        candidate_segment = re.split(r"\s*[|•·]\s*", line, maxsplit=1)[0].strip()

        # Skip lines/segments containing contact information.
        if re.search(
            r"@|linkedin|github|https?://|\+?\d[\d\s().-]{7,}",
            candidate_segment,
            re.IGNORECASE
        ):
            continue

        # Skip obvious section headings.
        if candidate_segment.upper() in heading_exclusions:
            continue

        # Candidate names usually contain 2-4 alphabetic words (allowing initials like "D.").
        words = candidate_segment.split()

        if (
            2 <= len(words) <= 4
            and all(re.fullmatch(r"[A-Za-z][A-Za-z'.-]*", word) for word in words)
        ):
            return candidate_segment

    # Fallback: use shared spaCy NLP engine PERSON entities.
    try:
        from modules.nlp.nlp_engine import process_text

        doc = process_text(text[:5000])

        for entity in doc.ents:
            if entity.label_ == "PERSON":
                return entity.text.strip()

    except Exception:
        pass

    return None


# =========================================================
# 7. COMPLETE PERSONAL INFORMATION EXTRACTION
# =========================================================

def extract_personal_information(text: str) -> dict:
    """Extract all supported personal information fields."""

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Resume text cannot be empty.")

    return {
        "name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "linkedin": extract_linkedin(text),
        "github": extract_github(text),
        "portfolio": extract_portfolio(text),
        "location": extract_location(text),
    }
