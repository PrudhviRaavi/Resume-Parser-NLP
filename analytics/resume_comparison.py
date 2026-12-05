"""
Resume Comparison Engine (Phase 10.3).

Compares two or more parsed resumes using transparent, evidence-based criteria.
Never scores or ranks based on personal identifiers (name, email, phone) or
sensitive attributes, and clearly distinguishes missing information from lack
of ability.
"""

from collections import Counter
from typing import Any, Dict, List, Optional

from analytics.achievement_analyzer import analyze_certifications_and_achievements
from analytics.resume_quality_analyzer import analyze_resume_quality
from analytics.semantic_skill_analyzer import analyze_semantic_skills


class ResumeComparisonError(Exception):
    """Raised when resume comparison input is invalid."""


DEFAULT_COMPARISON_WEIGHTS: Dict[str, float] = {
    "technical_skills": 0.16,
    "demonstrated_skills": 0.16,
    "education": 0.10,
    "relevant_experience": 0.16,
    "projects": 0.12,
    "certifications": 0.08,
    "achievements": 0.08,
    "resume_completeness": 0.07,
    "evidence_quality": 0.07,
}


def _normalize_weights(weights: Optional[Dict[str, float]]) -> Dict[str, float]:
    if weights is None:
        return dict(DEFAULT_COMPARISON_WEIGHTS)
    if not isinstance(weights, dict):
        raise ResumeComparisonError("weights must be a dictionary.")
    merged = {k: float(weights.get(k, DEFAULT_COMPARISON_WEIGHTS[k])) for k in DEFAULT_COMPARISON_WEIGHTS}
    if any(v < 0 for v in merged.values()):
        raise ResumeComparisonError("Comparison weights cannot be negative.")
    total = sum(merged.values())
    if total <= 0:
        raise ResumeComparisonError("Sum of comparison weights must be greater than zero.")
    return {k: round(v / total, 4) for k, v in merged.items()}


def _estimate_experience_months(parsed_resume: Dict[str, Any]) -> int:
    total_months = 0
    for key in ("experience", "internships"):
        raw = parsed_resume.get(key)
        entries = raw.get("entries", []) if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            dur = entry.get("duration")
            if isinstance(dur, dict) and isinstance(dur.get("total_months"), (int, float)):
                total_months += int(dur["total_months"])
            else:
                total_months += 12 if key == "experience" else 3
    return total_months


