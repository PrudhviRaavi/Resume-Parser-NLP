"""
Resume Extraction Validation (Phase 7.1).

Audits the structured output of parse_resume() for:
- Section-vs-entry mismatches (distinguishing genuinely missing sections
  from extraction failures)
- Missing important fields within education, experience, projects,
  and certifications
- Invalid or reversed date ranges
- Suspicious extraction results and potential false positives
- Malformed nested structures

Does not mutate the input dictionary or invent confidence scores.
"""

import re
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from modules.experience_extractor import _parse_date
from modules.personal_info_extractor import NON_LOCATION_TERMS
from modules.skill_extractor import SKILL_PATTERNS


class ExtractionValidationError(Exception):
    """Raised when top-level parsed resume input is invalid or empty."""


def _make_issue(
    severity: str,
    issue_type: str,
    section: str,
    message: str,
    explanation: str,
) -> Dict[str, str]:
    """Build a standardized validation issue dictionary."""
    return {
        "severity": severity,
        "issue_type": issue_type,
        "section": section,
        "message": message,
        "explanation": explanation,
    }


def _safe_dict(value: Any, section: str, issues: List[Dict[str, str]]) -> Dict[str, Any]:
    """Return value if it is a dict, otherwise record a malformed_data issue."""
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    issues.append(_make_issue(
        severity="warning",
        issue_type="malformed_data",
        section=section,
        message=f"Expected dictionary for '{section}', got {type(value).__name__}.",
        explanation="Malformed section structure prevented full validation of this section.",
    ))
    return {}


def _safe_list(value: Any, section: str, issues: List[Dict[str, str]]) -> List[Any]:
    """Return value if it is a list, otherwise record a malformed_data issue."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    issues.append(_make_issue(
        severity="warning",
        issue_type="malformed_data",
        section=section,
        message=f"Expected list for '{section}', got {type(value).__name__}.",
        explanation="Malformed section structure prevented full validation of this section.",
    ))
    return []


def _validate_personal_info(
    pi: Dict[str, Any],
    issues: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Validate personal information fields and check for suspicious values."""
    name = pi.get("name")
    email = pi.get("email")
    phone = pi.get("phone")
    location = pi.get("location")

    if not name:
        issues.append(_make_issue(
            severity="warning",
            issue_type="missing_field",
            section="personal_information",
            message="Candidate name was not detected.",
            explanation="No valid name line or PERSON entity was found in the resume header.",
        ))
    elif isinstance(name, str) and (
        re.search(r"[@\d]|https?://|www\.", name, re.IGNORECASE)
        or len(name.split()) > 6
    ):
        issues.append(_make_issue(
            severity="warning",
            issue_type="suspicious_result",
            section="personal_information",
            message=f"Extracted name '{name}' looks unusual.",
            explanation="Candidate names typically do not contain digits, emails, or URLs.",
        ))

    if not email and not phone:
        issues.append(_make_issue(
            severity="warning",
            issue_type="missing_field",
            section="personal_information",
            message="Neither email nor phone number was detected.",
            explanation="Contact details are either missing from the resume or formatted unusually.",
        ))

    if isinstance(location, str) and location.strip():
        loc_lower = location.strip().lower()
        name_tokens = {
            tok.lower() for tok in (name.split() if isinstance(name, str) else [])
        }
        is_skill = any(item["pattern"].fullmatch(location.strip()) for item in SKILL_PATTERNS)
        if loc_lower in NON_LOCATION_TERMS or loc_lower in name_tokens or is_skill:
            issues.append(_make_issue(
                severity="warning",
                issue_type="suspicious_result",
                section="personal_information",
                message=f"Location '{location}' may be a false positive.",
                explanation="The detected location overlaps with a technical skill, degree term, or candidate name.",
            ))

    return {
        "has_name": bool(name),
        "has_email": bool(email),
        "has_phone": bool(phone),
        "has_linkedin": bool(pi.get("linkedin")),
        "has_github": bool(pi.get("github")),
        "has_portfolio": bool(pi.get("portfolio")),
        "has_location": bool(location),
    }


