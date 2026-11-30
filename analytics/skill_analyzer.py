"""
Advanced Skill Analysis (Phase 7.2).

Combines extracted technical skills, contextual sentence analysis,
and action-skill relationships to map skill evidence across resume
sections without duplicating extraction logic or inventing proficiency.
"""

from collections import defaultdict
from typing import Any, Dict, List, Set, Tuple

from data.skills_dictionary import SKILLS_DICTIONARY


class SkillAnalysisError(Exception):
    """Raised when skill analysis input is invalid or empty."""


# Build read-only lookup from existing dictionary without duplicating it.
_SKILL_CATEGORY_LOOKUP: Dict[str, Tuple[str, str]] = {}
for _category, _skill_map in SKILLS_DICTIONARY.items():
    for _skill_name in _skill_map:
        _SKILL_CATEGORY_LOOKUP[_skill_name.lower()] = (_skill_name, _category)


_SECTION_LABELS = {
    "skills": "Skills",
    "experience": "Experience",
    "internships": "Internships",
    "projects": "Projects",
    "certifications": "Certifications",
    "summary": "Summary",
    "objective": "Summary",
    "publications": "Publications",
}

_DEMONSTRATED_SECTIONS = {"Experience", "Internships", "Projects"}


def _resolve_skill_category(skill_name: str, fallback_category: str = "Other / Uncategorized") -> Tuple[str, str]:
    """Resolve canonical skill name and category from SKILLS_DICTIONARY."""
    cleaned = skill_name.strip()
    match = _SKILL_CATEGORY_LOOKUP.get(cleaned.lower())
    if match:
        return match
    return cleaned, fallback_category


def _ensure_skill_record(
    records: Dict[str, Dict[str, Any]],
    skill_name: str,
    fallback_category: str = "Other / Uncategorized",
) -> Dict[str, Any]:
    """Get or initialize a skill evidence record keyed by lowercase skill name."""
    canonical_name, category = _resolve_skill_category(skill_name, fallback_category)
    key = canonical_name.lower()
    if key not in records:
        records[key] = {
            "skill": canonical_name,
            "category": category,
            "sections": [],
            "mention_count": 0,
            "actions": [],
            "organizations": [],
            "evidence": [],
            "_seen_evidence": set(),
            "_has_contextual_usage": False,
        }
    return records[key]


def _add_section(record: Dict[str, Any], section_label: str) -> None:
    """Append a section label to a skill record if not already present."""
    if section_label and section_label not in record["sections"]:
        record["sections"].append(section_label)


