"""
Explainable Job Matching Engine (Phase 9.3).

Extends the Phase 7 job matcher with structured JD requirement parsing
(mandatory vs preferred skills, experience, education, certifications,
responsibilities), semantic/related skill evidence mapping, per-dimension
scoring with documented weights, and grounded gap analysis.
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from analytics.achievement_analyzer import analyze_certifications_and_achievements
from analytics.job_matcher import JobMatchError, analyze_job_match
from analytics.semantic_skill_analyzer import (
    SKILL_RELATIONSHIPS,
    analyze_semantic_skills,
)
from modules.education_extractor import extract_degrees
from modules.skill_extractor import extract_technical_skills


class ExplainableJobMatchError(Exception):
    """Raised when explainable job matching input is invalid."""


DIMENSION_WEIGHTS: Dict[str, float] = {
    "technical_skill_match": 0.45,
    "experience_relevance": 0.25,
    "education_relevance": 0.10,
    "certification_relevance": 0.10,
    "project_evidence": 0.10,
}

_PREFERRED_LINE_RE = re.compile(
    r"\b(?:preferred|nice\s+to\s+have|bonus|plus|optional|desirable|good\s+to\s+have)\b",
    re.IGNORECASE,
)
_MANDATORY_LINE_RE = re.compile(
    r"\b(?:required|must\s+have|mandatory|minimum\s+qualifications|essential)\b",
    re.IGNORECASE,
)
_CERT_LINE_RE = re.compile(
    r"\b(?:certified|certification|certificate|aws\s+certified|cka|ckad|pmp|comptia|scrum\s+master|azure\s+fundamentals)\b",
    re.IGNORECASE,
)
_RESP_LINE_RE = re.compile(
    r"\b(?:responsibilit|develop|design|build|maintain|deploy|collaborate|architect|implement|optimize|test|lead)\b",
    re.IGNORECASE,
)


def _flatten_extracted_skills(jd_text: str) -> List[str]:
    if not jd_text or not jd_text.strip():
        return []
    skills_dict = extract_technical_skills(jd_text) or {}
    seen: set = set()
    ordered: List[str] = []
    for cat_skills in skills_dict.values():
        if isinstance(cat_skills, list):
            for sk in cat_skills:
                low = sk.lower()
                if low not in seen:
                    seen.add(low)
                    ordered.append(sk)
    return ordered


def _parse_jd_requirements(job_description: str) -> Dict[str, Any]:
    lines = [ln.strip() for ln in job_description.splitlines() if ln.strip()]
    mandatory_lines: List[str] = []
    preferred_lines: List[str] = []
    cert_mentions: List[str] = []
    responsibilities: List[str] = []

    mode = "mandatory"
    for ln in lines:
        if _PREFERRED_LINE_RE.search(ln):
            mode = "preferred"
            preferred_lines.append(ln)
        elif _MANDATORY_LINE_RE.search(ln):
            mode = "mandatory"
            mandatory_lines.append(ln)
        elif mode == "preferred":
            preferred_lines.append(ln)
        else:
            mandatory_lines.append(ln)

        if _CERT_LINE_RE.search(ln):
            cert_mentions.append(re.sub(r"^[•●▪◦‣*+\-\s]+", "", ln).strip())
        if _RESP_LINE_RE.search(ln) and len(ln.split()) >= 4:
            responsibilities.append(re.sub(r"^[•●▪◦‣*+\-\s]+", "", ln).strip())

    all_jd_skills = _flatten_extracted_skills(job_description)
    pref_skills_set = {s.lower() for s in _flatten_extracted_skills("\n".join(preferred_lines))}
    mand_skills_set = {s.lower() for s in _flatten_extracted_skills("\n".join(mandatory_lines))}

    mandatory_skills: List[str] = []
    preferred_skills: List[str] = []
    for sk in all_jd_skills:
        low = sk.lower()
        if low in pref_skills_set and low not in mand_skills_set:
            preferred_skills.append(sk)
        else:
            mandatory_skills.append(sk)

    degrees = extract_degrees(job_description)

    return {
        "mandatory_skills": mandatory_skills,
        "preferred_skills": preferred_skills,
        "education_requirements": degrees,
        "certification_requirements": cert_mentions[:6],
        "responsibilities_and_tools": responsibilities[:8],
    }


def _find_related_resume_skills(target_skill: str, resume_skills_lower: Dict[str, str]) -> List[str]:
    """Find related skills present in the resume using SKILL_RELATIONSHIPS."""
    target_low = target_skill.lower()
    related: List[str] = []

    for canon, info in SKILL_RELATIONSHIPS.items():
        canon_low = canon.lower()
        group = {canon_low} | {r.lower() for r in info.get("related", [])}
        if target_low in group:
            for member in group:
                if member != target_low and member in resume_skills_lower:
                    related.append(resume_skills_lower[member])
    return sorted(set(related))


def explain_job_match(
    parsed_resume: Dict[str, Any],
    job_description: str,
) -> Dict[str, Any]:
    """
    Perform explainable, evidence-backed job matching against a parsed resume.
    """
    if not isinstance(parsed_resume, dict) or not parsed_resume:
        raise ExplainableJobMatchError("parsed_resume must be a non-empty dictionary.")
    if not isinstance(job_description, str) or not job_description.strip():
        raise ExplainableJobMatchError("job_description must be a non-empty string.")

    try:
        base_match = analyze_job_match(parsed_resume, job_description)
    except JobMatchError as exc:
        raise ExplainableJobMatchError(str(exc)) from exc

    semantic = analyze_semantic_skills(parsed_resume)
    ach_intel = analyze_certifications_and_achievements(parsed_resume)
    jd_reqs = _parse_jd_requirements(job_description)

    demonstrated_set = {s.lower() for s in base_match.get("matched_demonstrated", [])}
    listed_only_set = {s.lower() for s in base_match.get("matched_listed_only", [])}

    # Build lookup of all resume normalized skills -> canonical name and evidence sections
    skill_sections_map: Dict[str, List[str]] = {}
    resume_skills_lower: Dict[str, str] = {}
    for sk_entry in semantic.get("skills", []):
        if not isinstance(sk_entry, dict):
            continue
        name = sk_entry.get("skill")
        if isinstance(name, str) and name:
            resume_skills_lower[name.lower()] = name
            skill_sections_map[name.lower()] = list(sk_entry.get("sections") or [])

    # Also inspect raw skills dict from parsed_resume (may be nested under technical_skills)
    raw_skills = parsed_resume.get("skills")
    if isinstance(raw_skills, dict):
        tech_skills = raw_skills.get("technical_skills") if isinstance(raw_skills.get("technical_skills"), dict) else raw_skills
        for vals in tech_skills.values():
            if isinstance(vals, list):
                for v in vals:
                    if isinstance(v, str) and v.lower() not in resume_skills_lower:
                        resume_skills_lower[v.lower()] = v

    # Map every JD skill (mandatory + preferred) to evidence status
    skill_evidence_items: List[Dict[str, Any]] = []
    skill_credit_sum = 0.0
    skill_weight_sum = 0.0
    missing_mandatory: List[str] = []
    missing_preferred: List[str] = []
    listed_only_skills: List[str] = []

    def _evaluate_skill(skill_name: str, priority: str) -> None:
        nonlocal skill_credit_sum, skill_weight_sum
        low = skill_name.lower()
        weight = 2.0 if priority == "mandatory" else 1.0
        skill_weight_sum += weight

        sections = skill_sections_map.get(low, [])
        if low in demonstrated_set or any(s.lower() in {"experience", "projects", "internships"} for s in sections):
            status = "Strong evidence"
            credit = 1.0
            explanation = f"'{skill_name}' is demonstrated in resume sections: {', '.join(sections) or 'experience/projects'}."
        elif low in listed_only_set or low in resume_skills_lower:
            status = "Listed only"
            credit = 0.45
            listed_only_skills.append(skill_name)
            explanation = f"'{skill_name}' appears in the skills list without project or experience usage evidence."
        else:
            related = _find_related_resume_skills(skill_name, resume_skills_lower)
            if related:
                status = "Partial evidence"
                credit = 0.60
                explanation = f"'{skill_name}' is not directly listed, but related technology found: {', '.join(related)}."
            else:
                status = "Missing evidence"
                credit = 0.0
                if priority == "mandatory":
                    missing_mandatory.append(skill_name)
                else:
                    missing_preferred.append(skill_name)
                explanation = f"No direct or related evidence found for '{skill_name}'."

        skill_credit_sum += weight * credit
        skill_evidence_items.append({
            "requirement": skill_name,
            "priority": priority,
            "status": status,
            "evidence_sections": sections,
            "explanation": explanation,
        })

    for sk in jd_reqs["mandatory_skills"]:
        _evaluate_skill(sk, "mandatory")
    for sk in jd_reqs["preferred_skills"]:
        _evaluate_skill(sk, "preferred")

    technical_skill_score = (
        round((skill_credit_sum / skill_weight_sum) * 100.0, 2)
        if skill_weight_sum > 0
        else round(float(base_match.get("supplementary_text_similarity", 0.5)) * 100.0, 2)
    )

    # Experience relevance score
    exp_comp = base_match.get("experience_comparison") or {}
    exp_status = exp_comp.get("status", "not_specified")
    req_years = exp_comp.get("required_years")
    cand_years = exp_comp.get("candidate_years")
    has_projects = bool(parsed_resume.get("projects"))
    has_internships = bool(parsed_resume.get("internships"))

    if isinstance(req_years, (int, float)) and req_years > 0:
        cand_num = float(cand_years) if isinstance(cand_years, (int, float)) else 0.0
        if cand_num >= float(req_years) or exp_status == "meets_or_exceeds":
            exp_score = 100.0
            exp_match_status = "Strong evidence"
        elif cand_num > 0:
            ratio = max(0.0, min(1.0, cand_num / float(req_years)))
            exp_score = round(max(20.0, ratio * 90.0), 2)
            exp_match_status = "Partial evidence" if ratio >= 0.4 else "Missing evidence"
        elif has_projects or has_internships:
            exp_score = 35.0
            exp_match_status = "Partial evidence"
        else:
            exp_score = 10.0
            exp_match_status = "Missing evidence"
    else:
        # JD did not specify years
        if isinstance(cand_years, (int, float)) and cand_years > 0:
            exp_score = 100.0
            exp_match_status = "Strong evidence"
        elif has_projects or has_internships:
            exp_score = 80.0
            exp_match_status = "Partial evidence"
        else:
            exp_score = 40.0
            exp_match_status = "Missing evidence"

    # Education relevance score
    edu_comp = base_match.get("education_comparison") or {}
    edu_status = edu_comp.get("status", "not_specified")
    if edu_status == "meets_or_exceeds":
        edu_score = 100.0
        edu_match_status = "Strong evidence"
    elif edu_status == "partial_or_different":
        edu_score = 65.0
        edu_match_status = "Partial evidence"
    elif edu_status == "missing_education":
        edu_score = 0.0
        edu_match_status = "Missing evidence"
    else:
        edu_score = 100.0 if parsed_resume.get("education") else 70.0
        edu_match_status = "Strong evidence" if parsed_resume.get("education") else "Partial evidence"

    # Certification relevance score
    jd_certs = jd_reqs["certification_requirements"]
    cand_certs = ach_intel.get("certifications", {}).get("entries", [])
    cand_cert_names = [str(c.get("name") or "").lower() for c in cand_certs if c.get("name")]
    missing_certs: List[str] = []
    if jd_certs:
        matched_c = 0
        for req_c in jd_certs:
            req_tokens = [t for t in re.findall(r"[a-z0-9]+", req_c.lower()) if len(t) >= 3]
            if any(any(tok in cn for tok in req_tokens) for cn in cand_cert_names):
                matched_c += 1
            else:
                missing_certs.append(req_c)
        cert_score = round((matched_c / len(jd_certs)) * 100.0, 2)
        cert_match_status = (
            "Strong evidence" if matched_c == len(jd_certs)
            else ("Partial evidence" if matched_c > 0 else "Missing evidence")
        )
    else:
        cert_score = 100.0 if cand_certs else 75.0
        cert_match_status = "Strong evidence" if cand_certs else "Partial evidence"

    # Project / practical evidence score
    total_jd_skills = len(jd_reqs["mandatory_skills"]) + len(jd_reqs["preferred_skills"])
    strong_count = sum(1 for item in skill_evidence_items if item["status"] == "Strong evidence")
    if total_jd_skills > 0:
        project_score = round((strong_count / total_jd_skills) * 100.0, 2)
    elif has_projects or has_internships:
        project_score = 80.0
    else:
        project_score = 30.0

    dimension_scores = {
        "technical_skill_match": technical_skill_score,
        "experience_relevance": exp_score,
        "education_relevance": edu_score,
        "certification_relevance": cert_score,
        "project_evidence": project_score,
    }

    overall_score = round(
        sum(dimension_scores[k] * DIMENSION_WEIGHTS[k] for k in DIMENSION_WEIGHTS),
        2,
    )

    # Grounded gap analysis
    actionable_gaps: List[str] = []
    if missing_mandatory:
        actionable_gaps.append(
            f"Missing mandatory JD skills in resume evidence: {', '.join(missing_mandatory)}."
        )
    if listed_only_skills:
        actionable_gaps.append(
            f"Skills listed without project/experience usage evidence: {', '.join(listed_only_skills)}. Add concrete project or work examples if you have used them."
        )
    if exp_match_status == "Missing evidence" and req_years:
        actionable_gaps.append(
            f"Job description requests {req_years}+ years of experience; candidate has {cand_years if cand_years is not None else 0} years."
        )
    if missing_certs:
        actionable_gaps.append(
            f"Job description mentions certification(s) not found in resume: {', '.join(missing_certs)}."
        )

    return {
        "overall_match_score": overall_score,
        "dimension_scores": dimension_scores,
        "dimension_weights": dict(DIMENSION_WEIGHTS),
        "parsed_jd_requirements": jd_reqs,
        "requirement_evidence": {
            "skills": skill_evidence_items,
            "experience": {
                "status": exp_match_status,
                "required_years": req_years,
                "candidate_years": cand_years,
                "explanation": exp_comp.get("explanation", ""),
            },
            "education": {
                "status": edu_match_status,
                "required": jd_reqs["education_requirements"],
                "explanation": edu_comp.get("explanation", ""),
            },
            "certifications": {
                "status": cert_match_status,
                "required": jd_certs,
                "candidate_count": len(cand_certs),
            },
        },
        "gap_analysis": {
            "missing_mandatory_skills": missing_mandatory,
            "missing_preferred_skills": missing_preferred,
            "listed_only_skills": listed_only_skills,
            "missing_certifications": missing_certs,
            "actionable_gaps": actionable_gaps,
        },
        "base_match_score": base_match.get("match_score"),
        "disclaimer": (
            "Match scores reflect deterministic evidence alignment between the parsed resume "
            "and job description text. They do not predict hiring outcomes or guarantee ATS ranking."
        ),
    }
