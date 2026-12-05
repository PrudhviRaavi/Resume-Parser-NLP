"""
Advanced Certification and Achievement Intelligence (Phase 9.2).

Analyzes extracted certifications, achievements, publications, and
contextual achievement sentences without inventing missing metadata
or rewriting original resume text.
"""

import re
from collections import defaultdict
from typing import Any, Dict, List

from modules.nlp.context_analyzer import ACHIEVEMENT_PATTERN


class AchievementAnalysisError(Exception):
    """Raised when certification/achievement analysis input is invalid."""


_CREDENTIAL_ID_REGEX = re.compile(
    r"(?:credential\s*id|certificate\s*id|cert\s*id|license\s*(?:no|number|id)|id)\s*[:#\-]\s*([A-Za-z0-9_-]{4,40})",
    re.IGNORECASE,
)

_QUANTIFIED_METRIC_REGEX = re.compile(
    r"(?:\d+(?:\.\d+)?\s*%|\bfrom\s+\d+(?:\.\d+)?\s*(?:seconds|sec|minutes|min|hours|ms|s)?\s+to\s+\d+(?:\.\d+)?\s*(?:seconds|sec|minutes|min|hours|ms|s)?|"
    r"\b\d[\d,]*\+?\s+(?:users|customers|developers|engineers|students|members|teams|records|requests|projects|applications|stars|papers))",
    re.IGNORECASE,
)

_COMPETITION_REGEX = re.compile(r"\b(?:hackathon|competition|contest|olympiad|datathon|ideathon|finalist|winner)\b", re.IGNORECASE)
_AWARD_REGEX = re.compile(r"\b(?:award|awarded|honor|honour|recognition|recognized|merit|scholarship|fellowship|dean'?s\s+list)\b", re.IGNORECASE)
_LEADERSHIP_REGEX = re.compile(r"\b(?:led|lead|mentored|mentor|founded|president|chair|organized|managed\s+(?:a\s+)?team|supervised)\b", re.IGNORECASE)
_RESEARCH_REGEX = re.compile(r"\b(?:published|publication|paper|journal|conference|ieee|acm|springer|arxiv|thesis|research)\b", re.IGNORECASE)


def _classify_achievement(text: str, is_publication: bool = False) -> str:
    """Classify an achievement statement into a supported evidence category."""
    if is_publication or _RESEARCH_REGEX.search(text):
        return "Research or publication"
    if _COMPETITION_REGEX.search(text):
        return "Competition or hackathon"
    if _AWARD_REGEX.search(text):
        return "Recognition or award"
    if _LEADERSHIP_REGEX.search(text):
        return "Leadership"
    if _QUANTIFIED_METRIC_REGEX.search(text) or ACHIEVEMENT_PATTERN.search(text):
        return "Quantified result"
    return "Technical contribution"


