"""
Resume Improvement Suggestions Engine (Phase 7.4).

Generates evidence-based, prioritized, actionable suggestions by reusing:
- analytics/extraction_validator.py
- analytics/skill_analyzer.py
- analytics/job_matcher.py (optional job_match input)

Never invents candidate accomplishments, metrics, skills, or proficiency.
"""

from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

from analytics.extraction_validator import (
    ExtractionValidationError,
    validate_extraction,
)
from analytics.skill_analyzer import SkillAnalysisError, analyze_skills


class ResumeSuggestionError(Exception):
    """Raised when top-level parsed resume input is invalid or empty."""


_PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _add_suggestion(
    suggestions: List[Dict[str, Any]],
    seen_keys: set,
    category: str,
    priority: str,
    title: str,
    issue: str,
    recommendation: str,
    rationale: str,
    evidence: Any,
    related_section: str,
) -> None:
    """Append a deduplicated structured suggestion record."""
    dedup_key: Tuple[str, str, str] = (
        category.lower(),
        related_section.lower(),
        title.lower(),
    )
    if dedup_key in seen_keys:
        return
    seen_keys.add(dedup_key)

    suggestions.append({
        "suggestion_id": f"SUG-{len(suggestions) + 1:03d}",
        "category": category,
        "priority": priority,
        "title": title,
        "issue": issue,
        "recommendation": recommendation,
        "rationale": rationale,
        "evidence": evidence,
        "related_section": related_section,
    })


def _collect_validation_suggestions(
    validation: Dict[str, Any],
    suggestions: List[Dict[str, Any]],
    seen_keys: set,
) -> None:
    """Translate extraction validator issues into quality and completeness suggestions."""
    for issue in validation.get("issues", []):
        if not isinstance(issue, dict):
            continue
        issue_type = issue.get("issue_type")
        section = str(issue.get("section") or "general")
        message = str(issue.get("message") or "")
        explanation = str(issue.get("explanation") or "")

        if issue_type == "extraction_failure":
            _add_suggestion(
                suggestions, seen_keys,
                category="Extraction / Data Quality",
                priority="high",
                title=f"Check formatting in {section.replace('_', ' ')} section",
                issue=message,
                recommendation=(
                    f"Use a clear standard heading and consistent line-by-line formatting "
                    f"for {section.replace('_', ' ')} so entries are parsed reliably."
                ),
                rationale=explanation,
                evidence={"section": section, "validation_message": message},
                related_section=section,
            )
        elif issue_type == "invalid_date":
            _add_suggestion(
                suggestions, seen_keys,
                category="Extraction / Data Quality",
                priority="high",
                title=f"Verify date range in {section.replace('_', ' ')}",
                issue=message,
                recommendation=(
                    "Review start and end dates to ensure they are accurate, ordered "
                    "chronologically, and formatted clearly (e.g., 'Jan 2023 - Present')."
                ),
                rationale=explanation,
                evidence={"section": section, "validation_message": message},
                related_section=section,
            )
        elif issue_type in {"suspicious_result", "malformed_data"}:
            _add_suggestion(
                suggestions, seen_keys,
                category="Extraction / Data Quality",
                priority="medium",
                title=f"Review suspicious {section.replace('_', ' ')} value",
                issue=message,
                recommendation=(
                    f"Inspect the source text for {section.replace('_', ' ')} to confirm "
                    "no unrelated text, duplicate entry, or formatting artifact is present."
                ),
                rationale=explanation,
                evidence={"section": section, "validation_message": message},
                related_section=section,
            )


