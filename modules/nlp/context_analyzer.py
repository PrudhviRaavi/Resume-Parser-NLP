"""
Contextual sentence and entity analysis for resume parsing.

Combines:
- spaCy sentence and entity analysis
- Resume section context
- Existing technical skill patterns
- Context-based sentence classification
- Evidence-based relationship extraction

Original resume text and character positions are preserved.
"""

import re
from typing import Any, Dict, List, Optional

from modules.nlp.nlp_engine import process_text
from modules.nlp.section_detector import detect_sections
from modules.skill_extractor import SKILL_PATTERNS


class ContextAnalysisError(Exception):
    """Raised when contextual resume analysis fails."""


# Words and phrases that commonly indicate achievements.
ACHIEVEMENT_PATTERN = re.compile(
    r"\b("
    r"achieved|improved|increased|decreased|reduced|"
    r"boosted|optimized|saved|delivered|generated|"
    r"completed|awarded|recognized|"
    r"\d+\s*%|"
    r"\d+\s+(?:users|customers|projects|applications|"
    r"employees|records|requests)"
    r")\b",
    re.IGNORECASE,
)

# Words that commonly indicate responsibilities or actions.
ACTION_WORDS = {
    "build", "built", "develop", "developed",
    "design", "designed", "create", "created",
    "implement", "implemented", "manage", "managed",
    "maintain", "maintained", "test", "tested",
    "analyze", "analyzed", "deploy", "deployed",
    "integrate", "integrated", "automate", "automated",
    "lead", "led", "collaborate", "collaborated",
    "work", "worked", "contribute", "contributed",
    "optimize", "optimized", "improve", "improved",
    "developing", "building", "creating", "designing",
    "implementing", "managing", "maintaining",
}

# Used only as a contextual clue, not as a complete location database.
COMMON_LOCATION_NAMES = {
    "bangalore", "bengaluru", "chennai", "hyderabad",
    "mumbai", "delhi", "new delhi", "pune",
    "kolkata", "gurugram", "gurgaon", "noida",
    "coimbatore", "visakhapatnam", "vijayawada",
}


def _find_skill_matches(text: str) -> List[Dict[str, Any]]:
    """
    Find technical skills using the existing skill patterns.

    Returns standardized skill names, categories, matched text,
    and original character positions.
    """
    matches = []
    # Identify URLs and email addresses so words inside links are not treated as skills.
    url_pattern = re.compile(
        r"(?:https?://\S+|www\.\S+|"
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|"
        r"\b(?:github\.com|gitlab\.com|linkedin\.com|bitbucket\.org|"
        r"vercel\.app|netlify\.app|herokuapp\.com|onrender\.com)/\S+)",
        re.IGNORECASE,
    )

    url_spans = [
        match.span()
        for match in url_pattern.finditer(text)
    ]

    for item in SKILL_PATTERNS:
        for match in item["pattern"].finditer(text):
            # Ignore skill matches occurring inside URLs or emails.
            inside_url = any(
                match.start() < url_end
                and match.end() > url_start
                for url_start, url_end in url_spans
            )

            if inside_url:
                continue

            matches.append({
                "skill": item["skill"],
                "category": item["category"],
                "matched_text": match.group(),
                "start_char": match.start(),
                "end_char": match.end(),
            })

    # Remove exact duplicate matches caused by repeated aliases.
    unique_matches = {}

    for match in matches:
        key = (
            match["start_char"],
            match["end_char"],
            match["skill"],
            match["category"],
        )
        unique_matches[key] = match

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