def analyze_certifications_and_achievements(parsed_resume: Dict[str, Any]) -> Dict[str, Any]:
    """
    Perform Phase 9.2 certification and achievement intelligence on parse_resume() output.
    """
    if not isinstance(parsed_resume, dict) or not parsed_resume:
        raise AchievementAnalysisError("Parsed resume must be a non-empty dictionary.")

    # 1. Certification Intelligence
    certs_raw = parsed_resume.get("certifications")
    certs = certs_raw if isinstance(certs_raw, dict) else {}
    cert_entries = certs.get("entries") if isinstance(certs.get("entries"), list) else []
    cert_sections = certs.get("certification_sections") if isinstance(certs.get("certification_sections"), list) else []
    cert_text_all = "\n".join(str(s) for s in cert_sections)

    # Map credential IDs found in raw certification lines
    cred_ids_found = _CREDENTIAL_ID_REGEX.findall(cert_text_all)
    structured_certs: List[Dict[str, Any]] = []
    incomplete_certs: List[Dict[str, Any]] = []

    for idx, entry in enumerate(cert_entries):
        if not isinstance(entry, dict):
            continue
        name = entry.get("name")
        issuer = entry.get("issuer")
        issue_date = entry.get("issue_date")
        expiry_date = entry.get("expiry_date")
        url = entry.get("url")

        # Match credential ID if present on the cert name line or in lines following it before next cert
        cred_id = entry.get("credential_id")
        if not cred_id and isinstance(name, str):
            other_names = [
                str(e.get("name", "")).lower()
                for j, e in enumerate(cert_entries)
                if j != idx and isinstance(e, dict) and e.get("name")
            ]
            in_block = False
            for ln in cert_text_all.splitlines():
                ln_low = ln.lower()
                if name.lower() in ln_low:
                    in_block = True
                elif in_block and any(on and on in ln_low for on in other_names):
                    break
                if in_block:
                    m = _CREDENTIAL_ID_REGEX.search(ln)
                    if m:
                        cred_id = m.group(1)
                        break
        if not cred_id and len(cert_entries) == 1 and cred_ids_found:
            cred_id = cred_ids_found[0]

        missing_fields = [
            f for f, v in (("issuer", issuer), ("issue_date", issue_date))
            if not v
        ]
        record = {
            "name": name,
            "issuing_organization": issuer,
            "issue_date": issue_date,
            "expiration_date": expiry_date,
            "credential_id": cred_id,
            "credential_url": url,
            "is_complete": len(missing_fields) == 0,
            "missing_fields": missing_fields,
        }
        structured_certs.append(record)
        if missing_fields:
            incomplete_certs.append({"name": name, "missing_fields": missing_fields})

    # 2. Achievement Intelligence
    ach_raw = parsed_resume.get("achievements")
    ach = ach_raw if isinstance(ach_raw, dict) else {}
    ach_titles = ach.get("achievement_titles") if isinstance(ach.get("achievement_titles"), list) else []

    ctx = parsed_resume.get("contextual_analysis")
    ctx_sentences = ctx.get("sentences") if isinstance(ctx, dict) and isinstance(ctx.get("sentences"), list) else []

    publications = parsed_resume.get("publications") if isinstance(parsed_resume.get("publications"), list) else []

    raw_candidates: List[Dict[str, Any]] = []
    for t in ach_titles:
        if isinstance(t, str) and t.strip():
            raw_candidates.append({"text": t.strip(), "source": "achievements", "is_pub": False})
    for s in ctx_sentences:
        if not isinstance(s, dict):
            continue
        cls = s.get("classification")
        sec = s.get("section")
        txt = str(s.get("text") or "").strip()
        if not txt or sec == "achievements":
            continue
        if cls == "achievement" or (
            cls == "responsibility"
            and (_QUANTIFIED_METRIC_REGEX.search(txt) or _LEADERSHIP_REGEX.search(txt))
        ):
            raw_candidates.append({"text": txt, "source": sec or "experience", "is_pub": False})
    for p in publications:
        if isinstance(p, str) and p.strip():
            raw_candidates.append({"text": p.strip(), "source": "publications", "is_pub": True})

    seen_norm: set = set()
    duplicate_achievements: List[str] = []
    structured_achievements: List[Dict[str, Any]] = []
    category_counts: Dict[str, int] = defaultdict(int)
    unclear_statements: List[str] = []
    missing_measurable_context: List[str] = []

    for cand in raw_candidates:
        raw_txt = cand["text"]
        cleaned = re.sub(r"^[•●▪◦‣*+\-\s]+", "", raw_txt).strip()
        norm = re.sub(r"\s+", " ", cleaned.lower()).rstrip(".")
        if not norm:
            continue
        if norm in seen_norm:
            duplicate_achievements.append(cleaned)
            continue
        seen_norm.add(norm)

        metrics = _QUANTIFIED_METRIC_REGEX.findall(cleaned)
        category = _classify_achievement(cleaned, is_publication=cand["is_pub"])
        category_counts[category] += 1

        is_quantified = bool(metrics)
        if len(cleaned.split()) < 5:
            unclear_statements.append(cleaned)
        elif not is_quantified and category in {"Quantified result", "Technical contribution"}:
            missing_measurable_context.append(cleaned)

        structured_achievements.append({
            "text": cleaned,
            "source_section": cand["source"],
            "evidence_category": category,
            "is_quantified": is_quantified,
            "extracted_metrics": metrics,
        })

    return {
        "certifications": {
            "total": len(structured_certs),
            "entries": structured_certs,
            "incomplete_certifications": incomplete_certs,
        },
        "achievements": {
            "total": len(structured_achievements),
            "quantified_count": sum(1 for a in structured_achievements if a["is_quantified"]),
            "entries": structured_achievements,
            "category_distribution": dict(sorted(category_counts.items())),
        },
        "quality_checks": {
            "duplicate_achievements": duplicate_achievements,
            "unclear_statements": unclear_statements,
            "missing_measurable_context": missing_measurable_context,
            "incomplete_certifications": incomplete_certs,
        },
        "summary": (
            f"Analyzed {len(structured_certs)} certification(s) ({len(incomplete_certs)} incomplete) "
            f"and {len(structured_achievements)} achievement(s) "
            f"({sum(1 for a in structured_achievements if a['is_quantified'])} quantified)."
        ),
    }