def _collect_completeness_suggestions(
    parsed_resume: Dict[str, Any],
    suggestions: List[Dict[str, Any]],
    seen_keys: set,
) -> None:
    """Identify essential missing sections without forcing optional sections."""
    pi = parsed_resume.get("personal_information")
    pi = pi if isinstance(pi, dict) else {}

    if not pi.get("name"):
        _add_suggestion(
            suggestions, seen_keys,
            category="Resume Completeness",
            priority="high",
            title="Ensure candidate name is clearly visible at the top",
            issue="Candidate name was not detected.",
            recommendation="Place your full name on its own line at the top of the resume.",
            rationale="Recruiters and parsers rely on a clear top-level name header.",
            evidence={"personal_information": pi},
            related_section="personal_information",
        )

    if not pi.get("email") and not pi.get("phone"):
        _add_suggestion(
            suggestions, seen_keys,
            category="Resume Completeness",
            priority="high",
            title="Add primary contact information",
            issue="Neither an email address nor a phone number was detected.",
            recommendation="Include a clearly formatted email address and/or phone number in the header.",
            rationale="Contact details are essential for follow-up.",
            evidence={"email": pi.get("email"), "phone": pi.get("phone")},
            related_section="personal_information",
        )

    skills = parsed_resume.get("technical_skills")
    total_skills = (
        sum(len(v) for v in skills.values() if isinstance(v, list))
        if isinstance(skills, dict) else 0
    )
    if total_skills == 0:
        _add_suggestion(
            suggestions, seen_keys,
            category="Resume Completeness",
            priority="high",
            title="Add a clear Technical Skills section",
            issue="No technical skills were detected in the resume.",
            recommendation="List the programming languages, frameworks, and tools you have genuinely used.",
            rationale="Technical skills help both human reviewers and automated parsers understand your stack.",
            evidence={"total_skills": 0},
            related_section="technical_skills",
        )

    edu = parsed_resume.get("education")
    edu = edu if isinstance(edu, dict) else {}
    if not edu.get("entries") and not edu.get("degrees"):
        _add_suggestion(
            suggestions, seen_keys,
            category="Resume Completeness",
            priority="medium",
            title="Include education details if applicable",
            issue="No structured education entries or degrees were extracted.",
            recommendation="Add your degree, field of study, institution, and graduation year under an Education heading.",
            rationale="Education context helps establish academic background.",
            evidence={"education_entries": 0},
            related_section="education",
        )

    exp = parsed_resume.get("experience")
    intern = parsed_resume.get("internships")
    proj = parsed_resume.get("projects")
    has_exp = isinstance(exp, list) and len(exp) > 0
    has_intern = isinstance(intern, list) and len(intern) > 0
    has_proj = isinstance(proj, dict) and bool(proj.get("entries") or proj.get("project_names"))

    if not has_exp and not has_intern and not has_proj:
        _add_suggestion(
            suggestions, seen_keys,
            category="Resume Completeness",
            priority="high",
            title="Add work experience or technical projects",
            issue="No work experience, internships, or projects were detected.",
            recommendation=(
                "Include relevant internships, work roles, or personal/academic projects "
                "describing what you built and which technologies you used."
            ),
            rationale="Practical experience or project evidence is critical to demonstrate applied skills.",
            evidence={"experience_count": 0, "internship_count": 0, "project_count": 0},
            related_section="projects",
        )

    if not pi.get("github") and not pi.get("linkedin") and (total_skills > 0 or has_proj):
        _add_suggestion(
            suggestions, seen_keys,
            category="Resume Completeness",
            priority="low",
            title="Consider adding LinkedIn or GitHub profile links",
            issue="No LinkedIn or GitHub profile URL was detected.",
            recommendation="If you maintain a public GitHub or LinkedIn profile, add the link in your header.",
            rationale="Profile links let reviewers inspect code repositories or professional history directly.",
            evidence={"github": pi.get("github"), "linkedin": pi.get("linkedin")},
            related_section="personal_information",
        )