def _get_section_for_position(
    position: int,
    sections: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Find the resume section containing a character position."""

    for section in sections:
        start = section.get("content_start_char")
        end = section.get("content_end_char")

        if start is None or end is None:
            continue

        if start <= position < end:
            return section

    return None


# Common action verbs that begin project/experience descriptions rather than titles.
DESCRIPTION_STARTERS = {
    "added", "analyzed", "architected", "automated", "built",
    "collaborated", "conducted", "configured", "contributed",
    "created", "delivered", "deployed", "designed", "developed",
    "engineered", "enhanced", "established", "evaluated", "executed",
    "implemented", "improved", "integrated", "launched", "led",
    "maintained", "managed", "migrated", "modeled", "optimized",
    "orchestrated", "performed", "planned", "prepared", "reduced",
    "refactored", "researched", "resolved", "streamlined", "tested",
    "trained", "utilized", "worked",
}

URL_REGEX = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)

LINK_LABEL_REGEX = re.compile(
    r"^(?:github|gitlab|bitbucket|live|live\s+demo|demo|deployment|"
    r"deployed|website|url|link|repo|repository|source\s+code|"
    r"project\s+link|portfolio)\s*[:\-]",
    re.IGNORECASE,
)

TECH_STATEMENT_REGEX = re.compile(
    r"^(?:technologies|tech\s+stack|tools|tools\s+used|"
    r"technologies\s+used|stack|built\s+with|skills\s+used)\s*[:\-]",
    re.IGNORECASE,
)

DATE_ONLY_REGEX = re.compile(
    r"^(?:"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\.?\s+(?:19|20)\d{2}"
    r"|(?:19|20)\d{2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
    r"|\d{1,2}/\d{4}"
    r"|(?:19|20)\d{2}"
    r")"
    r"(?:\s*[-–—to]+\s*"
    r"(?:"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\.?\s+(?:19|20)\d{2}"
    r"|(?:19|20)\d{2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
    r"|\d{1,2}/\d{4}"
    r"|(?:19|20)\d{2}"
    r"|Present|Current|Currently|Till\s+Date|To\s+Date|Ongoing"
    r"))?$",
    re.IGNORECASE,
)

ORG_SUFFIX_REGEX = re.compile(
    r"\b(?:ltd|llc|inc|corp|corporation|solutions|technologies|"
    r"systems|labs|studio|studios|group|enterprises|pvt|private|"
    r"limited|consulting|services|software|analytics|ai|university|"
    r"institute|college)\b\.?",
    re.IGNORECASE,
)

ROLE_HINT_REGEX = re.compile(
    r"\b(?:intern|internship|developer|engineer|programmer|analyst|"
    r"scientist|architect|manager|lead|consultant|designer|"
    r"administrator|specialist|associate|trainee|fellow)\b",
    re.IGNORECASE,
)


def _is_bullet_line(text: str) -> bool:
    """Return True if a line begins with a bullet character."""
    return bool(re.match(r"^[•●▪◦‣*+\-]\s+", text.strip()))


def _is_project_title_line(sentence: str) -> bool:
    """Determine if a line in a projects section is a project title."""
    stripped = sentence.strip()
    if not stripped or _is_bullet_line(stripped):
        return False
    if len(stripped) > 100 or stripped.endswith((".", "!", "?", ";")):
        return False
    if URL_REGEX.search(stripped) or LINK_LABEL_REGEX.match(stripped):
        return False
    if TECH_STATEMENT_REGEX.match(stripped):
        return False
    if DATE_ONLY_REGEX.match(stripped):
        return False
    first_word = re.match(r"[A-Za-z]+", stripped)
    if first_word and first_word.group(0).lower() in DESCRIPTION_STARTERS:
        return False
    return True


def _is_experience_heading_line(sentence: str) -> bool:
    """Determine if a line in an experience/internship section is a role/org heading."""
    stripped = sentence.strip()
    if not stripped or _is_bullet_line(stripped):
        return False
    if DATE_ONLY_REGEX.match(stripped):
        return False
    if TECH_STATEMENT_REGEX.match(stripped):
        return False
    if stripped.endswith((".", "!", "?", ";")) and len(stripped) > 60:
        return False
    first_word = re.match(r"[A-Za-z]+", stripped)
    if first_word and first_word.group(0).lower() in DESCRIPTION_STARTERS:
        return False
    has_separator = bool(re.search(r"\s(?:\||@|—|–|-|at)\s", stripped, re.IGNORECASE))
    has_role_or_org = bool(ROLE_HINT_REGEX.search(stripped) or ORG_SUFFIX_REGEX.search(stripped))
    return has_separator or (has_role_or_org and len(stripped) <= 100)


def _extract_org_from_experience_heading(
    heading: str,
    entities: List[Dict[str, Any]],
) -> Optional[str]:
    """
    Extract an organization name from an experience heading only when
    there is clear structural or entity evidence.
    """
    # Strip trailing date ranges from the heading first.
    cleaned = re.sub(
        r"\s*(?:\||,)?\s*(?:"
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
        r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
        r"\.?\s+\d{4}|\d{1,2}/\d{4}|\d{4})"
        r"\s*(?:[-–—to]+\s*(?:Present|Current|Currently|Ongoing|\w+\.?\s+\d{4}|\d{1,2}/\d{4}|\d{4}))?\s*$",
        "",
        heading.strip(),
        flags=re.IGNORECASE,
    ).strip(" |,-–—")

    # 1. Check "@ Company" or "at Company"
    at_match = re.search(r"\s(?:@|at)\s+(.+)$", cleaned, re.IGNORECASE)
    if at_match:
        candidate = at_match.group(1).strip(" |,-–—")
        if candidate and not DATE_ONLY_REGEX.match(candidate):
            return candidate

    # 2. Check pipe or dash separated parts: "Role | Company" or "Company | Role"
    parts = [p.strip() for p in re.split(r"\s*(?:\||—|–)\s*", cleaned) if p.strip()]
    if len(parts) >= 2:
        left, right = parts[0], parts[1]
        left_is_role = bool(ROLE_HINT_REGEX.search(left))
        right_is_role = bool(ROLE_HINT_REGEX.search(right))
        left_is_org = bool(ORG_SUFFIX_REGEX.search(left))
        right_is_org = bool(ORG_SUFFIX_REGEX.search(right))

        if left_is_role and not right_is_role:
            return right
        if right_is_role and not left_is_role:
            return left
        if right_is_org and not left_is_org:
            return right
        if left_is_org and not right_is_org:
            return left
        # Default structural convention: "Title | Organization"
        return right

    # 3. Fallback to spaCy ORG entity on the heading line
    org_entities = [
        ent["text"]
        for ent in entities
        if ent.get("interpreted_type") == "ORGANIZATION"
    ]
    if org_entities:
        return org_entities[0]

    return None


def _classify_sentence(
    sentence: str,
    section_category: Optional[str],
) -> Dict[str, str]:
    """
    Classify a sentence using its section and linguistic clues.

    Section context takes priority where it is reliable.
    """
    lowered = sentence.lower()
    stripped = sentence.strip()

    if TECH_STATEMENT_REGEX.match(stripped):
        return {
            "category": "technology_statement",
            "reason": "Line explicitly lists technologies or tools.",
        }

    if LINK_LABEL_REGEX.match(stripped) or URL_REGEX.fullmatch(stripped):
        return {
            "category": "project_link",
            "reason": "Line contains a labeled link or standalone URL.",
        }

    if section_category in {"experience", "internships"}:
        if DATE_ONLY_REGEX.match(stripped):
            category = "date_range"
            reason = f"Date range found in {section_category} section."
        elif _is_experience_heading_line(stripped):
            category = "experience_heading"
            reason = f"Role or organization heading found in {section_category} section."
        elif ACHIEVEMENT_PATTERN.search(sentence):
            category = "achievement"
            reason = f"Achievement indicators found in {section_category} section."
        else:
            category = "responsibility"
            reason = f"Sentence appears under the {section_category} section."

    elif section_category == "projects":
        if URL_REGEX.search(stripped) and len(stripped.split()) <= 4:
            category = "project_link"
            reason = "Project link found in projects section."
        elif _is_project_title_line(stripped):
            category = "project_title"
            reason = "Line matches project title structure in projects section."
        else:
            category = "project_description"
            reason = "Sentence appears under the projects section."

    elif section_category == "education":
        if DATE_ONLY_REGEX.match(stripped):
            category = "date_range"
            reason = "Date range found in education section."
        else:
            category = "education_detail"
            reason = "Sentence appears under the education section."

    elif section_category == "skills":
        category = "skill_statement"
        reason = "Sentence appears under the skills section."

    elif section_category == "certifications":
        category = "certification_detail"
        reason = "Sentence appears under the certifications section."

    elif section_category == "achievements":
        category = "achievement"
        reason = "Sentence appears under the achievements section."

    elif section_category == "summary":
        category = "professional_summary"
        reason = "Sentence appears under the summary section."

    elif section_category == "objective":
        category = "career_objective"
        reason = "Sentence appears under the objective section."

    elif section_category == "publications":
        category = "publication_detail"
        reason = "Sentence appears under the publications section."

    elif section_category == "languages":
        category = "language_detail"
        reason = "Sentence appears under the languages section."

    elif section_category == "interests":
        category = "interest_detail"
        reason = "Sentence appears under the interests section."

    elif ACHIEVEMENT_PATTERN.search(sentence):
        category = "achievement"
        reason = "Achievement-related words or metrics were found."

    elif re.search(
        r"\b(responsible for|worked on|contributed to|"
        r"developed|built|managed|implemented)\b",
        lowered,
    ):
        category = "responsibility"
        reason = "Responsibility-related language was found."

    else:
        category = "general"
        reason = "No strong classification clue was found."

    return {
        "category": category,
        "reason": reason,
    }


def _extract_sentence_actions(sentence: str) -> List[str]:
    """Identify action words in a sentence using spaCy lemmas."""

    doc = process_text(sentence)

    actions = []

    for token in doc:
        if token.is_space or token.is_punct:
            continue

        word = token.lemma_.lower()

        if word in ACTION_WORDS and word not in actions:
            actions.append(word)

    return actions


def _interpret_entity(
    entity: Any,
    skill_matches: List[Dict[str, Any]],
    sentence_text: str,
) -> Dict[str, Any]:
    """
    Interpret a spaCy entity using its label and nearby context.

    The original spaCy label is always retained.
    """
    original_label = entity.label_
    entity_text = entity.text
    lowered = entity_text.lower()

    # A known technical skill takes priority over an unreliable
    # person or organization prediction from the small spaCy model.
    matching_skills = [
        item
        for item in skill_matches
        if (
            item["start_char"] < entity.end_char
            and item["end_char"] > entity.start_char
        )
    ]

    if matching_skills:
        return {
            "text": entity_text,
            "original_label": original_label,
            "interpreted_type": "TECHNOLOGY",
            "reason": "Entity overlaps with a recognized technical skill.",
            "confidence": "high",
            "start_char": entity.start_char,
            "end_char": entity.end_char,
            "matched_skills": [
                item["skill"] for item in matching_skills
            ],
        }

    if original_label in {"GPE", "LOC"}:
        interpreted_type = "LOCATION"
        reason = "spaCy identified a geographic entity."
        confidence = "medium"

    elif original_label == "ORG":
        interpreted_type = "ORGANIZATION"
        reason = "spaCy identified an organization."
        confidence = "medium"

    elif original_label == "PERSON":
        if lowered in COMMON_LOCATION_NAMES:
            interpreted_type = "LOCATION"
            reason = "Entity matches a recognized city name."
            confidence = "medium"
        else:
            interpreted_type = "PERSON"
            reason = "spaCy identified a possible person's name."
            confidence = "low"

    elif original_label == "DATE":
        interpreted_type = "DATE"
        reason = "spaCy identified a date expression."
        confidence = "medium"

    elif original_label in {"MONEY", "PERCENT", "QUANTITY", "CARDINAL"}:
        interpreted_type = "MEASUREMENT"
        reason = "spaCy identified a numeric or measurement entity."
        confidence = "medium"

    else:
        interpreted_type = "OTHER"
        reason = "No reliable contextual interpretation was found."
        confidence = "low"

    return {
        "text": entity_text,
        "original_label": original_label,
        "interpreted_type": interpreted_type,
        "reason": reason,
        "confidence": confidence,
        "start_char": entity.start_char,
        "end_char": entity.end_char,
        "matched_skills": [],
    }


def _extract_relationships(
    sentences: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Connect actions, skills, and organizations within sentences.

    Relationships are only created when the sentence contains
    both an identifiable action and at least one recognized skill.
    """
    relationships = []

    for sentence in sentences:
        actions = sentence["actions"]
        skills = sentence["skills"]
        organizations = sentence["organizations"]

        if not actions or not skills:
            continue

        relationships.append({
            "sentence_index": sentence["sentence_index"],
            "action": actions,
            "skills": skills,
            "organizations": organizations,
            "evidence": sentence["text"],
            "confidence": (
                "medium" if organizations else "low"
            ),
        })

    return relationships



def analyze_context(
    text: str,
    sections: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Perform contextual sentence, skill, and entity analysis.

    Each detected section is processed independently to prevent
    sentence boundaries from crossing resume section boundaries.

    Original character positions refer to the complete input text.
    """
    if not isinstance(text, str):
        raise ContextAnalysisError("Input must be a string.")

    if not text.strip():
        raise ContextAnalysisError("Resume text cannot be empty.")

    try:
        # Process the complete resume for global entity recognition.
        doc = process_text(text)

        if sections is None:
            sections = detect_sections(text)

        skill_matches = _find_skill_matches(text)

        sentence_records = []

        # Build independent processing segments for each section.
        segments = []

        for section in sections:
            raw_start = section["content_start_char"]
            raw_end = section["content_end_char"]

            raw_content = text[raw_start:raw_end]
            content = section["content"]

            # Account for whitespace removed by section detection.
            leading_whitespace = (
                len(raw_content) - len(raw_content.lstrip())
            )

            segment_start = raw_start + leading_whitespace

            if content.strip():
                segments.append({
                    "text": content,
                    "start_char": segment_start,
                    "section": section["category"],
                })

        # If no recognized sections exist, analyze the full resume.
        if not segments:
            segments.append({
                "text": text,
                "start_char": 0,
                "section": None,
            })

        
        for segment in segments:
            line_offset = 0
            current_entry_org: Optional[str] = None
            current_entry_index = 0

            # Process individual physical lines so job headings,
            # dates, and bullet-point responsibilities stay separate.
            for raw_line in segment["text"].splitlines(keepends=True):

                line = raw_line.rstrip("\r\n")

                leading_whitespace = (
                    len(line) - len(line.lstrip())
                )

                line_text = line.strip()

                # Ignore empty lines and standalone list numbers.
                if not line_text:
                    line_offset += len(raw_line)
                    continue

                if re.fullmatch(r"\d+[\.)]?", line_text):
                    line_offset += len(raw_line)
                    continue

                # Remove numbering from project titles, e.g.
                # "1. Resume Parser NLP" becomes "Resume Parser NLP".
                if segment["section"] == "projects":
                    numbered_title = re.match(
                        r"^\s*\d+[\.)]\s+(.+)$",
                        line_text,
                    )

                    if numbered_title:
                        prefix_length = numbered_title.start(1)
                        line_text = numbered_title.group(1)
                        leading_whitespace += prefix_length

                line_start = (
                    segment["start_char"]
                    + line_offset
                    + leading_whitespace
                )

                line_doc = process_text(line_text)

                for sentence in line_doc.sents:
                    sentence_text = sentence.text.strip()

                    if not sentence_text:
                        continue

                    sentence_leading = (
                        len(sentence.text)
                        - len(sentence.text.lstrip())
                    )

                    start_char = (
                        line_start
                        + sentence.start_char
                        + sentence_leading
                    )

                    end_char = start_char + len(sentence_text)

                    section_category = segment["section"]

                    classification = _classify_sentence(
                        sentence_text,
                        section_category,
                    )

                    sentence_skills = [
                        item for item in skill_matches
                        if (
                            item["start_char"] >= start_char
                            and item["end_char"] <= end_char
                        )
                    ]

                    sentence_entities = [
                        entity for entity in doc.ents
                        if (
                            entity.start_char >= start_char
                            and entity.end_char <= end_char
                        )
                    ]

                    interpreted_sentence_entities = [
                        _interpret_entity(
                            entity,
                            skill_matches,
                            sentence_text,
                        )
                        for entity in sentence_entities
                    ]

                    actions = _extract_sentence_actions(
                        sentence_text
                    )

                    organizations = list(dict.fromkeys(
                        item["text"]
                        for item in interpreted_sentence_entities
                        if item["interpreted_type"] == "ORGANIZATION"
                    ))

                    organization_source = (
                        "sentence_entity" if organizations else None
                    )

                    if section_category in {"experience", "internships"}:
                        if classification["category"] == "experience_heading":
                            current_entry_index += 1
                            current_entry_org = _extract_org_from_experience_heading(
                                sentence_text,
                                interpreted_sentence_entities,
                            )
                            if (
                                current_entry_org
                                and current_entry_org not in organizations
                            ):
                                organizations.append(current_entry_org)
                                organization_source = "experience_heading"
                        elif (
                            classification["category"] in {"responsibility", "achievement"}
                            and current_entry_org
                            and current_entry_org not in organizations
                        ):
                            organizations.append(current_entry_org)
                            organization_source = "experience_heading"

                    unique_sentence_skills = list(dict.fromkeys(
                        item["skill"] for item in sentence_skills
                    ))

                    record = {
                        "sentence_index": len(sentence_records),
                        "text": sentence_text,
                        "start_char": start_char,
                        "end_char": end_char,
                        "section": section_category,
                        "classification": classification["category"],
                        "classification_reason": classification["reason"],
                        "skills": unique_sentence_skills,
                        "skill_matches": sentence_skills,
                        "entities": interpreted_sentence_entities,
                        "actions": actions,
                        "organizations": organizations,
                        "organization_source": organization_source,
                    }

                    if section_category in {"experience", "internships"}:
                        record["experience_entry_index"] = current_entry_index

                    sentence_records.append(record)

                line_offset += len(raw_line)

        # Interpret entities for the complete resume.
        interpreted_entities = [
            _interpret_entity(
                entity,
                skill_matches,
                text[
                    max(0, entity.start_char - 80):
                    min(len(text), entity.end_char + 80)
                ],
            )
            for entity in doc.ents
        ]

        relationships = _extract_relationships(sentence_records)

        return {
            "original_text": text,
            "sentences": sentence_records,
            "skill_matches": skill_matches,
            "entities": interpreted_entities,
            "relationships": relationships,
        }

    except ContextAnalysisError:
        raise

    except Exception as error:
        raise ContextAnalysisError(
            f"Unable to analyze resume context: {error}"
        ) from error
