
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
    """
    Extract an Indian or international phone number.

    Supports common formats such as:
    +91 9876543210
    9876543210
    +1 234 567 8901
    """

    pattern = (
        r"(?<!\d)"
        r"(?:\+?\d{1,3}[\s.-]?)?"
        r"(?:\(?\d{3,5}\)?[\s.-]?)?"
        r"\d{5,10}"
        r"(?!\d)"
    )

    candidates = re.findall(pattern, text)

    for candidate in candidates:

        digits = re.sub(r"\D", "", candidate)

        # Accept common phone lengths.
        if 10 <= len(digits) <= 13:
            return candidate.strip()

    return None


# =========================================================
# 3. LINKEDIN PROFILE EXTRACTION
# =========================================================

def extract_linkedin(text: str) -> Optional[str]:
    """Extract a LinkedIn profile URL."""

    pattern = (
        r"(?:https?://)?(?:www\.)?"
        r"linkedin\.com/in/[A-Za-z0-9_-]+/?"
    )

    match = re.search(pattern, text, re.IGNORECASE)

    if match:
        return match.group(0)

    return None


# =========================================================
# 4. GITHUB PROFILE EXTRACTION
# =========================================================

def extract_github(text: str) -> Optional[str]:
    """Extract a GitHub profile URL."""

    pattern = (
        r"(?:https?://)?(?:www\.)?"
        r"github\.com/[A-Za-z0-9_-]+/?"
    )

    match = re.search(pattern, text, re.IGNORECASE)

    if match:
        return match.group(0)

    return None


# =========================================================
# 5. NAME EXTRACTION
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

    # Look at the first five non-empty lines.
    for line in lines[:5]:

        # Skip lines containing contact information.
        if re.search(
            r"@|linkedin|github|https?://|\+?\d[\d\s().-]{7,}",
            line,
            re.IGNORECASE
        ):
            continue

        # Skip obvious section headings.
        if line.upper() in {
            "RESUME",
            "CURRICULUM VITAE",
            "CV",
            "PROFILE",
            "SUMMARY",
            "OBJECTIVE",
            "CONTACT"
        }:
            continue

        # Candidate names usually contain alphabetic words.
        words = line.split()

        if (
            2 <= len(words) <= 4
            and all(re.fullmatch(r"[A-Za-z][A-Za-z'-]*", word) for word in words)
        ):
            return line

    # Fallback: use spaCy PERSON entities.
    try:
        import spacy

        nlp = spacy.load("en_core_web_sm")
        doc = nlp(text[:10000])

        for entity in doc.ents:
            if entity.label_ == "PERSON":
                return entity.text

    except OSError:
        pass

    return None


# =========================================================
# 6. COMPLETE PERSONAL INFORMATION EXTRACTION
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
        "github": extract_github(text)
    }