def analyze_skills(parsed_resume: Dict[str, Any]) -> Dict[str, Any]:
    """
    Perform evidence-based skill analysis on parse_resume() output.

    Args:
        parsed_resume: Dictionary returned by parse_resume().

    Returns:
        Structured dictionary with per-skill evidence, category_distribution,
        total_unique_skills, listed_only, demonstrated,
        both_listed_and_demonstrated, section_distribution, and summary.
    """
    if not isinstance(parsed_resume, dict):
        raise SkillAnalysisError("Parsed resume must be a dictionary.")

    if not parsed_resume:
        raise SkillAnalysisError("Parsed resume dictionary cannot be empty.")

    records: Dict[str, Dict[str, Any]] = {}

    raw_skills = parsed_resume.get("technical_skills")
    technical_skills = raw_skills if isinstance(raw_skills, dict) else {}

    raw_ctx = parsed_resume.get("contextual_analysis")
    ctx = raw_ctx if isinstance(raw_ctx, dict) else {}
    sentences = ctx.get("sentences") if isinstance(ctx.get("sentences"), list) else []

    raw_rels = parsed_resume.get("relationships")
    relationships = raw_rels if isinstance(raw_rels, list) else []

    # Build a set of sentence indices that have verified action-skill relationships.
    relationship_by_sentence: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for rel in relationships:
        if isinstance(rel, dict) and isinstance(rel.get("sentence_index"), int):
            relationship_by_sentence[rel["sentence_index"]].append(rel)

    # 1. Process contextual sentences for exact section & evidence mapping.
    for sentence in sentences:
        if not isinstance(sentence, dict):
            continue
        sentence_skills = sentence.get("skills")
        if not isinstance(sentence_skills, list) or not sentence_skills:
            continue

        raw_sec = sentence.get("section")
        section_label = _SECTION_LABELS.get(raw_sec, "Other")
        sentence_text = str(sentence.get("text") or "").strip()
        sent_idx = sentence.get("sentence_index")
        sent_actions = sentence.get("actions") if isinstance(sentence.get("actions"), list) else []
        sent_orgs = sentence.get("organizations") if isinstance(sentence.get("organizations"), list) else []

        rels = relationship_by_sentence.get(sent_idx, []) if isinstance(sent_idx, int) else []
        is_contextual_usage = bool(
            rels or (section_label in _DEMONSTRATED_SECTIONS and sent_actions)
        )

        for skill_name in sentence_skills:
            if not isinstance(skill_name, str) or not skill_name.strip():
                continue
            rec = _ensure_skill_record(records, skill_name)
            _add_section(rec, section_label)
            if is_contextual_usage:
                rec["_has_contextual_usage"] = True

            for act in sent_actions:
                if isinstance(act, str) and act not in rec["actions"]:
                    rec["actions"].append(act)
            for org in sent_orgs:
                if isinstance(org, str) and org not in rec["organizations"]:
                    rec["organizations"].append(org)

            ev_key = (section_label, sentence_text)
            if sentence_text and ev_key not in rec["_seen_evidence"]:
                rec["_seen_evidence"].add(ev_key)
                rec["mention_count"] += 1
                rec["evidence"].append({
                    "section": section_label,
                    "text": sentence_text,
                    "classification": sentence.get("classification"),
                    "evidence_type": "contextual_usage" if is_contextual_usage else "keyword_mention",
                    "start_char": sentence.get("start_char"),
                    "end_char": sentence.get("end_char"),
                })

    # 2. Fallback / supplement from structured entries when contextual sentences are absent.
    if not sentences:
        for cat, skill_list in technical_skills.items():
            if not isinstance(skill_list, list):
                continue
            for skill_name in skill_list:
                if isinstance(skill_name, str) and skill_name.strip():
                    rec = _ensure_skill_record(records, skill_name, fallback_category=str(cat))
                    _add_section(rec, "Skills")
                    rec["mention_count"] = max(rec["mention_count"], 1)

        for exp_key, label in (("experience", "Experience"), ("internships", "Internships")):
            entries = parsed_resume.get(exp_key)
            if isinstance(entries, list):
                for entry in entries:
                    if not isinstance(entry, dict):
                        continue
                    techs = entry.get("technologies") if isinstance(entry.get("technologies"), list) else []
                    org = entry.get("organization")
                    for skill_name in techs:
                        if isinstance(skill_name, str) and skill_name.strip():
                            rec = _ensure_skill_record(records, skill_name)
                            _add_section(rec, label)
                            rec["mention_count"] += 1
                            if isinstance(org, str) and org and org not in rec["organizations"]:
                                rec["organizations"].append(org)

        projects = parsed_resume.get("projects")
        if isinstance(projects, dict) and isinstance(projects.get("entries"), list):
            for entry in projects["entries"]:
                if not isinstance(entry, dict):
                    continue
                techs = entry.get("technologies") if isinstance(entry.get("technologies"), list) else []
                for skill_name in techs:
                    if isinstance(skill_name, str) and skill_name.strip():
                        rec = _ensure_skill_record(records, skill_name)
                        _add_section(rec, "Projects")
                        rec["mention_count"] += 1
    else:
        # Ensure any skills in technical_skills not seen in sentences are still represented.
        for cat, skill_list in technical_skills.items():
            if not isinstance(skill_list, list):
                continue
            for skill_name in skill_list:
                if isinstance(skill_name, str) and skill_name.strip():
                    key = _resolve_skill_category(skill_name, str(cat))[0].lower()
                    if key not in records:
                        rec = _ensure_skill_record(records, skill_name, fallback_category=str(cat))
                        _add_section(rec, "Skills")
                        rec["mention_count"] = 1

    # 3. Finalize per-skill status and aggregate statistics.
    skills_output: List[Dict[str, Any]] = []
    category_counts: Dict[str, int] = defaultdict(int)
    section_counts: Dict[str, int] = defaultdict(int)
    listed_only: List[str] = []
    demonstrated: List[str] = []
    demonstrated_only: List[str] = []
    both_listed_and_demonstrated: List[str] = []
    multi_section_skills: List[str] = []

    for rec in records.values():
        sec_set: Set[str] = set(rec["sections"])
        is_listed = "Skills" in sec_set
        is_demonstrated = bool(sec_set & _DEMONSTRATED_SECTIONS)

        if is_listed and is_demonstrated:
            status = "both"
            both_listed_and_demonstrated.append(rec["skill"])
            demonstrated.append(rec["skill"])
        elif is_listed:
            status = "listed_only"
            listed_only.append(rec["skill"])
        elif is_demonstrated:
            status = "demonstrated_only"
            demonstrated_only.append(rec["skill"])
            demonstrated.append(rec["skill"])
        else:
            status = "mentioned_elsewhere"

        if len(rec["sections"]) > 1:
            multi_section_skills.append(rec["skill"])

        category_counts[rec["category"]] += 1
        for sec in rec["sections"]:
            section_counts[sec] += 1

        skills_output.append({
            "skill": rec["skill"],
            "category": rec["category"],
            "status": status,
            "sections": rec["sections"],
            "mention_count": rec["mention_count"],
            "evidence_quality": "contextual_usage" if rec["_has_contextual_usage"] else "keyword_mention",
            "actions": rec["actions"],
            "organizations": rec["organizations"],
            "evidence": rec["evidence"],
        })

    skills_output.sort(key=lambda item: (-item["mention_count"], item["skill"].lower()))

    most_frequently_evidenced = [
        {"skill": item["skill"], "mention_count": item["mention_count"]}
        for item in skills_output[:5]
    ]

    total_unique = len(skills_output)
    summary = (
        f"Analyzed {total_unique} unique skill(s) across {len(category_counts)} categories: "
        f"{len(both_listed_and_demonstrated)} both listed & demonstrated, "
        f"{len(listed_only)} listed-only, and {len(demonstrated_only)} demonstrated-only."
    )

    return {
        "skills": skills_output,
        "category_distribution": dict(sorted(category_counts.items())),
        "total_unique_skills": total_unique,
        "listed_only": sorted(listed_only, key=str.lower),
        "demonstrated": sorted(demonstrated, key=str.lower),
        "demonstrated_only": sorted(demonstrated_only, key=str.lower),
        "both_listed_and_demonstrated": sorted(both_listed_and_demonstrated, key=str.lower),
        "multi_section_skills": sorted(multi_section_skills, key=str.lower),
        "most_frequently_evidenced": most_frequently_evidenced,
        "section_distribution": dict(sorted(section_counts.items())),
        "summary": summary,
    }
