"""
Central hybrid NLP resume parsing pipeline.

Integrates section detection, contextual sentence and entity analysis,
domain extractors, and resume completeness scoring into a single
structured output while preserving backward compatibility.
"""

import re
from typing import Any, Dict, List

from analytics.resume_scorer import calculate_resume_score
from modules.certification_extractor import extract_certification_information
from modules.education_extractor import extract_education_information
from modules.experience_extractor import extract_work_experience
from modules.nlp.context_analyzer import analyze_context
from modules.nlp.section_detector import (
    detect_sections,
    extract_section_content,
)
from modules.personal_info_extractor import extract_personal_information
from modules.project_extractor import extract_project_information
from modules.skill_extractor import extract_technical_skills


class ResumeParsingError(Exception):
    """Raised when the central resume parsing pipeline fails."""


def _extract_list_items(section_contents: List[str]) -> List[str]:
    """Extract clean, deduplicated items from list-like sections (languages, interests, publications)."""
    items: List[str] = []
    for content in section_contents:
        for line in content.splitlines():
            cleaned = re.sub(r"^[•●▪◦‣*+\-\d.)\s]+", "", line).strip()
            if not cleaned:
                continue
            # Split comma/pipe separated items when appropriate (e.g. "English, German").
            if "," in cleaned or "|" in cleaned or "•" in cleaned:
                parts = re.split(r"\s*[,|•]\s*", cleaned)
            else:
                parts = [cleaned]

            for part in parts:
                part = part.strip(" .")
                if part and part not in items:
                    items.append(part)
    return items


def _extract_publications(section_contents: List[str]) -> List[str]:
    """Extract publication entries line by line without splitting on commas."""
    publications: List[str] = []
    for content in section_contents:
        for line in content.splitlines():
            cleaned = re.sub(r"^[•●▪◦‣*+\-\s]+", "", line).strip()
            if cleaned and cleaned not in publications:
                publications.append(cleaned)
    return publications


def parse_resume(text: str) -> Dict[str, Any]:
    """
    Run the complete hybrid NLP resume parsing pipeline.

    Args:
        text: Raw or extracted resume text.

    Returns:
        A structured dictionary containing personal information,
        professional summary, technical skills, education, experience,
        internships, projects, certifications, achievements,
        publications, languages, interests, contextual analysis,
        named entities, evidence-based relationships, and score.
    """
    if not isinstance(text, str):
        raise ResumeParsingError("Resume text must be a string.")

    if not text.strip():
        raise ResumeParsingError("Resume text cannot be empty.")

    try:
        sections = detect_sections(text)
        context = analyze_context(text, sections=sections)

        personal_info = extract_personal_information(text)
        skills = extract_technical_skills(text)
        education = extract_education_information(text)
        work_experience = extract_work_experience(text)
        projects = extract_project_information(text)
        cert_and_ach = extract_certification_information(text)

        # Separate certifications from achievements while preserving entries.
        certification_data = {
            "certification_names": cert_and_ach.get("certification_names", []),
            "issuing_organizations": cert_and_ach.get("issuing_organizations", []),
            "certification_dates": cert_and_ach.get("certification_dates", []),
            "certification_links": cert_and_ach.get("certification_links", []),
            "certification_sections": cert_and_ach.get("certification_sections", []),
            "entries": cert_and_ach.get("entries", []),
        }

        achievement_data = {
            "achievement_titles": cert_and_ach.get("achievement_titles", []),
            "achievement_descriptions": cert_and_ach.get("achievement_descriptions", []),
            "achievement_sections": cert_and_ach.get("achievement_sections", []),
        }

        # Separate full-time/general experience from internships in structured entries.
        all_exp_entries = work_experience.get("entries", [])
        experience_entries = [
            entry for entry in all_exp_entries
            if entry.get("employment_type") != "Internship"
        ]
        internship_entries = [
            entry for entry in all_exp_entries
            if entry.get("employment_type") == "Internship"
        ]

        summary_contents = extract_section_content(sections, "summary")
        if not summary_contents:
            summary_contents = extract_section_content(sections, "objective")
        professional_summary = " ".join(
            line.strip()
            for content in summary_contents
            for line in content.splitlines()
            if line.strip()
        )

        publications = _extract_publications(
            extract_section_content(sections, "publications")
        )
        languages = _extract_list_items(
            extract_section_content(sections, "languages")
        )
        interests = _extract_list_items(
            extract_section_content(sections, "interests")
        )

        scorer_input = {
            "personal_information": personal_info,
            "technical_skills": skills,
            "education": education,
            "work_experience": work_experience,
            "projects": projects,
            "certifications": certification_data,
            "achievements": achievement_data,
        }
        score_result = calculate_resume_score(scorer_input)

        return {
            "personal_information": personal_info,
            "professional_summary": professional_summary,
            "technical_skills": skills,
            "education": education,
            "work_experience": work_experience,
            "experience": experience_entries,
            "internships": internship_entries,
            "projects": projects,
            "certifications": certification_data,
            "achievements": achievement_data,
            "publications": publications,
            "languages": languages,
            "interests": interests,
            "sections": sections,
            "contextual_analysis": {
                "sentences": context.get("sentences", []),
                "skill_matches": context.get("skill_matches", []),
            },
            "named_entities": context.get("entities", []),
            "relationships": context.get("relationships", []),
            "score": score_result,
        }

    except ResumeParsingError:
        raise

    except Exception as error:
        raise ResumeParsingError(
            f"Unable to parse resume: {error}"
        ) from error
