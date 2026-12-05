"""
Advanced Candidate-to-Job Matching Engine (Phase 10.4).

Evaluates a single parsed resume against one or more job descriptions with
user-adjustable dimension weights, transparent score explanations, strongest
evidence, relevant sections, and truthful improvement suggestions.
"""

from collections import Counter
from typing import Any, Dict, List, Optional

from analytics.explainable_job_matcher import (
    DIMENSION_WEIGHTS,
    ExplainableJobMatchError,
    explain_job_match,
)


class MultiJobMatchError(Exception):
    """Raised when multi-job matching input is invalid."""


def _normalize_match_weights(weights: Optional[Dict[str, float]]) -> Dict[str, float]:
    if weights is None:
        return dict(DIMENSION_WEIGHTS)
    if not isinstance(weights, dict):
        raise MultiJobMatchError("weights must be a dictionary.")
    merged = {k: float(weights.get(k, DIMENSION_WEIGHTS[k])) for k in DIMENSION_WEIGHTS}
    if any(v < 0 for v in merged.values()):
        raise MultiJobMatchError("Match weights cannot be negative.")
    total = sum(merged.values())
    if total <= 0:
        raise MultiJobMatchError("Sum of match weights must be greater than zero.")
    return {k: round(v / total, 4) for k, v in merged.items()}


def evaluate_candidate_against_jobs(
    parsed_resume: Dict[str, Any],
    jobs: List[Dict[str, str]],
    weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Evaluate one parsed resume against multiple job descriptions.

    Args:
        parsed_resume: Parsed resume dict from parse_resume().
        jobs: List of {"job_id": str, "title": str, "job_description": str}.
        weights: Optional user-adjusted weights over DIMENSION_WEIGHTS keys.
    """
    if not isinstance(parsed_resume, dict) or not parsed_resume:
        raise MultiJobMatchError("parsed_resume must be a non-empty dictionary.")
    if not isinstance(jobs, list) or not jobs:
        raise MultiJobMatchError("At least one job description is required.")

    norm_weights = _normalize_match_weights(weights)
    evaluations: List[Dict[str, Any]] = []
    missing_counter: Counter = Counter()

    for idx, job in enumerate(jobs):
        if not isinstance(job, dict):
            raise MultiJobMatchError(f"Job #{idx + 1} must be a dictionary.")
        jd_text = str(job.get("job_description") or "").strip()
        if not jd_text:
            raise MultiJobMatchError(f"Job #{idx + 1} has an empty job_description.")

        job_id = str(job.get("job_id") or f"job_{idx + 1}")
        title = str(job.get("title") or f"Target Role {idx + 1}").strip()

        try:
            explain = explain_job_match(parsed_resume, jd_text)
        except ExplainableJobMatchError as exc:
            raise MultiJobMatchError(str(exc)) from exc

        dim_scores = explain["dimension_scores"]
        weighted_score = round(
            sum(float(dim_scores[k]) * norm_weights[k] for k in norm_weights),
            2,
        )

        req_ev = explain["requirement_evidence"]
        skill_items = req_ev.get("skills") or []
        strongest_skills = [
            it["requirement"] for it in skill_items if it.get("status") == "Strong evidence"
        ]
        relevant_sections = sorted({
            sec
            for it in skill_items
            for sec in (it.get("evidence_sections") or [])
            if it.get("status") in {"Strong evidence", "Listed only"}
        })

        gaps = explain["gap_analysis"]
        for m_sk in gaps.get("missing_mandatory_skills", []):
            missing_counter[m_sk] += 1

        score_explanations = {
            "technical_skill_match": (
                f"Weighted match across {len(explain['parsed_jd_requirements']['mandatory_skills'])} mandatory "
                f"and {len(explain['parsed_jd_requirements']['preferred_skills'])} preferred skills: {dim_scores['technical_skill_match']}/100."
            ),
            "experience_relevance": req_ev["experience"].get("explanation") or f"Experience score: {dim_scores['experience_relevance']}/100.",
            "education_relevance": req_ev["education"].get("explanation") or f"Education score: {dim_scores['education_relevance']}/100.",
            "certification_relevance": f"Certification alignment score: {dim_scores['certification_relevance']}/100.",
            "project_evidence": f"Practical demonstration ratio across JD skills: {dim_scores['project_evidence']}/100.",
        }

        evaluations.append({
            "job_id": job_id,
            "title": title,
            "weighted_match_score": weighted_score,
            "dimension_scores": dim_scores,
            "score_explanations": score_explanations,
            "parsed_jd_requirements": explain["parsed_jd_requirements"],
            "strongest_evidence": {
                "skills": strongest_skills,
                "experience_status": req_ev["experience"]["status"],
                "education_status": req_ev["education"]["status"],
                "certification_status": req_ev["certifications"]["status"],
            },
            "relevant_resume_sections": relevant_sections,
            "missing_requirements": {
                "mandatory_skills": gaps["missing_mandatory_skills"],
                "preferred_skills": gaps["missing_preferred_skills"],
                "certifications": gaps["missing_certifications"],
            },
            "skill_gap_analysis": gaps,
            "suggested_truthful_improvements": list(gaps.get("actionable_gaps") or []),
            "detail": explain,
        })

    evaluations.sort(key=lambda e: e["weighted_match_score"], reverse=True)
    cross_job_gaps = [
        {"skill": sk, "missing_in_jobs": cnt}
        for sk, cnt in missing_counter.most_common()
    ]

    return {
        "job_count": len(evaluations),
        "weights_used": norm_weights,
        "job_evaluations": evaluations,
        "cross_job_skill_gaps": cross_job_gaps,
        "disclaimer": (
            "Scores reflect deterministic evidence alignment between extracted resume content "
            "and each job description using user-configured weights. They do not predict hiring decisions."
        ),
    }