def _collect_skill_evidence_suggestions(
    skill_analysis: Dict[str, Any],
    suggestions: List[Dict[str, Any]],
    seen_keys: set,
) -> None:
    """Suggest aligning listed skills with project/experience evidence."""
    listed_only = skill_analysis.get("listed_only") or []
    demonstrated_only = skill_analysis.get("demonstrated_only") or []

    if listed_only:
        sample = listed_only[:8]
        _add_suggestion(
            suggestions, seen_keys,
            category="Skill Evidence",
            priority="medium",
            title="Demonstrate listed skills in project or experience descriptions",
            issue=f"{len(listed_only)} skill(s) appear only in the Skills section without supporting usage evidence.",
            recommendation=(
                f"For skills you have genuinely applied (e.g., {', '.join(sample)}), "
                "mention them inside the relevant experience or project bullet points "
                "explaining the task and outcome."
            ),
            rationale="Skills backed by concrete project or work context carry stronger evidence than standalone lists.",
            evidence={"listed_only_skills": listed_only},
            related_section="technical_skills",
        )

    if demonstrated_only:
        sample = demonstrated_only[:8]
        _add_suggestion(
            suggestions, seen_keys,
            category="Skill Evidence",
            priority="low",
            title="Add demonstrated skills to the Technical Skills section",
            issue=f"{len(demonstrated_only)} skill(s) were used in experience or projects but omitted from Technical Skills.",
            recommendation=(
                f"Consider adding {', '.join(sample)} to your Technical Skills summary "
                "so they are easy to scan at a glance."
            ),
            rationale="Listing skills you already demonstrated ensures consistency across resume sections.",
            evidence={"demonstrated_only_skills": demonstrated_only},
            related_section="technical_skills",
        )


def _collect_project_suggestions(
    parsed_resume: Dict[str, Any],
    suggestions: List[Dict[str, Any]],
    seen_keys: set,
) -> None:
    """Identify project entries missing descriptions, technologies, or links."""
    proj = parsed_resume.get("projects")
    if not isinstance(proj, dict):
        return
    entries = proj.get("entries")
    if not isinstance(entries, list) or not entries:
        return

    missing_desc = []
    missing_tech = []
    missing_links = []
    brief_desc = []

    for entry in entries:
        if not isinstance(entry, dict):
            continue
        title = str(entry.get("title") or "Untitled Project")
        desc = str(entry.get("description") or "").strip()
        techs = entry.get("technologies") if isinstance(entry.get("technologies"), list) else []
        has_link = bool(entry.get("github_link") or entry.get("live_link") or entry.get("links"))

        if not desc:
            missing_desc.append(title)
        elif len(desc.split()) < 8:
            brief_desc.append(title)
        if not techs:
            missing_tech.append(title)
        if not has_link:
            missing_links.append(title)

    if missing_desc:
        _add_suggestion(
            suggestions, seen_keys,
            category="Project Improvements",
            priority="high",
            title="Add descriptions for projects missing details",
            issue=f"Project(s) missing descriptions: {', '.join(missing_desc)}.",
            recommendation=(
                "For each project, add 1–3 bullets describing the problem you solved, "
                "your implementation, the technologies used, and any real outcome."
            ),
            rationale="Project titles alone do not show your technical contribution.",
            evidence={"projects_without_description": missing_desc},
            related_section="projects",
        )

    if brief_desc:
        _add_suggestion(
            suggestions, seen_keys,
            category="Project Improvements",
            priority="medium",
            title="Expand brief project descriptions with concrete details",
            issue=f"Project(s) have very short descriptions: {', '.join(brief_desc)}.",
            recommendation=(
                "Clarify what you built, which technologies or methods you applied, "
                "and any verifiable result or scope where applicable."
            ),
            rationale="Clear task-technology-outcome details make project work easier to evaluate.",
            evidence={"brief_projects": brief_desc},
            related_section="projects",
        )

    if missing_tech:
        _add_suggestion(
            suggestions, seen_keys,
            category="Project Improvements",
            priority="medium",
            title="Specify technologies used in each project",
            issue=f"No recognized technologies extracted for: {', '.join(missing_tech)}.",
            recommendation="Include a 'Technologies:' line or mention the languages, frameworks, and databases used.",
            rationale="Explicit technology tags help match projects to technical requirements.",
            evidence={"projects_without_technologies": missing_tech},
            related_section="projects",
        )

    if missing_links:
        _add_suggestion(
            suggestions, seen_keys,
            category="Project Improvements",
            priority="low",
            title="Add repository or live demo links where available",
            issue=f"No GitHub or live link found for: {', '.join(missing_links)}.",
            recommendation="If the project is public or deployed, include a GitHub or live demo URL.",
            rationale="Links allow reviewers to inspect real code or running demos.",
            evidence={"projects_without_links": missing_links},
            related_section="projects",
        )


