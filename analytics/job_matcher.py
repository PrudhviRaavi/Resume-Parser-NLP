"""
Upgraded Job Description Matching (Phase 7.3).

Provides explainable, evidence-based resume-to-job-description analysis:
- Extracts technical, experience, and education requirements from the JD
- Classifies skill requirements as matched_demonstrated, matched_listed_only,
  partial_matches, or missing_requirements
- Compares explicit experience and education requirements cautiously
- Computes a transparent, weighted match_score (with TF-IDF kept strictly
  as a separate supplementary signal)
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from analytics.skill_analyzer import SkillAnalysisError, analyze_skills
from data.skills_dictionary import SKILLS_DICTIONARY
from modules.education_extractor import extract_degrees
from modules.skill_extractor import extract_technical_skills


class JobMatchError(Exception):
    """Raised when job match inputs are invalid or empty."""


# Scoring weights per requirement (documented transparently in score_explanation).
DEMONSTRATED_WEIGHT = 1.0
LISTED_ONLY_WEIGHT = 0.6
PARTIAL_WEIGHT = 0.35
MISSING_WEIGHT = 0.0

_REQUIREMENT_LINE_HINTS = re.compile(
    r"\b(?:require[sd]?|must\s+have|qualifications?|proficient\s+in|"
    r"experience\s+(?:with|in)|familiarity\s+with|knowledge\s+of|"
    r"skills?\s*[:\-]|looking\s+for|minimum|preferred|bachelor|master|degree)\b",
    re.IGNORECASE,
)

_EXPERIENCE_YEARS_PATTERNS = [
    re.compile(
        r"(?:at\s+least|minimum\s+(?:of\s+)?|min\.?\s+)?(\d+)\s*(?:\+|plus)?\s*"
        r"(?:-\s*(\d+)\s*)?years?\s+(?:of\s+)?"
        r"(?:relevant\s+|professional\s+|industry\s+|work\s+|software\s+)?experience",
        re.IGNORECASE,
    ),
    re.compile(
        r"experience\s*[:\-]\s*(\d+)\s*(?:\+|plus)?\s*(?:-\s*(\d+)\s*)?years?",
        re.IGNORECASE,
    ),
]

_DEGREE_LEVELS = {
    "Secondary School Certificate": 1,
    "Higher Secondary Certificate": 2,
    "Diploma": 3,
    "Bachelor of Technology": 4,
    "Bachelor of Engineering": 4,
    "Bachelor of Science": 4,
    "Bachelor of Arts": 4,
    "Bachelor of Commerce": 4,
    "Bachelor of Computer Applications": 4,
    "Bachelor of Business Administration": 4,
    "Master of Technology": 5,
    "Master of Engineering": 5,
    "Master of Science": 5,
    "Master of Arts": 5,
    "Master of Business Administration": 5,
    "Master of Computer Applications": 5,
    "Doctor of Philosophy": 6,
}

# Build explicit alias -> canonical skill map from SKILLS_DICTIONARY only.
_ALIAS_TO_CANONICAL: Dict[str, str] = {}
for _cat, _skill_map in SKILLS_DICTIONARY.items():
    for _canonical, _aliases in _skill_map.items():
        _ALIAS_TO_CANONICAL[_canonical.lower()] = _canonical
        for _alias in _aliases:
            _ALIAS_TO_CANONICAL[_alias.lower()] = _canonical


def _extract_jd_skill_requirements(job_description: str) -> List[Dict[str, str]]:
    """Extract deduplicated technical skill requirements with JD evidence lines."""
    extracted = extract_technical_skills(job_description)
    unique_skills = sorted(
        {skill for skill_list in extracted.values() for skill in skill_list},
        key=str.lower,
    )

    lines = [ln.strip() for ln in job_description.splitlines() if ln.strip()]
    requirements: List[Dict[str, str]] = []

    for skill in unique_skills:
        evidence_line = ""
        req_kind = "general_mention"
        aliases = [skill]
        for _cat, _skill_map in SKILLS_DICTIONARY.items():
            if skill in _skill_map:
                aliases = [skill] + _skill_map[skill]
                break

        for line in lines:
            if any(
                re.search(
                    r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9])",
                    line,
                    re.IGNORECASE,
                )
                for alias in aliases
            ):
                evidence_line = line
                if _REQUIREMENT_LINE_HINTS.search(line):
                    req_kind = "explicit_requirement"
                break

        requirements.append({
            "requirement": skill,
            "requirement_type": req_kind,
            "jd_evidence": evidence_line or skill,
        })

    return requirements


def _extract_required_years(job_description: str) -> Optional[Tuple[int, str]]:
    """Extract minimum required years of experience and evidence line if present."""
    for line in job_description.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        for pattern in _EXPERIENCE_YEARS_PATTERNS:
            match = pattern.search(stripped)
            if match:
                return int(match.group(1)), stripped
    return None


def _compare_experience(
    parsed_resume: Dict[str, Any],
    job_description: str,
) -> Dict[str, Any]:
    """Compare explicit JD years-of-experience requirement against resume dates."""
    req = _extract_required_years(job_description)
    if req is None:
        return {
            "required_years": None,
            "candidate_years": None,
            "status": "not_specified",
            "jd_evidence": None,
            "explanation": "No explicit years-of-experience requirement was found in the job description.",
        }

    req_years, jd_evidence = req
    exp_entries = parsed_resume.get("experience")
    intern_entries = parsed_resume.get("internships")
    all_entries = []
    if isinstance(exp_entries, list):
        all_entries.extend(exp_entries)
    if isinstance(intern_entries, list):
        all_entries.extend(intern_entries)

    if not all_entries:
        return {
            "required_years": req_years,
            "candidate_years": None,
            "status": "cannot_determine",
            "jd_evidence": jd_evidence,
            "explanation": (
                f"Job requires {req_years}+ years of experience, but no structured "
                "experience entries were extracted from the resume."
            ),
        }

    total_months = 0
    missing_dates = 0
    for entry in all_entries:
        if not isinstance(entry, dict):
            continue
        dur = entry.get("duration")
        if isinstance(dur, dict) and isinstance(dur.get("total_months"), int):
            total_months += dur["total_months"]
        else:
            missing_dates += 1

    if total_months == 0 and missing_dates > 0:
        return {
            "required_years": req_years,
            "candidate_years": None,
            "status": "cannot_determine",
            "jd_evidence": jd_evidence,
            "explanation": (
                f"Job requires {req_years}+ years of experience, but employment dates "
                "in the resume are incomplete or unparseable."
            ),
        }

    candidate_years = round(total_months / 12.0, 2)
    meets = candidate_years >= req_years
    status = "meets_requirement" if meets else "below_requirement"
    explanation = (
        f"Extracted experience totals approximately {candidate_years} year(s) "
        f"({total_months} months) against a {req_years}+ year requirement."
    )
    if missing_dates > 0:
        explanation += f" ({missing_dates} entry/entries lacked complete dates.)"

    return {
        "required_years": req_years,
        "candidate_years": candidate_years,
        "status": status,
        "jd_evidence": jd_evidence,
        "explanation": explanation,
    }


def _compare_education(
    parsed_resume: Dict[str, Any],
    job_description: str,
) -> Dict[str, Any]:
    """Compare explicit JD degree requirements against extracted resume degrees."""
    required_degrees = extract_degrees(job_description)
    if not required_degrees:
        return {
            "required_degrees": [],
            "candidate_degrees": [],
            "status": "not_specified",
            "explanation": "No explicit degree requirement was found in the job description.",
        }

    edu = parsed_resume.get("education")
    candidate_degrees: List[str] = []
    if isinstance(edu, dict):
        if isinstance(edu.get("degrees"), list):
            candidate_degrees.extend(d for d in edu["degrees"] if isinstance(d, str))
        if isinstance(edu.get("entries"), list):
            for entry in edu["entries"]:
                if isinstance(entry, dict) and isinstance(entry.get("degree"), str):
                    if entry["degree"] not in candidate_degrees:
                        candidate_degrees.append(entry["degree"])

    if not candidate_degrees:
        return {
            "required_degrees": required_degrees,
            "candidate_degrees": [],
            "status": "cannot_determine",
            "explanation": (
                f"Job specifies {', '.join(required_degrees)}, but no degree "
                "information was extracted from the resume."
            ),
        }

    req_min_level = min(_DEGREE_LEVELS.get(d, 0) for d in required_degrees)
    cand_max_level = max(_DEGREE_LEVELS.get(d, 0) for d in candidate_degrees)

    if any(d in candidate_degrees for d in required_degrees) or (
        req_min_level > 0 and cand_max_level >= req_min_level
    ):
        status = "meets_requirement"
        explanation = (
            f"Candidate degree(s) ({', '.join(candidate_degrees)}) satisfy the "
            f"required qualification ({', '.join(required_degrees)})."
        )
    else:
        status = "below_requirement"
        explanation = (
            f"Candidate degree(s) ({', '.join(candidate_degrees)}) are below the "
            f"required qualification ({', '.join(required_degrees)})."
        )

    return {
        "required_degrees": required_degrees,
        "candidate_degrees": candidate_degrees,
        "status": status,
        "explanation": explanation,
    }


def _compute_tfidf_similarity(
    parsed_resume: Dict[str, Any],
    job_description: str,
) -> Optional[float]:
    """Compute supplementary TF-IDF cosine similarity percentage (0-100)."""
    text_parts: List[str] = []
    ctx = parsed_resume.get("contextual_analysis")
    if isinstance(ctx, dict) and isinstance(ctx.get("sentences"), list):
        text_parts.extend(
            str(s.get("text", "")) for s in ctx["sentences"] if isinstance(s, dict)
        )
    if not text_parts:
        sections = parsed_resume.get("sections")
        if isinstance(sections, list):
            text_parts.extend(
                str(s.get("content", "")) for s in sections if isinstance(s, dict)
            )
    if not text_parts:
        skills = parsed_resume.get("technical_skills")
        if isinstance(skills, dict):
            text_parts.extend(
                " ".join(v) for v in skills.values() if isinstance(v, list)
            )

    resume_text = " ".join(part.strip() for part in text_parts if part.strip())
    if not resume_text:
        return None

    try:
        vec = TfidfVectorizer(stop_words="english")
        matrix = vec.fit_transform([resume_text, job_description])
        sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return round(sim * 100, 2)
    except Exception:
        return None


def analyze_job_match(
    parsed_resume: Dict[str, Any],
    job_description: str,
) -> Dict[str, Any]:
    """
    Perform explainable resume-to-job-description matching.

    Scoring formula (when technical requirements are found):
        credit = (
            1.00 * len(matched_demonstrated)
            + 0.60 * len(matched_listed_only)
            + 0.35 * len(partial_matches)
            + 0.00 * len(missing_requirements)
        )
        match_score = round((credit / total_requirements) * 100, 2)

    TF-IDF similarity is reported separately as a supplementary signal and
    does not override skill evidence.
    """
    if not isinstance(parsed_resume, dict) or not parsed_resume:
        raise JobMatchError("Parsed resume must be a non-empty dictionary.")

    if not isinstance(job_description, str) or not job_description.strip():
        raise JobMatchError("Job description must be a non-empty string.")

    warnings: List[str] = []

    try:
        skill_analysis = analyze_skills(parsed_resume)
    except SkillAnalysisError:
        skill_analysis = {"skills": []}
        warnings.append("Skill analysis could not be computed from the resume.")

    skill_records: Dict[str, Dict[str, Any]] = {}
    for rec in skill_analysis.get("skills", []):
        if isinstance(rec, dict) and isinstance(rec.get("skill"), str):
            canonical = _ALIAS_TO_CANONICAL.get(rec["skill"].lower(), rec["skill"])
            skill_records[canonical.lower()] = rec

    jd_requirements = _extract_jd_skill_requirements(job_description)

    matched_demonstrated: List[str] = []
    matched_listed_only: List[str] = []
    partial_matches: List[str] = []
    missing_requirements: List[str] = []
    requirement_evidence: List[Dict[str, Any]] = []

    for req_item in jd_requirements:
        req = req_item["requirement"]
        req_lower = req.lower()
        rec = skill_records.get(req_lower)

        if rec is not None:
            status = rec.get("status")
            sections = rec.get("sections", [])
            ev_list = rec.get("evidence", [])
            evidence_texts = [ev.get("text") for ev in ev_list if isinstance(ev, dict) and ev.get("text")]

            if status in {"both", "demonstrated_only"}:
                match_type = "matched_demonstrated"
                matched_demonstrated.append(req)
                explanation = (
                    f"{req} is supported by demonstrated evidence in "
                    f"{', '.join(s for s in sections if s in {'Experience', 'Internships', 'Projects'})}."
                )
            elif status == "listed_only":
                match_type = "matched_listed_only"
                matched_listed_only.append(req)
                explanation = (
                    f"{req} is listed in the Skills section, but no project or "
                    "experience evidence was found."
                )
            else:
                match_type = "partial_match"
                partial_matches.append(req)
                explanation = (
                    f"{req} was only mentioned in {', '.join(sections) or 'non-work sections'} "
                    "without Skills-section or project/experience evidence."
                )

            requirement_evidence.append({
                "requirement": req,
                "requirement_type": req_item["requirement_type"],
                "jd_evidence": req_item["jd_evidence"],
                "match_type": match_type,
                "resume_sections": sections,
                "resume_evidence": evidence_texts,
                "explanation": explanation,
            })
            continue

        # Supported SQL-dialect partial match when JD explicitly asks for "SQL".
        related_rec = None
        if req_lower == "sql":
            for cand_name in ("postgresql", "mysql", "sqlite", "microsoft sql server"):
                if cand_name in skill_records:
                    related_rec = skill_records[cand_name]
                    break

        if related_rec is not None:
            partial_matches.append(req)
            related_name = related_rec["skill"]
            ev_texts = [
                ev.get("text")
                for ev in related_rec.get("evidence", [])
                if isinstance(ev, dict) and ev.get("text")
            ]
            requirement_evidence.append({
                "requirement": req,
                "requirement_type": req_item["requirement_type"],
                "jd_evidence": req_item["jd_evidence"],
                "match_type": "partial_match",
                "resume_sections": related_rec.get("sections", []),
                "resume_evidence": ev_texts,
                "explanation": (
                    f"Exact skill '{req}' was not listed, but related SQL database "
                    f"'{related_name}' was found in the resume."
                ),
            })
        else:
            missing_requirements.append(req)
            requirement_evidence.append({
                "requirement": req,
                "requirement_type": req_item["requirement_type"],
                "jd_evidence": req_item["jd_evidence"],
                "match_type": "missing",
                "resume_sections": [],
                "resume_evidence": [],
                "explanation": f"No reliable evidence for '{req}' was found in the resume.",
            })

    exp_comparison = _compare_experience(parsed_resume, job_description)
    edu_comparison = _compare_education(parsed_resume, job_description)
    tfidf_sim = _compute_tfidf_similarity(parsed_resume, job_description)

    total_reqs = len(jd_requirements)
    if total_reqs == 0:
        match_score: Optional[float] = None
        warnings.append("No recognized technical skill requirements were found in the job description.")
        score_explanation = (
            "Insufficient recognized technical requirements in the job description "
            "to compute a meaningful requirement match score."
        )
    else:
        earned = (
            DEMONSTRATED_WEIGHT * len(matched_demonstrated)
            + LISTED_ONLY_WEIGHT * len(matched_listed_only)
            + PARTIAL_WEIGHT * len(partial_matches)
            + MISSING_WEIGHT * len(missing_requirements)
        )
        match_score = round((earned / total_reqs) * 100, 2)
        score_explanation = (
            f"Score ({match_score}/100) is computed from {total_reqs} recognized technical "
            f"requirement(s): {len(matched_demonstrated)} demonstrated (weight {DEMONSTRATED_WEIGHT}), "
            f"{len(matched_listed_only)} listed-only (weight {LISTED_ONLY_WEIGHT}), "
            f"{len(partial_matches)} partial (weight {PARTIAL_WEIGHT}), and "
            f"{len(missing_requirements)} missing (weight {MISSING_WEIGHT}). "
            "This reflects keyword/evidence alignment, not hiring probability or proficiency."
        )

    if not parsed_resume.get("contextual_analysis"):
        warnings.append("Contextual analysis was missing; evidence relies on structured fields.")

    summary = (
        f"Requirement Match Score: {match_score if match_score is not None else 'N/A'} | "
        f"Demonstrated: {len(matched_demonstrated)}, Listed-only: {len(matched_listed_only)}, "
        f"Partial: {len(partial_matches)}, Missing: {len(missing_requirements)}."
    )

    return {
        "match_score": match_score,
        "score_explanation": score_explanation,
        "matched_demonstrated": matched_demonstrated,
        "matched_listed_only": matched_listed_only,
        "partial_matches": partial_matches,
        "missing_requirements": missing_requirements,
        "experience_comparison": exp_comparison,
        "education_comparison": edu_comparison,
        "requirement_evidence": requirement_evidence,
        "supplementary_text_similarity": tfidf_sim,
        "summary": summary,
        "warnings": warnings,
    }
