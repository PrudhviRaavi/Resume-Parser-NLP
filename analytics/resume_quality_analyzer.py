"""
Resume Quality & Evidence Intelligence (Phase 9.4).

Evaluates extracted resume quality across 10 independent dimensions using
evidence from extraction validation, semantic skill analysis, achievement
analysis, and date/content consistency checks.
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from analytics.achievement_analyzer import analyze_certifications_and_achievements
from analytics.extraction_validator import validate_extraction
from analytics.resume_suggestions import generate_resume_suggestions
from analytics.semantic_skill_analyzer import analyze_semantic_skills


class ResumeQualityError(Exception):
    """Raised when resume quality analysis input is invalid."""


QUALITY_DIMENSION_WEIGHTS: Dict[str, float] = {
    "completeness": 0.14,
    "section_organization": 0.08,
    "skill_evidence_quality": 0.14,
    "project_description_quality": 0.12,
    "experience_description_quality": 0.14,
    "achievement_evidence": 0.12,
    "certification_completeness": 0.06,
    "date_consistency": 0.08,
    "duplicate_content": 0.06,
    "unsupported_or_ambiguous_claims": 0.06,
}

_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")


def _extract_year_bounds(text: str) -> Optional[Tuple[int, int]]:
    years = [int(y) for y in _YEAR_RE.findall(str(text or ""))]
    if not years:
        return None
    if len(years) == 1:
        return years[0], years[0]
    return years[0], years[-1]


def analyze_resume_quality(parsed_resume: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate resume quality and evidence strength across 10 dimensions.
    """
    if not isinstance(parsed_resume, dict) or not parsed_resume:
        raise ResumeQualityError("parsed_resume must be a non-empty dictionary.")

    validation = validate_extraction(parsed_resume)
    semantic = analyze_semantic_skills(parsed_resume)
    ach_intel = analyze_certifications_and_achievements(parsed_resume)
    suggestions = generate_resume_suggestions(parsed_resume)

    findings: Dict[str, List[str]] = {k: [] for k in QUALITY_DIMENSION_WEIGHTS}

    # 1. Completeness
    personal = parsed_resume.get("personal_information") or {}
    has_name = bool(personal.get("name"))
    has_email = bool(personal.get("email"))
    has_phone = bool(personal.get("phone"))
    has_edu = bool(parsed_resume.get("education"))
    has_skills = semantic.get("total_unique_skills", 0) > 0
    exp_entries = parsed_resume.get("experience") if isinstance(parsed_resume.get("experience"), list) else []
    raw_proj = parsed_resume.get("projects")
    if isinstance(raw_proj, dict):
        proj_entries = raw_proj.get("entries") if isinstance(raw_proj.get("entries"), list) else []
    elif isinstance(raw_proj, list):
        proj_entries = raw_proj
    else:
        proj_entries = []
    raw_intern = parsed_resume.get("internships")
    if isinstance(raw_intern, dict):
        intern_entries = raw_intern.get("entries") if isinstance(raw_intern.get("entries"), list) else []
    elif isinstance(raw_intern, list):
        intern_entries = raw_intern
    else:
        intern_entries = []
    has_practical = bool(exp_entries or proj_entries or intern_entries)

    comp_checks = [
        ("name", has_name),
        ("email", has_email),
        ("phone", has_phone),
        ("education", has_edu),
        ("skills", has_skills),
        ("experience/projects/internships", has_practical),
    ]
    comp_score = round((sum(1 for _, ok in comp_checks if ok) / len(comp_checks)) * 100.0, 2)
    missing_comp = [label for label, ok in comp_checks if not ok]
    if missing_comp:
        findings["completeness"].append(f"Missing core resume elements: {', '.join(missing_comp)}.")
    else:
        findings["completeness"].append("All core personal, education, skill, and practical sections are present.")

    # 2. Section organization
    sections_dict = parsed_resume.get("sections")
    if isinstance(sections_dict, dict):
        sec_count = sum(1 for k, v in sections_dict.items() if k != "other" and str(v or "").strip())
    else:
        sections_detected = parsed_resume.get("sections_detected")
        sec_count = len(sections_detected) if isinstance(sections_detected, list) else 0
    if sec_count >= 4:
        sec_score = 100.0
        findings["section_organization"].append(f"Detected {sec_count} structured resume sections.")
    elif sec_count >= 2:
        sec_score = 70.0
        findings["section_organization"].append(f"Detected {sec_count} sections; adding clear headings improves structure.")
    else:
        sec_score = 35.0
        findings["section_organization"].append("Few or no standard section headings detected.")

    # 3. Skill evidence quality
    total_sk = semantic.get("total_unique_skills", 0)
    sk_list = semantic.get("skills") or []
    demonstrated_sk = [s for s in sk_list if s.get("is_demonstrated")]
    listed_only_sk = [s for s in sk_list if s.get("status") == "listed_only"]
    if total_sk > 0:
        skill_ev_score = round((len(demonstrated_sk) / total_sk) * 100.0, 2)
        if listed_only_sk:
            names = [s.get("skill", "") for s in listed_only_sk[:8]]
            findings["skill_evidence_quality"].append(
                f"{len(listed_only_sk)} of {total_sk} skills are listed without project/experience usage evidence: {', '.join(names)}."
            )
        else:
            findings["skill_evidence_quality"].append("All extracted skills are backed by project, internship, or work evidence.")
    else:
        skill_ev_score = 0.0
        findings["skill_evidence_quality"].append("No technical skills extracted.")

    # 4. Project description quality
    if proj_entries:
        rich_proj = 0
        for p in proj_entries:
            if not isinstance(p, dict):
                continue
            desc = str(p.get("description") or "")
            techs = p.get("technologies") or []
            if len(desc.split()) >= 6 or techs:
                rich_proj += 1
        proj_score = round((rich_proj / len(proj_entries)) * 100.0, 2)
        if rich_proj < len(proj_entries):
            findings["project_description_quality"].append(
                f"{len(proj_entries) - rich_proj} project(s) have minimal description or missing technology details."
            )
        else:
            findings["project_description_quality"].append(
                f"All {len(proj_entries)} project(s) include meaningful descriptions or technology context."
            )
    else:
        proj_score = 40.0 if exp_entries else 10.0
        findings["project_description_quality"].append("No dedicated project entries extracted.")

    # 5. Experience description quality (considers internships if no full-time experience)
    work_items = exp_entries if exp_entries else intern_entries
    if work_items:
        well_described = 0
        for item in work_items:
            if not isinstance(item, dict):
                continue
            has_role = bool(item.get("job_title") or item.get("title") or item.get("role"))
            has_org = bool(item.get("organization") or item.get("company"))
            resps = item.get("responsibilities") if isinstance(item.get("responsibilities"), list) else []
            achs_item = item.get("achievements") if isinstance(item.get("achievements"), list) else []
            desc = str(item.get("description") or item.get("summary") or "")
            if has_role and (has_org or resps or achs_item or len(desc.split()) >= 5):
                well_described += 1
        exp_desc_score = round((well_described / len(work_items)) * 100.0, 2)
        if well_described < len(work_items):
            findings["experience_description_quality"].append(
                f"{len(work_items) - well_described} experience/internship entry lacks complete role, organization, or description detail."
            )
        else:
            findings["experience_description_quality"].append(
                f"All {len(work_items)} experience/internship entries include role and context details."
            )
    else:
        exp_desc_score = 35.0 if proj_entries else 10.0
        findings["experience_description_quality"].append("No work experience or internship entries extracted.")

    # 6. Achievement evidence
    achs = ach_intel.get("achievements") or {}
    ach_total = achs.get("total", 0)
    ach_quant = achs.get("quantified_count", 0)
    if ach_total > 0:
        quant_ratio = ach_quant / ach_total
        ach_score = round(min(100.0, 45.0 + quant_ratio * 55.0), 2)
        findings["achievement_evidence"].append(
            f"Found {ach_total} achievement/impact statement(s), {ach_quant} with quantified metrics."
        )
    else:
        ach_score = 20.0
        findings["achievement_evidence"].append("No explicit or measurable achievement statements detected.")

    # 7. Certification completeness
    certs = ach_intel.get("certifications") or {}
    cert_total = certs.get("total", 0)
    incomplete_certs = certs.get("incomplete_certifications") or []
    if cert_total > 0:
        complete_c = cert_total - len(incomplete_certs)
        cert_comp_score = round((complete_c / cert_total) * 100.0, 2)
        if incomplete_certs:
            findings["certification_completeness"].append(
                f"{len(incomplete_certs)} of {cert_total} certification(s) are missing issuer or date metadata."
            )
        else:
            findings["certification_completeness"].append("All listed certifications include issuer and date details.")
    else:
        cert_comp_score = 80.0
        findings["certification_completeness"].append("No certifications listed (neutral baseline applied).")

    # 8. Date consistency
    date_issues: List[str] = []
    for idx, item in enumerate(exp_entries + intern_entries):
        if not isinstance(item, dict):
            continue
        start_d = str(item.get("start_date") or "").strip()
        end_d = str(item.get("end_date") or "").strip()
        dr = item.get("date_range") or item.get("duration") or (f"{start_d} - {end_d}".strip(" -") if (start_d or end_d) else "")
        if not dr:
            date_issues.append(f"Entry #{idx + 1} is missing a date range.")
        else:
            s_bounds = _extract_year_bounds(start_d) if start_d else None
            e_bounds = _extract_year_bounds(end_d) if end_d else None
            if s_bounds and e_bounds and e_bounds[1] < s_bounds[0]:
                date_issues.append(f"Reversed year range detected in '{start_d} - {end_d}'.")
            elif isinstance(dr, str):
                bounds = _extract_year_bounds(dr)
                if bounds and bounds[1] < bounds[0]:
                    date_issues.append(f"Reversed year range detected in '{dr}'.")
    if date_issues:
        date_score = max(20.0, round(100.0 - 25.0 * len(date_issues), 2))
        findings["date_consistency"].extend(date_issues)
    else:
        date_score = 100.0
        findings["date_consistency"].append("No date range inconsistencies or reversed years detected.")

    # 9. Duplicate content
    dup_ach = achs.get("duplicate_achievements") or []
    overlap_sk = semantic.get("overlap_and_redundancy") or []
    dup_penalty = len(dup_ach) * 20.0 + len(overlap_sk) * 5.0
    dup_score = max(30.0, round(100.0 - dup_penalty, 2))
    if dup_ach:
        findings["duplicate_content"].append(f"Detected {len(dup_ach)} duplicate achievement statement(s).")
    if overlap_sk:
        findings["duplicate_content"].append(f"Detected {len(overlap_sk)} overlapping skill ecosystem note(s).")
    if not dup_ach and not overlap_sk:
        findings["duplicate_content"].append("No duplicate achievements or redundant entries detected.")

    # 10. Unsupported or ambiguous claims
    unclear = achs.get("unclear_statements") or []
    missing_ctx = achs.get("missing_measurable_context") or []
    ambig_count = len(listed_only_sk) + len(unclear) + len(missing_ctx)
    ambig_score = max(20.0, round(100.0 - min(80.0, ambig_count * 10.0), 2))
    if unclear:
        findings["unsupported_or_ambiguous_claims"].append(
            f"{len(unclear)} short/unclear achievement statement(s) need clearer context."
        )
    if missing_ctx:
        findings["unsupported_or_ambiguous_claims"].append(
            f"{len(missing_ctx)} achievement statement(s) lack measurable outcome metrics."
        )
    if listed_only_sk:
        findings["unsupported_or_ambiguous_claims"].append(
            f"{len(listed_only_sk)} listed skill(s) lack supporting project or experience evidence."
        )
    if not findings["unsupported_or_ambiguous_claims"]:
        findings["unsupported_or_ambiguous_claims"].append("Claims and skills are well-supported by resume evidence.")

    dimension_scores = {
        "completeness": comp_score,
        "section_organization": sec_score,
        "skill_evidence_quality": skill_ev_score,
        "project_description_quality": proj_score,
        "experience_description_quality": exp_desc_score,
        "achievement_evidence": ach_score,
        "certification_completeness": cert_comp_score,
        "date_consistency": date_score,
        "duplicate_content": dup_score,
        "unsupported_or_ambiguous_claims": ambig_score,
    }

    overall_quality_score = round(
        sum(dimension_scores[k] * QUALITY_DIMENSION_WEIGHTS[k] for k in QUALITY_DIMENSION_WEIGHTS),
        2,
    )

    recommendations: List[str] = []
    for dim, dim_score in sorted(dimension_scores.items(), key=lambda x: x[1]):
        if dim_score < 85.0 and findings[dim]:
            recommendations.append(f"[{dim}] {findings[dim][0]}")
    for s in suggestions.get("suggestions", [])[:3]:
        msg = s.get("suggestion") if isinstance(s, dict) else str(s)
        if msg and msg not in recommendations:
            recommendations.append(msg)

    return {
        "overall_quality_score": overall_quality_score,
        "dimension_scores": dimension_scores,
        "dimension_weights": dict(QUALITY_DIMENSION_WEIGHTS),
        "findings_by_dimension": findings,
        "validation_status": validation.get("validation_status"),
        "evidence_based_recommendations": recommendations,
        "disclaimer": (
            "Quality scores measure structural completeness and evidence backing in extracted resume text. "
            "They do not reward length over substance, predict hiring outcomes, or guarantee ATS performance."
        ),
    }