def _validate_education(
    edu: Dict[str, Any],
    detected_categories: set,
    issues: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Validate education entries, years, and section-vs-entry consistency."""
    entries = _safe_list(edu.get("entries"), "education", issues)
    degrees = _safe_list(edu.get("degrees"), "education", issues)
    raw_lines = _safe_list(edu.get("education_entries"), "education", issues)

    has_section = "education" in detected_categories
    if has_section and not entries and not degrees:
        issues.append(_make_issue(
            severity="warning",
            issue_type="extraction_failure",
            section="education",
            message="Education section was detected, but no degrees or structured entries were extracted.",
            explanation="A recognized education heading exists with content, indicating an extraction or formatting mismatch rather than a missing section.",
        ))
    elif not has_section and not entries and not degrees:
        if raw_lines:
            issues.append(_make_issue(
                severity="warning",
                issue_type="extraction_failure",
                section="education",
                message="Education-related lines exist without structured degree entries.",
                explanation="Raw education lines were present, but structured parsing produced no entries.",
            ))
        else:
            issues.append(_make_issue(
                severity="info",
                issue_type="missing_information",
                section="education",
                message="No education section or entries were found.",
                explanation="This information appears genuinely absent from the resume.",
            ))

    current_year = date.today().year
    for idx, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            issues.append(_make_issue(
                severity="warning",
                issue_type="malformed_data",
                section="education",
                message=f"Education entry #{idx} is not a dictionary.",
                explanation="Malformed entry structure.",
            ))
            continue

        if not entry.get("degree"):
            issues.append(_make_issue(
                severity="warning",
                issue_type="missing_field",
                section="education",
                message=f"Education entry #{idx} is missing a recognized degree.",
                explanation="Institution or year was found without a matching standardized degree.",
            ))
        if not entry.get("institution"):
            issues.append(_make_issue(
                severity="info",
                issue_type="missing_field",
                section="education",
                message=f"Education entry #{idx} is missing an institution name.",
                explanation="No institution keyword matched for this education entry.",
            ))

        start_y = entry.get("start_year")
        end_y = entry.get("end_year")
        if start_y and end_y and str(start_y).isdigit() and str(end_y).isdigit():
            s_int, e_int = int(start_y), int(end_y)
            if e_int < s_int:
                issues.append(_make_issue(
                    severity="warning",
                    issue_type="invalid_date",
                    section="education",
                    message=f"Education entry #{idx} has a reversed year range ({start_y}-{end_y}).",
                    explanation="The end year precedes the start year.",
                ))
            if s_int < 1950 or e_int > current_year + 10:
                issues.append(_make_issue(
                    severity="warning",
                    issue_type="invalid_date",
                    section="education",
                    message=f"Education entry #{idx} has an implausible year range ({start_y}-{end_y}).",
                    explanation="Academic years fall outside expected bounds.",
                ))

    return {
        "entry_count": len(entries),
        "degree_count": len(degrees),
        "section_detected": has_section,
    }


def _validate_experience_list(
    entries: List[Any],
    section_name: str,
    section_detected: bool,
    raw_sections: List[Any],
    issues: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Validate work experience or internship entries, dates, and duplicates."""
    if (section_detected or raw_sections) and not entries:
        issues.append(_make_issue(
            severity="warning",
            issue_type="extraction_failure",
            section=section_name,
            message=f"{section_name.title()} section was detected, but no structured entries were extracted.",
            explanation="Section content exists, indicating a heading or layout parsing failure rather than missing information.",
        ))

    seen_keys: set[Tuple[Any, Any, Any]] = set()
    for idx, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            issues.append(_make_issue(
                severity="warning",
                issue_type="malformed_data",
                section=section_name,
                message=f"{section_name.title()} entry #{idx} is not a dictionary.",
                explanation="Malformed entry structure.",
            ))
            continue

        title = entry.get("job_title")
        org = entry.get("organization")
        start_date = entry.get("start_date")
        end_date = entry.get("end_date")

        if not title:
            issues.append(_make_issue(
                severity="warning",
                issue_type="missing_field",
                section=section_name,
                message=f"{section_name.title()} entry #{idx} is missing a job title.",
                explanation="No role title could be extracted from the entry heading.",
            ))
        if not org:
            issues.append(_make_issue(
                severity="warning",
                issue_type="missing_field",
                section=section_name,
                message=f"{section_name.title()} entry #{idx} is missing an organization name.",
                explanation="No company or organization was structurally associated with this entry.",
            ))
        if not start_date or not end_date:
            issues.append(_make_issue(
                severity="info",
                issue_type="missing_field",
                section=section_name,
                message=f"{section_name.title()} entry #{idx} is missing start or end date.",
                explanation="Employment duration cannot be computed without both dates.",
            ))
        else:
            parsed_start = _parse_date(str(start_date))
            parsed_end = _parse_date(str(end_date))
            if parsed_start is None or parsed_end is None:
                issues.append(_make_issue(
                    severity="warning",
                    issue_type="invalid_date",
                    section=section_name,
                    message=f"{section_name.title()} entry #{idx} has an unparseable date range ({start_date} - {end_date}).",
                    explanation="One or both dates do not match supported date formats.",
                ))
            elif parsed_end < parsed_start:
                issues.append(_make_issue(
                    severity="warning",
                    issue_type="invalid_date",
                    section=section_name,
                    message=f"{section_name.title()} entry #{idx} has a reversed date range ({start_date} - {end_date}).",
                    explanation="The end date occurs before the start date.",
                ))

        dedup_key = (
            (title or "").lower(),
            (org or "").lower(),
            (start_date or "").lower(),
        )
        if any(dedup_key) and dedup_key in seen_keys:
            issues.append(_make_issue(
                severity="warning",
                issue_type="suspicious_result",
                section=section_name,
                message=f"Duplicate {section_name} entry detected ({title} at {org}).",
                explanation="The same role, organization, and start date appear multiple times.",
            ))
        seen_keys.add(dedup_key)

    return {
        "entry_count": len(entries),
        "section_detected": section_detected,
    }


def _validate_projects(
    projects: Dict[str, Any],
    detected_categories: set,
    issues: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Validate project entries, titles, descriptions, and suspicious results."""
    entries = _safe_list(projects.get("entries"), "projects", issues)
    names = _safe_list(projects.get("project_names"), "projects", issues)
    raw_sections = _safe_list(projects.get("project_sections"), "projects", issues)
    has_section = "projects" in detected_categories

    if (has_section or raw_sections) and not entries and not names:
        issues.append(_make_issue(
            severity="warning",
            issue_type="extraction_failure",
            section="projects",
            message="Projects section was detected, but no projects were extracted.",
            explanation="Raw project section content exists, indicating a title-detection failure rather than missing information.",
        ))
    elif not has_section and not raw_sections and not entries and not names:
        issues.append(_make_issue(
            severity="info",
            issue_type="missing_information",
            section="projects",
            message="No projects section was found in the resume.",
            explanation="This information appears genuinely absent from the resume.",
        ))

    seen_titles = set()
    for idx, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            issues.append(_make_issue(
                severity="warning",
                issue_type="malformed_data",
                section="projects",
                message=f"Project entry #{idx} is not a dictionary.",
                explanation="Malformed entry structure.",
            ))
            continue

        title = entry.get("title")
        if not title:
            issues.append(_make_issue(
                severity="warning",
                issue_type="missing_field",
                section="projects",
                message=f"Project entry #{idx} is missing a title.",
                explanation="No project title was recorded for this entry.",
            ))
        else:
            stripped = str(title).strip()
            if stripped and (
                stripped[0].islower()
                or re.search(r"https?://|www\.", stripped, re.IGNORECASE)
                or len(stripped) > 100
            ):
                issues.append(_make_issue(
                    severity="warning",
                    issue_type="suspicious_result",
                    section="projects",
                    message=f"Project title '{stripped[:60]}' may be a false positive.",
                    explanation="Project titles should not start lowercase, contain URLs, or exceed 100 characters.",
                ))
            if stripped.lower() in seen_titles:
                issues.append(_make_issue(
                    severity="warning",
                    issue_type="suspicious_result",
                    section="projects",
                    message=f"Duplicate project title '{stripped}' detected.",
                    explanation="The same project title appears more than once.",
                ))
            seen_titles.add(stripped.lower())

        if not entry.get("description"):
            issues.append(_make_issue(
                severity="info",
                issue_type="missing_field",
                section="projects",
                message=f"Project '{title or idx}' has no description.",
                explanation="No descriptive bullets or summary lines were associated with this project.",
            ))

    return {
        "entry_count": len(entries),
        "section_detected": has_section,
    }


def _validate_certifications_and_achievements(
    certs: Dict[str, Any],
    achievements: Dict[str, Any],
    detected_categories: set,
    issues: List[Dict[str, str]],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Validate certification entries and achievement extraction consistency."""
    cert_entries = _safe_list(certs.get("entries"), "certifications", issues)
    cert_names = _safe_list(certs.get("certification_names"), "certifications", issues)
    cert_sections = _safe_list(certs.get("certification_sections"), "certifications", issues)
    has_cert_section = "certifications" in detected_categories

    if (has_cert_section or cert_sections) and not cert_entries and not cert_names:
        issues.append(_make_issue(
            severity="warning",
            issue_type="extraction_failure",
            section="certifications",
            message="Certifications section was detected, but no certifications were extracted.",
            explanation="Raw certification section content exists, indicating a parsing mismatch rather than missing information.",
        ))

    for idx, entry in enumerate(cert_entries, start=1):
        if not isinstance(entry, dict):
            continue
        if not entry.get("name"):
            issues.append(_make_issue(
                severity="warning",
                issue_type="missing_field",
                section="certifications",
                message=f"Certification entry #{idx} is missing a name.",
                explanation="No certification title was extracted.",
            ))
        if not entry.get("issuer"):
            issues.append(_make_issue(
                severity="info",
                issue_type="missing_field",
                section="certifications",
                message=f"Certification '{entry.get('name') or idx}' is missing an issuing organization.",
                explanation="No issuer was found in the certification line or label.",
            ))

    ach_titles = _safe_list(achievements.get("achievement_titles"), "achievements", issues)
    ach_descs = _safe_list(achievements.get("achievement_descriptions"), "achievements", issues)
    ach_sections = _safe_list(achievements.get("achievement_sections"), "achievements", issues)
    has_ach_section = "achievements" in detected_categories

    if (has_ach_section or ach_sections) and not ach_titles and not ach_descs:
        issues.append(_make_issue(
            severity="warning",
            issue_type="extraction_failure",
            section="achievements",
            message="Achievements section was detected, but no achievement items were extracted.",
            explanation="Raw achievement section content exists, indicating a parsing mismatch.",
        ))

    return (
        {"entry_count": len(cert_entries), "section_detected": has_cert_section},
        {"title_count": len(ach_titles), "section_detected": has_ach_section},
    )


def validate_extraction(parsed_resume: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate the structured output produced by parse_resume().

    Args:
        parsed_resume: Dictionary returned by parse_resume().

    Returns:
        A dictionary containing:
        - validation_status: "valid", "warnings", or "incomplete"
        - field_coverage: per-section coverage metrics
        - issues: list of structured issue dicts
        - summary: human-readable validation summary
    """
    if not isinstance(parsed_resume, dict):
        raise ExtractionValidationError("Parsed resume must be a dictionary.")

    if not parsed_resume:
        raise ExtractionValidationError("Parsed resume dictionary cannot be empty.")

    issues: List[Dict[str, str]] = []

    sections = _safe_list(parsed_resume.get("sections"), "sections", issues)
    detected_categories = {
        sec.get("category")
        for sec in sections
        if isinstance(sec, dict) and sec.get("category") and str(sec.get("content", "")).strip()
    }

    pi = _safe_dict(parsed_resume.get("personal_information"), "personal_information", issues)
    skills = _safe_dict(parsed_resume.get("technical_skills"), "technical_skills", issues)
    edu = _safe_dict(parsed_resume.get("education"), "education", issues)
    work_exp = _safe_dict(parsed_resume.get("work_experience"), "work_experience", issues)
    exp_entries = _safe_list(parsed_resume.get("experience"), "experience", issues)
    intern_entries = _safe_list(parsed_resume.get("internships"), "internships", issues)
    projects = _safe_dict(parsed_resume.get("projects"), "projects", issues)
    certs = _safe_dict(parsed_resume.get("certifications"), "certifications", issues)
    achievements = _safe_dict(parsed_resume.get("achievements"), "achievements", issues)

    pi_cov = _validate_personal_info(pi, issues)
    edu_cov = _validate_education(edu, detected_categories, issues)

    raw_exp_sections = _safe_list(work_exp.get("experience_sections"), "work_experience", issues)
    # If an Experience heading yielded internship entries (and no full-time entries),
    # do not emit a false extraction_failure warning for 'experience'.
    exp_cov = _validate_experience_list(
        exp_entries,
        "experience",
        "experience" in detected_categories and not intern_entries,
        raw_exp_sections if ("experience" in detected_categories and not intern_entries) else [],
        issues,
    )
    intern_cov = _validate_experience_list(
        intern_entries,
        "internships",
        "internships" in detected_categories and not exp_entries,
        [],
        issues,
    )

    if (
        not exp_entries
        and not intern_entries
        and "experience" not in detected_categories
        and "internships" not in detected_categories
    ):
        if raw_exp_sections:
            issues.append(_make_issue(
                severity="warning",
                issue_type="extraction_failure",
                section="experience",
                message="Experience section text exists, but no structured entries were extracted.",
                explanation="Raw experience text was captured without structured role/company entries.",
            ))
        else:
            issues.append(_make_issue(
                severity="info",
                issue_type="missing_information",
                section="experience",
                message="No work experience or internship section was found.",
                explanation="This information appears genuinely absent (e.g., fresher resume).",
            ))

    proj_cov = _validate_projects(projects, detected_categories, issues)
    cert_cov, ach_cov = _validate_certifications_and_achievements(
        certs, achievements, detected_categories, issues
    )

    total_skills = sum(
        len(v) for v in skills.values() if isinstance(v, list)
    )
    if "skills" in detected_categories and total_skills == 0:
        issues.append(_make_issue(
            severity="warning",
            issue_type="extraction_failure",
            section="technical_skills",
            message="Skills section was detected, but no technical skills were extracted.",
            explanation="Skills heading exists, but none matched the technical skills dictionary.",
        ))
    elif total_skills == 0:
        issues.append(_make_issue(
            severity="warning",
            issue_type="missing_information",
            section="technical_skills",
            message="No technical skills were detected anywhere in the resume.",
            explanation="No recognized technical skill terms appeared in the resume text.",
        ))

    field_coverage = {
        "personal_information": pi_cov,
        "technical_skills": {
            "total_skills": total_skills,
            "category_count": len(skills),
            "section_detected": "skills" in detected_categories,
        },
        "education": edu_cov,
        "experience": exp_cov,
        "internships": intern_cov,
        "projects": proj_cov,
        "certifications": cert_cov,
        "achievements": ach_cov,
        "summary": {
            "present": bool(str(parsed_resume.get("professional_summary") or "").strip()),
        },
    }

    warning_count = sum(1 for i in issues if i["severity"] in {"warning", "error"})
    extraction_failures = sum(1 for i in issues if i["issue_type"] == "extraction_failure")

    has_core_pi = pi_cov["has_name"] and (pi_cov["has_email"] or pi_cov["has_phone"])
    has_any_core_body = (
        total_skills > 0
        or edu_cov["entry_count"] > 0
        or exp_cov["entry_count"] > 0
        or intern_cov["entry_count"] > 0
        or proj_cov["entry_count"] > 0
    )

    if not has_core_pi or not has_any_core_body or extraction_failures >= 2:
        validation_status = "incomplete"
    elif warning_count > 0:
        validation_status = "warnings"
    else:
        validation_status = "valid"

    info_count = sum(1 for i in issues if i["severity"] == "info")
    summary = (
        f"Validation status: {validation_status.upper()}. "
        f"Found {warning_count} warning(s) ({extraction_failures} potential extraction failure(s)) "
        f"and {info_count} informational note(s)."
    )

    return {
        "validation_status": validation_status,
        "field_coverage": field_coverage,
        "issues": issues,
        "summary": summary,
    }