def _collect_experience_suggestions(
    parsed_resume: Dict[str, Any],
    suggestions: List[Dict[str, Any]],
    seen_keys: set,
) -> None:
    """Identify experience/internship entries with incomplete details or no impact bullets."""
    all_entries: List[Dict[str, Any]] = []
    for key in ("experience", "internships"):
        val = parsed_resume.get(key)
        if isinstance(val, list):
            all_entries.extend(e for e in val if isinstance(e, dict))

    if not all_entries:
        return

    missing_bullets = []
    no_outcome_bullets = []
    missing_org_or_dates = []

    for entry in all_entries:
        label = f"{entry.get('job_title') or 'Role'} @ {entry.get('organization') or 'Unknown'}"
        resps = entry.get("responsibilities") if isinstance(entry.get("responsibilities"), list) else []
        achs = entry.get("achievements") if isinstance(entry.get("achievements"), list) else []

        if not entry.get("organization") or not entry.get("start_date") or not entry.get("end_date"):
            missing_org_or_dates.append(label)
        if not resps and not achs:
            missing_bullets.append(label)
        elif resps and not achs:
            no_outcome_bullets.append(label)

    if missing_org_or_dates:
        _add_suggestion(
            suggestions, seen_keys,
            category="Experience Improvements",
            priority="high",
            title="Complete organization names and employment dates",
            issue=f"Incomplete organization or date metadata for: {', '.join(missing_org_or_dates)}.",
            recommendation="Format each role header clearly with job title, organization name, and start–end dates.",
            rationale="Accurate organization and date ranges are required for timeline and experience verification.",
            evidence={"incomplete_entries": missing_org_or_dates},
            related_section="experience",
        )

    if missing_bullets:
        _add_suggestion(
            suggestions, seen_keys,
            category="Experience Improvements",
            priority="high",
            title="Add responsibility bullets to experience entries",
            issue=f"No responsibility or achievement bullets found for: {', '.join(missing_bullets)}.",
            recommendation=(
                "Describe your actual tasks, systems built, and technologies used "
                "using clear action-oriented bullet points."
            ),
            rationale="Role titles alone do not convey scope or technical contributions.",
            evidence={"entries_without_bullets": missing_bullets},
            related_section="experience",
        )

    if no_outcome_bullets:
        _add_suggestion(
            suggestions, seen_keys,
            category="Experience Improvements",
            priority="medium",
            title="Highlight measurable outcomes or results in experience bullets",
            issue=f"No outcome or achievement indicators detected in: {', '.join(no_outcome_bullets)}.",
            recommendation=(
                "Where accurate and verifiable, include the real impact of your work "
                "(e.g., latency reduced, users served, processes automated, or deliverables completed)."
            ),
            rationale="Outcome-focused descriptions clarify the value of your engineering contributions.",
            evidence={"entries_without_outcomes": no_outcome_bullets},
            related_section="experience",
        )