def compare_resumes(
    candidates: List[Dict[str, Any]],
    weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Compare two or more parsed resumes across 9 transparent, evidence-based criteria.

    Args:
        candidates: List of dicts with {"label": str, "parsed_resume": dict}.
        weights: Optional user-selected weights over DEFAULT_COMPARISON_WEIGHTS keys.
    """
    if not isinstance(candidates, list) or len(candidates) < 2:
        raise ResumeComparisonError("At least two candidates are required for comparison.")

    norm_weights = _normalize_weights(weights)
    profiles: List[Dict[str, Any]] = []
    all_skill_sets: List[set] = []

    for idx, cand in enumerate(candidates):
        if not isinstance(cand, dict) or not isinstance(cand.get("parsed_resume"), dict) or not cand["parsed_resume"]:
            raise ResumeComparisonError(f"Candidate #{idx + 1} must provide a non-empty parsed_resume dictionary.")

        # Use neutral label; never use personal identifiers for scoring
        label = str(cand.get("label") or f"Resume {idx + 1}").strip()
        parsed = cand["parsed_resume"]

        sem = analyze_semantic_skills(parsed)
        ach = analyze_certifications_and_achievements(parsed)
        qual = analyze_resume_quality(parsed)

        skills_list = sem.get("skills") or []
        skill_names = {str(s.get("skill")) for s in skills_list if s.get("skill")}
        demonstrated = sorted(str(s.get("skill")) for s in skills_list if s.get("is_demonstrated"))
        listed_only = sorted(str(s.get("skill")) for s in skills_list if s.get("status") == "listed_only")
        all_skill_sets.append(skill_names)

        raw_edu = parsed.get("education")
        edu_entries = (
            raw_edu.get("entries", []) if isinstance(raw_edu, dict)
            else (raw_edu if isinstance(raw_edu, list) else [])
        )
        exp_entries = parsed.get("experience") if isinstance(parsed.get("experience"), list) else []
        raw_intern = parsed.get("internships")
        intern_entries = raw_intern.get("entries", []) if isinstance(raw_intern, dict) else (raw_intern if isinstance(raw_intern, list) else [])
        raw_proj = parsed.get("projects")
        proj_entries = raw_proj.get("entries", []) if isinstance(raw_proj, dict) else (raw_proj if isinstance(raw_proj, list) else [])

        certs = ach.get("certifications") or {}
        achs = ach.get("achievements") or {}
        exp_months = _estimate_experience_months(parsed)

        missing_info: List[str] = []
        if not skill_names:
            missing_info.append("No technical skills extracted (section may be missing or unparsed).")
        if not edu_entries:
            missing_info.append("No education entries extracted.")
        if not exp_entries and not intern_entries:
            missing_info.append("No work experience or internship entries extracted.")
        if not proj_entries:
            missing_info.append("No project entries extracted.")
        if certs.get("total", 0) == 0:
            missing_info.append("No certifications listed.")
        if achs.get("total", 0) == 0:
            missing_info.append("No measurable achievement statements extracted.")

        dim_scores = qual.get("dimension_scores") or {}
        criterion_scores = {
            "technical_skills": round(min(100.0, len(skill_names) * 10.0), 2),
            "demonstrated_skills": float(dim_scores.get("skill_evidence_quality", 0.0)),
            "education": 100.0 if edu_entries else 0.0,
            "relevant_experience": round(min(100.0, (exp_months / 36.0) * 100.0), 2) if exp_months > 0 else 0.0,
            "projects": float(dim_scores.get("project_description_quality", 0.0)) if proj_entries else 0.0,
            "certifications": float(dim_scores.get("certification_completeness", 0.0)) if certs.get("total", 0) > 0 else 0.0,
            "achievements": float(dim_scores.get("achievement_evidence", 0.0)) if achs.get("total", 0) > 0 else 0.0,
            "resume_completeness": float(dim_scores.get("completeness", 0.0)),
            "evidence_quality": float(qual.get("overall_quality_score", 0.0)),
        }

        explanations = {
            "technical_skills": f"{len(skill_names)} unique technical skill(s) extracted.",
            "demonstrated_skills": f"{len(demonstrated)} of {len(skill_names)} skills backed by experience/project evidence.",
            "education": f"{len(edu_entries)} education entry/entries extracted." if edu_entries else "Education information missing from extracted text.",
            "relevant_experience": f"Estimated {round(exp_months / 12.0, 1)} year(s) across {len(exp_entries)} job(s) and {len(intern_entries)} internship(s)." if exp_months else "No experience/internship dates extracted.",
            "projects": f"{len(proj_entries)} project(s) extracted." if proj_entries else "No projects extracted.",
            "certifications": f"{certs.get('total', 0)} certification(s) extracted ({len(certs.get('incomplete_certifications', []))} incomplete)." if certs.get("total", 0) else "No certifications listed.",
            "achievements": f"{achs.get('total', 0)} achievement(s) ({achs.get('quantified_count', 0)} quantified)." if achs.get("total", 0) else "No achievements extracted.",
            "resume_completeness": f"Structural completeness score: {criterion_scores['resume_completeness']}/100.",
            "evidence_quality": f"Overall evidence quality score: {criterion_scores['evidence_quality']}/100.",
        }

        weighted_score = round(
            sum(criterion_scores[k] * norm_weights[k] for k in norm_weights),
            2,
        )

        profiles.append({
            "label": label,
            "weighted_criteria_score": weighted_score,
            "criterion_scores": criterion_scores,
            "score_explanations": explanations,
            "skills_all": sorted(skill_names),
            "demonstrated_skills": demonstrated,
            "listed_only_skills": listed_only,
            "experience_summary": {
                "experience_count": len(exp_entries),
                "internship_count": len(intern_entries),
                "estimated_years": round(exp_months / 12.0, 2),
            },
            "education_summary": [
                {
                    "degree": e.get("degree"),
                    "field_of_study": e.get("field_of_study") or e.get("field"),
                    "institution": e.get("institution"),
                }
                for e in edu_entries if isinstance(e, dict)
            ],
            "project_count": len(proj_entries),
            "certification_count": certs.get("total", 0),
            "achievement_summary": {
                "total": achs.get("total", 0),
                "quantified_count": achs.get("quantified_count", 0),
            },
            "missing_information": missing_info,
        })

    # Compute shared vs unique skills across candidates
    skill_freq = Counter(sk for sset in all_skill_sets for sk in sset)
    shared_skills = sorted(sk for sk, cnt in skill_freq.items() if cnt >= 2)
    shared_all = sorted(set.intersection(*all_skill_sets)) if all_skill_sets else []

    for idx, prof in enumerate(profiles):
        cand_set = set(prof["skills_all"])
        prof["shared_skills"] = sorted(cand_set & set(shared_skills))
        prof["unique_skills"] = sorted(sk for sk in cand_set if skill_freq[sk] == 1)

    return {
        "candidate_count": len(profiles),
        "weights_used": norm_weights,
        "candidates": profiles,
        "skill_overlap": {
            "shared_by_at_least_two": shared_skills,
            "shared_by_all": shared_all,
        },
        "fairness_notice": (
            "Comparison is strictly based on extracted technical evidence and user-configured weights. "
            "Personal identifiers and sensitive attributes are excluded. Missing sections indicate absent "
            "resume text rather than lack of candidate ability, and scores do not claim one candidate is universally better."
        ),
    }
