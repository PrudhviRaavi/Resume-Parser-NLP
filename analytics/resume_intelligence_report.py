"""
Resume Intelligence Report Generator (Phase 9.5).

Combines semantic skill intelligence, certification & achievement intelligence,
resume quality & evidence intelligence, and optional explainable job matching
into structured JSON-compatible and Markdown intelligence reports.
"""

from typing import Any, Dict, List, Optional

from analytics.achievement_analyzer import analyze_certifications_and_achievements
from analytics.explainable_job_matcher import explain_job_match
from analytics.extraction_validator import validate_extraction
from analytics.resume_quality_analyzer import analyze_resume_quality
from analytics.semantic_skill_analyzer import analyze_semantic_skills


class IntelligenceReportError(Exception):
    """Raised when intelligence report generation input is invalid."""


def generate_intelligence_report(
    parsed_resume: Dict[str, Any],
    job_description: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate a complete, evidence-backed Resume Intelligence Report.
    """
    if not isinstance(parsed_resume, dict) or not parsed_resume:
        raise IntelligenceReportError("parsed_resume must be a non-empty dictionary.")

    semantic = analyze_semantic_skills(parsed_resume)
    ach_intel = analyze_certifications_and_achievements(parsed_resume)
    quality = analyze_resume_quality(parsed_resume)
    validation = validate_extraction(parsed_resume)

    job_match: Optional[Dict[str, Any]] = None
    if isinstance(job_description, str) and job_description.strip():
        job_match = explain_job_match(parsed_resume, job_description)

    personal = parsed_resume.get("personal_information") or {}
    sections_dict = parsed_resume.get("sections") or {}
    detected_sections = [
        k for k, v in sections_dict.items() if k != "other" and str(v or "").strip()
    ] if isinstance(sections_dict, dict) else []

    candidate_profile_summary = {
        "name": personal.get("name"),
        "email": personal.get("email"),
        "phone": personal.get("phone"),
        "location": personal.get("location"),
        "links": personal.get("links") if isinstance(personal.get("links"), list) else [],
        "sections_detected": detected_sections,
    }

    raw_edu = parsed_resume.get("education")
    education_summary = (
        raw_edu.get("entries", []) if isinstance(raw_edu, dict)
        else (raw_edu if isinstance(raw_edu, list) else [])
    )
    exp_list = parsed_resume.get("experience") if isinstance(parsed_resume.get("experience"), list) else []
    raw_intern = parsed_resume.get("internships")
    intern_list = (
        raw_intern.get("entries", []) if isinstance(raw_intern, dict)
        else (raw_intern if isinstance(raw_intern, list) else [])
    )
    raw_proj = parsed_resume.get("projects")
    proj_list = (
        raw_proj.get("entries", []) if isinstance(raw_proj, dict)
        else (raw_proj if isinstance(raw_proj, list) else [])
    )

    recommendations: List[str] = list(quality.get("evidence_based_recommendations") or [])
    if job_match:
        for gap in job_match.get("gap_analysis", {}).get("actionable_gaps", []):
            if gap not in recommendations:
                recommendations.append(gap)

    warnings: List[str] = []
    for issue in validation.get("issues", []):
        if isinstance(issue, dict):
            msg = issue.get("message") or str(issue)
        else:
            msg = str(issue)
        if msg:
            warnings.append(msg)

    return {
        "candidate_profile_summary": candidate_profile_summary,
        "education_summary": education_summary,
        "experience_and_internships_summary": {
            "experience": exp_list,
            "internships": intern_list,
        },
        "projects_summary": proj_list,
        "technical_skills_and_evidence_map": semantic,
        "certifications_and_achievements": ach_intel,
        "resume_quality_assessment": quality,
        "job_match_and_gap_analysis": job_match,
        "improvement_recommendations": recommendations,
        "extraction_warnings_and_limitations": {
            "validation_status": validation.get("validation_status"),
            "warnings": warnings,
            "limitations": [
                "Analysis is strictly limited to deterministic local NLP extraction from the provided resume text.",
                "Missing fields are reported as absent rather than inferred or fabricated.",
                "Scores do not predict hiring outcomes or guarantee ATS ranking.",
            ],
        },
    }


def render_intelligence_markdown(report: Dict[str, Any]) -> str:
    """
    Render a generated Resume Intelligence Report dictionary as readable Markdown.
    """
    if not isinstance(report, dict) or "candidate_profile_summary" not in report:
        raise IntelligenceReportError("Invalid intelligence report dictionary.")

    prof = report["candidate_profile_summary"]
    edu = report.get("education_summary") or []
    exp_int = report.get("experience_and_internships_summary") or {}
    exps = exp_int.get("experience") or []
    interns = exp_int.get("internships") or []
    projs = report.get("projects_summary") or []
    skills = report.get("technical_skills_and_evidence_map") or {}
    certs_ach = report.get("certifications_and_achievements") or {}
    quality = report.get("resume_quality_assessment") or {}
    jd_match = report.get("job_match_and_gap_analysis")
    recs = report.get("improvement_recommendations") or []
    warn_block = report.get("extraction_warnings_and_limitations") or {}

    lines: List[str] = ["# Resume Intelligence Report", ""]

    lines.append("## 1. Candidate Profile Summary")
    lines.append(f"- **Name:** {prof.get('name') or 'Not extracted'}")
    lines.append(f"- **Email:** {prof.get('email') or 'Not extracted'}")
    lines.append(f"- **Phone:** {prof.get('phone') or 'Not extracted'}")
    lines.append(f"- **Location:** {prof.get('location') or 'Not extracted'}")
    lines.append(f"- **Sections Detected:** {', '.join(prof.get('sections_detected') or []) or 'None'}")
    lines.append("")

    lines.append("## 2. Education Summary")
    if edu:
        for e in edu:
            deg = e.get("degree") or "Degree not specified"
            field = e.get("field_of_study") or e.get("field") or ""
            inst = e.get("institution") or "Institution not specified"
            lines.append(f"- {deg}{(' in ' + field) if field else ''} — {inst}")
    else:
        lines.append("- No education entries extracted.")
    lines.append("")

    lines.append("## 3. Experience and Internships Summary")
    if exps:
        for ex in exps:
            title = ex.get("job_title") or ex.get("title") or "Role not specified"
            org = ex.get("organization") or "Organization not specified"
            lines.append(f"- **Experience:** {title} at {org} ({ex.get('start_date') or '?'} - {ex.get('end_date') or '?'})")
    if interns:
        for it in interns:
            title = it.get("job_title") or it.get("title") or "Intern role"
            org = it.get("organization") or "Organization not specified"
            lines.append(f"- **Internship:** {title} at {org}")
    if not exps and not interns:
        lines.append("- No experience or internship entries extracted.")
    lines.append("")

    lines.append("## 4. Projects Summary")
    if projs:
        for p in projs:
            lines.append(f"- **{p.get('title') or 'Untitled Project'}**: {p.get('description') or 'No description'}")
    else:
        lines.append("- No project entries extracted.")
    lines.append("")

    lines.append("## 5. Technical Skills & Evidence Map")
    lines.append(f"- **Total Unique Skills:** {skills.get('total_unique_skills', 0)}")
    for sk in skills.get("skills", [])[:20]:
        lines.append(
            f"- {sk.get('skill')} ({sk.get('semantic_category')}) — Status: `{sk.get('status')}`, Sections: {', '.join(sk.get('sections') or [])}"
        )
    lines.append("")

    lines.append("## 6. Certifications and Achievements")
    certs = certs_ach.get("certifications") or {}
    achs = certs_ach.get("achievements") or {}
    lines.append(f"- **Certifications Extracted:** {certs.get('total', 0)}")
    for c in certs.get("entries", []):
        lines.append(f"  - {c.get('name')} (Issuer: {c.get('issuing_organization') or 'Not specified'}, Date: {c.get('issue_date') or 'Not specified'})")
    lines.append(f"- **Achievements Extracted:** {achs.get('total', 0)} (Quantified: {achs.get('quantified_count', 0)})")
    lines.append("")

    lines.append("## 7. Resume Quality Assessment")
    lines.append(f"- **Overall Quality Score:** {quality.get('overall_quality_score', 0.0)} / 100")
    for dim, val in (quality.get("dimension_scores") or {}).items():
        lines.append(f"  - `{dim}`: {val}")
    lines.append("")

    lines.append("## 8. Job Match and Gap Analysis")
    if jd_match:
        lines.append(f"- **Overall Match Score:** {jd_match.get('overall_match_score', 0.0)} / 100")
        for dim, val in (jd_match.get("dimension_scores") or {}).items():
            lines.append(f"  - `{dim}`: {val}")
    else:
        lines.append("- No job description provided for matching.")
    lines.append("")

    lines.append("## 9. Improvement Recommendations")
    if recs:
        for r in recs:
            lines.append(f"- {r}")
    else:
        lines.append("- No critical improvements flagged.")
    lines.append("")

    lines.append("## 10. Extraction Warnings and Limitations")
    lines.append(f"- **Validation Status:** {warn_block.get('validation_status')}")
    for w in warn_block.get("warnings", []):
        lines.append(f"- Warning: {w}")
    for lim in warn_block.get("limitations", []):
        lines.append(f"- Limitation: {lim}")
    lines.append("")

    return "\n".join(lines)