def _collect_jd_suggestions(
    job_match: Dict[str, Any],
    suggestions: List[Dict[str, Any]],
    seen_keys: set,
) -> None:
    """Generate honest, evidence-based suggestions from Phase 7.3 job_match output."""
    listed_only = job_match.get("matched_listed_only")
    if isinstance(listed_only, list) and listed_only:
        _add_suggestion(
            suggestions, seen_keys,
            category="JD-Specific Improvements",
            priority="high",
            title="Add project or work evidence for JD-matched listed skills",
            issue=f"Target role requires {', '.join(listed_only)}, which are only listed in Skills.",
            recommendation=(
                f"If you have hands-on experience with {', '.join(listed_only)}, "
                "highlight specific projects or work tasks where you used them."
            ),
            rationale="Demonstrated usage in work or projects carries stronger alignment than skill lists alone.",
            evidence={"matched_listed_only": listed_only},
            related_section="technical_skills",
        )

    missing = job_match.get("missing_requirements")
    if isinstance(missing, list) and missing:
        _add_suggestion(
            suggestions, seen_keys,
            category="JD-Specific Improvements",
            priority="high",
            title="Address missing technical requirements for the target role",
            issue=f"No evidence found for target role requirements: {', '.join(missing)}.",
            recommendation=(
                "Check whether any of these skills were omitted or phrased differently. "
                "For genuine gaps, consider building a small project or gaining hands-on "
                "experience rather than listing skills you have not used."
            ),
            rationale="Honest gap identification helps prioritize learning and accurate resume tailoring.",
            evidence={"missing_requirements": missing},
            related_section="technical_skills",
        )

    exp_cmp = job_match.get("experience_comparison")
    if isinstance(exp_cmp, dict) and exp_cmp.get("status") == "cannot_determine":
        _add_suggestion(
            suggestions, seen_keys,
            category="JD-Specific Improvements",
            priority="medium",
            title="Clarify employment dates for experience requirement check",
            issue=str(exp_cmp.get("explanation") or "Experience duration could not be verified."),
            recommendation="Ensure all relevant roles and internships include clear start and end dates.",
            rationale="Complete dates allow accurate comparison against experience requirements.",
            evidence=exp_cmp,
            related_section="experience",
        )


def generate_resume_suggestions(
    parsed_resume: Dict[str, Any],
    job_match: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Generate prioritized, evidence-based resume improvement suggestions.

    Args:
        parsed_resume: Dictionary returned by parse_resume().
        job_match: Optional dictionary returned by analyze_job_match().

    Returns:
        Structured dictionary with suggestions, total_suggestions,
        priority_distribution, category_distribution, summary, and warnings.
    """
    if not isinstance(parsed_resume, dict) or not parsed_resume:
        raise ResumeSuggestionError("Parsed resume must be a non-empty dictionary.")

    suggestions: List[Dict[str, Any]] = []
    seen_keys: set = set()
    warnings: List[str] = []

    try:
        validation = validate_extraction(parsed_resume)
        _collect_validation_suggestions(validation, suggestions, seen_keys)
    except ExtractionValidationError as err:
        warnings.append(f"Extraction validation skipped: {err}")
    except Exception as err:
        warnings.append(f"Extraction validation degraded: {err}")

    try:
        skill_analysis = analyze_skills(parsed_resume)
        _collect_skill_evidence_suggestions(skill_analysis, suggestions, seen_keys)
    except SkillAnalysisError as err:
        warnings.append(f"Skill analysis skipped: {err}")
    except Exception as err:
        warnings.append(f"Skill analysis degraded: {err}")

    _collect_completeness_suggestions(parsed_resume, suggestions, seen_keys)
    _collect_project_suggestions(parsed_resume, suggestions, seen_keys)
    _collect_experience_suggestions(parsed_resume, suggestions, seen_keys)

    if job_match is not None:
        if isinstance(job_match, dict):
            _collect_jd_suggestions(job_match, suggestions, seen_keys)
        else:
            warnings.append("Optional job_match input was ignored because it is not a dictionary.")

    # Sort by priority (high -> medium -> low) and re-number suggestion IDs cleanly.
    suggestions.sort(key=lambda item: _PRIORITY_ORDER.get(item["priority"], 3))
    for idx, item in enumerate(suggestions, start=1):
        item["suggestion_id"] = f"SUG-{idx:03d}"

    priority_dist = {"high": 0, "medium": 0, "low": 0}
    category_dist: Dict[str, int] = defaultdict(int)
    for item in suggestions:
        p = item["priority"]
        if p in priority_dist:
            priority_dist[p] += 1
        category_dist[item["category"]] += 1

    total = len(suggestions)
    summary = (
        f"Generated {total} actionable suggestion(s): "
        f"{priority_dist['high']} high, {priority_dist['medium']} medium, "
        f"and {priority_dist['low']} low priority."
    )

    return {
        "suggestions": suggestions,
        "total_suggestions": total,
        "priority_distribution": priority_dist,
        "category_distribution": dict(sorted(category_dist.items())),
        "summary": summary,
        "warnings": warnings,
    }
