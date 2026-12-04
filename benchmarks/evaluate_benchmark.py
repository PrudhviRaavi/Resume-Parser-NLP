"""
Offline Deterministic Benchmark Evaluator (Phase 8.3).

Evaluates Resume-Parser-NLP against the manually authored Phase 8.2
ground-truth annotations across TXT, PDF, and DOCX formats.

Does not modify parser behavior or ground-truth files.
"""

import json
import re
import time
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from modules.document_reader import extract_text
from modules.resume_parser import parse_resume


class BenchmarkEvaluationError(Exception):
    """Raised when benchmark evaluation inputs or files are invalid."""


_MONTH_MAP = {
    "january": "jan", "february": "feb", "march": "mar", "april": "apr",
    "may": "may", "june": "jun", "july": "jul", "august": "aug",
    "september": "sep", "sept": "sep", "october": "oct",
    "november": "nov", "december": "dec",
}


def normalize_text(value: Any) -> str:
    """Normalize text for deterministic comparison (NFKC, lowercase, single spaces)."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value))
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text


def normalize_url(value: Any) -> str:
    """Normalize URLs by removing scheme, www., and trailing slashes."""
    text = normalize_text(value)
    if not text:
        return ""
    text = re.sub(r"^https?://", "", text)
    text = re.sub(r"^www\.", "", text)
    return text.rstrip("/")


def normalize_phone(value: Any) -> str:
    """Normalize phone numbers to digits only."""
    if value is None:
        return ""
    return re.sub(r"\D", "", str(value))


def normalize_date(value: Any) -> str:
    """Normalize common resume date formats deterministically."""
    text = normalize_text(value).replace(".", "")
    if not text:
        return ""
    if text in {"present", "current", "currently", "ongoing", "till date", "to date"}:
        return "present"
    # YYYY/MM or MM/YYYY
    m_ym = re.fullmatch(r"(\d{4})/(\d{1,2})", text)
    if m_ym:
        return f"{m_ym.group(1)}-{int(m_ym.group(2)):02d}"
    m_my = re.fullmatch(r"(\d{1,2})/(\d{4})", text)
    if m_my:
        return f"{m_my.group(2)}-{int(m_my.group(1)):02d}"
    for full, abbr in _MONTH_MAP.items():
        text = re.sub(rf"\b{full}\b", abbr, text)
    return text


def compute_prf(tp: int, fp: int, fn: int) -> Dict[str, Any]:
    """Compute precision, recall, and F1 score."""
    precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else (1.0 if fn == 0 else 0.0)
    recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else (1.0 if fp == 0 else 0.0)
    f1 = (
        round(2 * precision * recall / (precision + recall), 4)
        if (precision + recall) > 0
        else (1.0 if tp == 0 and fp == 0 and fn == 0 else 0.0)
    )
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


def _evaluate_personal_info(
    pred_pi: Dict[str, Any],
    gt_pi: Dict[str, Any],
) -> Dict[str, Any]:
    """Evaluate all 7 personal information fields conservatively."""
    fields = ("name", "email", "phone", "location", "linkedin", "github", "portfolio")
    results = {}
    correct = 0
    mismatches = []

    for field in fields:
        gt_val = gt_pi.get(field)
        pred_val = pred_pi.get(field)

        if field in {"linkedin", "github", "portfolio"}:
            gt_norm = normalize_url(gt_val)
            pred_norm = normalize_url(pred_val)
        elif field == "phone":
            gt_norm = normalize_phone(gt_val)
            pred_norm = normalize_phone(pred_val)
        else:
            gt_norm = normalize_text(gt_val)
            pred_norm = normalize_text(pred_val)

        if not gt_norm and not pred_norm:
            status = "absent_correct"
            correct += 1
        elif not gt_norm and pred_norm:
            status = "false_positive"
            mismatches.append({"section": "personal_information", "field": field, "expected": None, "actual": pred_val, "type": status})
        elif gt_norm and not pred_norm:
            status = "missed"
            mismatches.append({"section": "personal_information", "field": field, "expected": gt_val, "actual": None, "type": status})
        elif gt_norm == pred_norm:
            status = "matched"
            correct += 1
        else:
            status = "mismatch"
            mismatches.append({"section": "personal_information", "field": field, "expected": gt_val, "actual": pred_val, "type": status})

        results[field] = {
            "status": status,
            "expected": gt_val,
            "actual": pred_val,
        }

    return {
        "fields": results,
        "accuracy": round(correct / len(fields), 4),
        "mismatches": mismatches,
    }


def _evaluate_skills(
    pred_skills_dict: Dict[str, List[str]],
    gt_skills: List[str],
    fp_to_avoid: List[str],
) -> Dict[str, Any]:
    """Evaluate extracted technical skills using set-based P/R/F1."""
    pred_map = {
        normalize_text(skill): skill
        for skill_list in pred_skills_dict.values()
        if isinstance(skill_list, list)
        for skill in skill_list
        if normalize_text(skill)
    }
    gt_map = {
        normalize_text(skill): skill
        for skill in gt_skills
        if normalize_text(skill)
    }

    pred_set = set(pred_map.keys())
    gt_set = set(gt_map.keys())

    tp_keys = pred_set & gt_set
    fp_keys = pred_set - gt_set
    fn_keys = gt_set - pred_set

    metrics = compute_prf(len(tp_keys), len(fp_keys), len(fn_keys))
    avoid_violations = [
        skill for skill in fp_to_avoid
        if normalize_text(skill) in pred_set
    ]

    return {
        **metrics,
        "true_positives": sorted(gt_map[k] for k in tp_keys),
        "false_positives": sorted(pred_map[k] for k in fp_keys),
        "false_negatives": sorted(gt_map[k] for k in fn_keys),
        "avoid_list_violations": avoid_violations,
    }


def _one_to_one_match(
    gt_items: List[Dict[str, Any]],
    pred_items: List[Dict[str, Any]],
    score_fn,
) -> Tuple[List[Tuple[int, int, float]], List[int], List[int]]:
    """
    Deterministic greedy one-to-one matching between GT and predicted items.
    score_fn(gt_item, pred_item) returns > 0 if eligible to match, else 0.
    """
    candidates = []
    for gi, g in enumerate(gt_items):
        for pi, p in enumerate(pred_items):
            sc = score_fn(g, p)
            if sc > 0:
                candidates.append((sc, gi, pi))

    candidates.sort(key=lambda x: (-x[0], x[1], x[2]))
    used_gt: Set[int] = set()
    used_pred: Set[int] = set()
    matches: List[Tuple[int, int, float]] = []

    for sc, gi, pi in candidates:
        if gi not in used_gt and pi not in used_pred:
            used_gt.add(gi)
            used_pred.add(pi)
            matches.append((gi, pi, sc))

    unmatched_gt = [i for i in range(len(gt_items)) if i not in used_gt]
    unmatched_pred = [i for i in range(len(pred_items)) if i not in used_pred]
    return matches, unmatched_gt, unmatched_pred


def _evaluate_education(
    pred_entries: List[Dict[str, Any]],
    gt_entries: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate education entries with one-to-one matching."""
    def _score_edu(g, p):
        deg_match = normalize_text(g.get("degree")) and normalize_text(g.get("degree")) == normalize_text(p.get("degree"))
        inst_g = normalize_text(g.get("institution"))
        inst_p = normalize_text(p.get("institution"))
        inst_match = bool(inst_g and inst_p and (inst_g == inst_p or inst_g in inst_p or inst_p in inst_g))
        if not deg_match and not inst_match:
            return 0.0
        return (2.0 if deg_match else 0.0) + (2.0 if inst_match else 0.0)

    matches, un_gt, un_pred = _one_to_one_match(gt_entries, pred_entries, _score_edu)
    prf = compute_prf(len(matches), len(un_pred), len(un_gt))
    mismatches = []

    field_hits = {"degree": 0, "field_of_study": 0, "institution": 0, "graduation_year": 0, "score": 0}
    field_totals = {"degree": 0, "field_of_study": 0, "institution": 0, "graduation_year": 0, "score": 0}

    for gi, pi, _ in matches:
        g = gt_entries[gi]
        p = pred_entries[pi]

        for f_name, g_val, p_val in (
            ("degree", g.get("degree"), p.get("degree")),
            ("field_of_study", g.get("field_of_study"), p.get("field_of_study")),
            ("institution", g.get("institution"), p.get("institution")),
            ("graduation_year", g.get("end_year"), p.get("graduation_year") or p.get("end_year")),
            ("score", g.get("score"), p.get("score")),
        ):
            if g_val is None:
                continue
            field_totals[f_name] += 1
            if normalize_text(g_val) == normalize_text(p_val):
                field_hits[f_name] += 1
            else:
                mismatches.append({
                    "section": "education",
                    "field": f_name,
                    "expected": g_val,
                    "actual": p_val,
                    "type": "mismatch",
                })

    for gi in un_gt:
        mismatches.append({"section": "education", "field": "entry", "expected": gt_entries[gi], "actual": None, "type": "missed"})
    for pi in un_pred:
        mismatches.append({"section": "education", "field": "entry", "expected": None, "actual": pred_entries[pi], "type": "false_positive"})

    field_acc = {
        k: (round(field_hits[k] / field_totals[k], 4) if field_totals[k] > 0 else None)
        for k in field_hits
    }

    return {
        **prf,
        "gt_count": len(gt_entries),
        "pred_count": len(pred_entries),
        "field_accuracy": field_acc,
        "mismatches": mismatches,
    }


def _evaluate_experience_list(
    pred_entries: List[Dict[str, Any]],
    gt_entries: List[Dict[str, Any]],
    section_name: str,
) -> Dict[str, Any]:
    """Evaluate experience or internship entries (supporting same-company promotions)."""
    def _score_exp(g, p):
        t_g, t_p = normalize_text(g.get("job_title")), normalize_text(p.get("job_title"))
        o_g, o_p = normalize_text(g.get("organization")), normalize_text(p.get("organization"))
        s_g, s_p = normalize_date(g.get("start_date")), normalize_date(p.get("start_date"))

        title_match = bool(t_g and t_p and (t_g == t_p or t_g in t_p or t_p in t_g))
        org_match = bool(o_g and o_p and (o_g == o_p or o_g in o_p or o_p in o_g))
        start_match = bool(s_g and s_p and s_g == s_p)

        # Require at least title match OR (org match + start match) so promotions don't collapse.
        if not title_match and not (org_match and start_match):
            return 0.0
        return (2.0 if title_match else 0.0) + (1.5 if org_match else 0.0) + (1.5 if start_match else 0.0)

    matches, un_gt, un_pred = _one_to_one_match(gt_entries, pred_entries, _score_exp)
    prf = compute_prf(len(matches), len(un_pred), len(un_gt))
    mismatches = []

    field_hits = {"job_title": 0, "organization": 0, "start_date": 0, "end_date": 0, "is_current": 0}
    field_totals = {"job_title": 0, "organization": 0, "start_date": 0, "end_date": 0, "is_current": 0}

    for gi, pi, _ in matches:
        g = gt_entries[gi]
        p = pred_entries[pi]
        checks = [
            ("job_title", g.get("job_title"), p.get("job_title"), normalize_text),
            ("organization", g.get("organization"), p.get("organization"), normalize_text),
            ("start_date", g.get("start_date"), p.get("start_date"), normalize_date),
            ("end_date", g.get("end_date"), p.get("end_date"), normalize_date),
        ]
        for f_name, gv, pv, norm_fn in checks:
            if gv is None:
                continue
            field_totals[f_name] += 1
            if norm_fn(gv) == norm_fn(pv):
                field_hits[f_name] += 1
            else:
                mismatches.append({"section": section_name, "field": f_name, "expected": gv, "actual": pv, "type": "mismatch"})

        if g.get("is_current") is not None:
            field_totals["is_current"] += 1
            if bool(g.get("is_current")) == bool(p.get("is_current")):
                field_hits["is_current"] += 1
            else:
                mismatches.append({"section": section_name, "field": "is_current", "expected": g.get("is_current"), "actual": p.get("is_current"), "type": "mismatch"})

    for gi in un_gt:
        mismatches.append({"section": section_name, "field": "entry", "expected": gt_entries[gi], "actual": None, "type": "missed"})
    for pi in un_pred:
        mismatches.append({"section": section_name, "field": "entry", "expected": None, "actual": pred_entries[pi], "type": "false_positive"})

    field_acc = {
        k: (round(field_hits[k] / field_totals[k], 4) if field_totals[k] > 0 else None)
        for k in field_hits
    }

    return {
        **prf,
        "gt_count": len(gt_entries),
        "pred_count": len(pred_entries),
        "field_accuracy": field_acc,
        "mismatches": mismatches,
    }


def _evaluate_projects(
    pred_entries: List[Dict[str, Any]],
    gt_entries: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate project entries, technologies, and links."""
    def _score_proj(g, p):
        tg = normalize_text(g.get("title"))
        tp = normalize_text(p.get("title"))
        if tg and tp and tg == tp:
            return 3.0
        return 0.0

    matches, un_gt, un_pred = _one_to_one_match(gt_entries, pred_entries, _score_proj)
    prf = compute_prf(len(matches), len(un_pred), len(un_gt))
    mismatches = []
    tech_tp = tech_fp = tech_fn = 0
    link_hits = link_totals = 0

    for gi, pi, _ in matches:
        g = gt_entries[gi]
        p = pred_entries[pi]
        gt_tech = {normalize_text(t) for t in g.get("technologies", [])}
        pred_tech = {normalize_text(t) for t in p.get("technologies", [])}
        tech_tp += len(gt_tech & pred_tech)
        tech_fp += len(pred_tech - gt_tech)
        tech_fn += len(gt_tech - pred_tech)
        if gt_tech != pred_tech:
            mismatches.append({
                "section": "projects",
                "field": f"technologies ({g.get('title')})",
                "expected": sorted(gt_tech),
                "actual": sorted(pred_tech),
                "type": "mismatch",
            })

        for link_key in ("github_link", "live_link"):
            if g.get(link_key) is not None:
                link_totals += 1
                if normalize_url(g.get(link_key)) == normalize_url(p.get(link_key)):
                    link_hits += 1
                else:
                    mismatches.append({
                        "section": "projects",
                        "field": f"{link_key} ({g.get('title')})",
                        "expected": g.get(link_key),
                        "actual": p.get(link_key),
                        "type": "mismatch",
                    })

    for gi in un_gt:
        mismatches.append({"section": "projects", "field": "entry", "expected": gt_entries[gi].get("title"), "actual": None, "type": "missed"})
    for pi in un_pred:
        mismatches.append({"section": "projects", "field": "entry", "expected": None, "actual": pred_entries[pi].get("title"), "type": "false_positive"})

    return {
        **prf,
        "gt_count": len(gt_entries),
        "pred_count": len(pred_entries),
        "technologies_metrics": compute_prf(tech_tp, tech_fp, tech_fn) if (tech_tp + tech_fp + tech_fn) > 0 else None,
        "link_accuracy": round(link_hits / link_totals, 4) if link_totals > 0 else None,
        "mismatches": mismatches,
    }


def _evaluate_certifications(
    pred_entries: List[Dict[str, Any]],
    gt_entries: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate certification entries (name, issuer, issue_date)."""
    def _score_cert(g, p):
        ng = normalize_text(g.get("name"))
        np_ = normalize_text(p.get("name"))
        return 2.0 if (ng and np_ and ng == np_) else 0.0

    matches, un_gt, un_pred = _one_to_one_match(gt_entries, pred_entries, _score_cert)
    prf = compute_prf(len(matches), len(un_pred), len(un_gt))
    mismatches = []
    issuer_hits = issuer_totals = 0
    date_hits = date_totals = 0

    for gi, pi, _ in matches:
        g = gt_entries[gi]
        p = pred_entries[pi]
        if g.get("issuer") is not None:
            issuer_totals += 1
            if normalize_text(g.get("issuer")) == normalize_text(p.get("issuer")):
                issuer_hits += 1
            else:
                mismatches.append({"section": "certifications", "field": "issuer", "expected": g.get("issuer"), "actual": p.get("issuer"), "type": "mismatch"})
        if g.get("issue_date") is not None:
            date_totals += 1
            if normalize_date(g.get("issue_date")) == normalize_date(p.get("issue_date")):
                date_hits += 1
            else:
                mismatches.append({"section": "certifications", "field": "issue_date", "expected": g.get("issue_date"), "actual": p.get("issue_date"), "type": "mismatch"})

    for gi in un_gt:
        mismatches.append({"section": "certifications", "field": "entry", "expected": gt_entries[gi].get("name"), "actual": None, "type": "missed"})
    for pi in un_pred:
        mismatches.append({"section": "certifications", "field": "entry", "expected": None, "actual": pred_entries[pi].get("name"), "type": "false_positive"})

    return {
        **prf,
        "gt_count": len(gt_entries),
        "pred_count": len(pred_entries),
        "issuer_accuracy": round(issuer_hits / issuer_totals, 4) if issuer_totals > 0 else None,
        "date_accuracy": round(date_hits / date_totals, 4) if date_totals > 0 else None,
        "mismatches": mismatches,
    }


def _evaluate_achievements(
    pred_titles: List[str],
    gt_titles: List[str],
) -> Dict[str, Any]:
    """Evaluate extracted achievement items one-to-one."""
    gt_wrapped = [{"text": t} for t in gt_titles]
    pred_wrapped = [{"text": t} for t in pred_titles]

    def _score_ach(g, p):
        tg = normalize_text(g["text"]).rstrip(".")
        tp = normalize_text(p["text"]).rstrip(".")
        if tg and tp and (tg == tp or tg in tp or tp in tg):
            return 1.0
        return 0.0

    matches, un_gt, un_pred = _one_to_one_match(gt_wrapped, pred_wrapped, _score_ach)
    prf = compute_prf(len(matches), len(un_pred), len(un_gt))
    mismatches = []
    for gi in un_gt:
        mismatches.append({"section": "achievements", "field": "item", "expected": gt_titles[gi], "actual": None, "type": "missed"})
    for pi in un_pred:
        mismatches.append({"section": "achievements", "field": "item", "expected": None, "actual": pred_titles[pi], "type": "false_positive"})

    return {
        **prf,
        "gt_count": len(gt_titles),
        "pred_count": len(pred_titles),
        "mismatches": mismatches,
    }


def _evaluate_sections(
    pred_sections: List[Dict[str, Any]],
    expected_sections: List[str],
    absent_sections: List[str],
) -> Dict[str, Any]:
    """Evaluate expected vs absent section detection."""
    detected = {
        sec.get("category")
        for sec in pred_sections
        if isinstance(sec, dict) and sec.get("category") and str(sec.get("content", "")).strip()
    }
    exp_set = set(expected_sections)
    abs_set = set(absent_sections)

    correctly_detected = sorted(exp_set & detected)
    missed_expected = sorted(exp_set - detected)
    incorrectly_detected_absent = sorted(abs_set & detected)

    prf = compute_prf(
        len(correctly_detected),
        len(incorrectly_detected_absent),
        len(missed_expected),
    )

    return {
        **prf,
        "correctly_detected": correctly_detected,
        "missed_expected": missed_expected,
        "incorrectly_detected_absent": incorrectly_detected_absent,
    }


def evaluate_resume_text(
    resume_text: str,
    ground_truth: Dict[str, Any],
    source_label: str = "",
    format_type: str = "txt",
) -> Dict[str, Any]:
    """Run parse_resume() on resume_text and evaluate against ground_truth."""
    if not isinstance(resume_text, str) or not resume_text.strip():
        raise BenchmarkEvaluationError("Resume text cannot be empty.")
    if not isinstance(ground_truth, dict) or not ground_truth:
        raise BenchmarkEvaluationError("Ground truth must be a non-empty dictionary.")

    start_time = time.perf_counter()
    parsed = parse_resume(resume_text)
    runtime_ms = round((time.perf_counter() - start_time) * 1000, 2)

    pi_eval = _evaluate_personal_info(
        parsed.get("personal_information", {}),
        ground_truth.get("personal_information", {}),
    )
    skills_eval = _evaluate_skills(
        parsed.get("technical_skills", {}),
        ground_truth.get("technical_skills", []),
        ground_truth.get("false_positive_skills_to_avoid", []),
    )
    edu_eval = _evaluate_education(
        parsed.get("education", {}).get("entries", []),
        ground_truth.get("education", []),
    )
    exp_eval = _evaluate_experience_list(
        parsed.get("experience", []),
        ground_truth.get("experience", []),
        "experience",
    )
    intern_eval = _evaluate_experience_list(
        parsed.get("internships", []),
        ground_truth.get("internships", []),
        "internships",
    )
    proj_eval = _evaluate_projects(
        parsed.get("projects", {}).get("entries", []),
        ground_truth.get("projects", []),
    )
    cert_eval = _evaluate_certifications(
        parsed.get("certifications", {}).get("entries", []),
        ground_truth.get("certifications", []),
    )
    ach_eval = _evaluate_achievements(
        parsed.get("achievements", {}).get("achievement_titles", []),
        ground_truth.get("achievements", []),
    )
    sec_eval = _evaluate_sections(
        parsed.get("sections", []),
        ground_truth.get("expected_sections", []),
        ground_truth.get("absent_sections", []),
    )

    all_mismatches = (
        pi_eval["mismatches"]
        + edu_eval["mismatches"]
        + exp_eval["mismatches"]
        + intern_eval["mismatches"]
        + proj_eval["mismatches"]
        + cert_eval["mismatches"]
        + ach_eval["mismatches"]
    )
    if skills_eval["false_positives"]:
        all_mismatches.append({"section": "technical_skills", "field": "false_positives", "expected": [], "actual": skills_eval["false_positives"], "type": "false_positive"})
    if skills_eval["false_negatives"]:
        all_mismatches.append({"section": "technical_skills", "field": "false_negatives", "expected": skills_eval["false_negatives"], "actual": [], "type": "missed"})
    if sec_eval["missed_expected"]:
        all_mismatches.append({"section": "sections", "field": "missed_expected", "expected": sec_eval["missed_expected"], "actual": [], "type": "missed"})
    if sec_eval["incorrectly_detected_absent"]:
        all_mismatches.append({"section": "sections", "field": "incorrectly_detected_absent", "expected": [], "actual": sec_eval["incorrectly_detected_absent"], "type": "false_positive"})

    return {
        "benchmark_id": ground_truth.get("benchmark_id"),
        "profile_type": ground_truth.get("profile_type"),
        "source_label": source_label,
        "format": format_type,
        "runtime_ms": runtime_ms,
        "personal_information": pi_eval,
        "technical_skills": skills_eval,
        "education": edu_eval,
        "experience": exp_eval,
        "internships": intern_eval,
        "projects": proj_eval,
        "certifications": cert_eval,
        "achievements": ach_eval,
        "sections": sec_eval,
        "mismatch_count": len(all_mismatches),
        "mismatches": all_mismatches,
    }


def _aggregate_category_prf(records: List[Dict[str, Any]], key: str) -> Dict[str, Any]:
    tp = sum(r[key]["tp"] for r in records)
    fp = sum(r[key]["fp"] for r in records)
    fn = sum(r[key]["fn"] for r in records)
    return compute_prf(tp, fp, fn)


def _summarize_format(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not records:
        return {}
    avg_pi_acc = round(sum(r["personal_information"]["accuracy"] for r in records) / len(records), 4)
    avg_runtime = round(sum(r["runtime_ms"] for r in records) / len(records), 2)
    return {
        "document_count": len(records),
        "avg_runtime_ms": avg_runtime,
        "personal_info_accuracy": avg_pi_acc,
        "technical_skills": _aggregate_category_prf(records, "technical_skills"),
        "education": _aggregate_category_prf(records, "education"),
        "experience": _aggregate_category_prf(records, "experience"),
        "internships": _aggregate_category_prf(records, "internships"),
        "projects": _aggregate_category_prf(records, "projects"),
        "certifications": _aggregate_category_prf(records, "certifications"),
        "achievements": _aggregate_category_prf(records, "achievements"),
        "sections": _aggregate_category_prf(records, "sections"),
        "total_avoid_skill_violations": sum(
            len(r["technical_skills"]["avoid_list_violations"]) for r in records
        ),
    }


def _build_markdown_report(results: Dict[str, Any]) -> str:
    """Render a deterministic human-readable Markdown benchmark report."""
    lines = [
        "# Resume-Parser-NLP Benchmark Evaluation Report (Phase 8.3)",
        "",
        f"- **Total Documents Evaluated**: {results['total_documents']} "
        f"(TXT: {results['format_counts'].get('txt', 0)}, "
        f"PDF: {results['format_counts'].get('pdf', 0)}, "
        f"DOCX: {results['format_counts'].get('docx', 0)})",
        "",
        "## Aggregate Metrics by Format",
        "",
        "| Format | Docs | Avg ms | PI Acc | Skills F1 | Edu F1 | Exp F1 | Intern F1 | Proj F1 | Cert F1 | Ach F1 | Sec F1 | Avoid Violations |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for fmt, agg in results["aggregate_by_format"].items():
        lines.append(
            f"| {fmt.upper()} | {agg['document_count']} | {agg['avg_runtime_ms']} | "
            f"{agg['personal_info_accuracy']:.2%} | {agg['technical_skills']['f1']:.2%} | "
            f"{agg['education']['f1']:.2%} | {agg['experience']['f1']:.2%} | "
            f"{agg['internships']['f1']:.2%} | {agg['projects']['f1']:.2%} | "
            f"{agg['certifications']['f1']:.2%} | {agg['achievements']['f1']:.2%} | "
            f"{agg['sections']['f1']:.2%} | {agg['total_avoid_skill_violations']} |"
        )

    lines.extend(["", "## Per-Document Results & Mismatches", ""])
    for rec in results["per_document"]:
        lines.append(
            f"### {rec['benchmark_id']} ({rec['format'].upper()}) — `{rec['source_label']}` "
            f"({rec['runtime_ms']} ms, {rec['mismatch_count']} mismatch(es))"
        )
        lines.append(
            f"- PI Acc: {rec['personal_information']['accuracy']:.2%} | "
            f"Skills F1: {rec['technical_skills']['f1']:.2%} | "
            f"Edu F1: {rec['education']['f1']:.2%} | "
            f"Exp F1: {rec['experience']['f1']:.2%} | "
            f"Proj F1: {rec['projects']['f1']:.2%} | "
            f"Cert F1: {rec['certifications']['f1']:.2%} | "
            f"Ach F1: {rec['achievements']['f1']:.2%} | "
            f"Sec F1: {rec['sections']['f1']:.2%}"
        )
        if rec["technical_skills"]["avoid_list_violations"]:
            lines.append(f"- **Avoid-list violations**: {rec['technical_skills']['avoid_list_violations']}")
        for mm in rec["mismatches"]:
            lines.append(f"  - [{mm['section']}.{mm['field']}] ({mm['type']}): expected `{mm['expected']}` vs actual `{mm['actual']}`")
        lines.append("")

    return "\n".join(lines)


def run_benchmark(
    benchmarks_dir: str = "benchmarks",
    output_dir: Optional[str] = "benchmarks/results",
) -> Dict[str, Any]:
    """Run offline evaluation across TXT, PDF, and DOCX benchmark files."""
    base = Path(benchmarks_dir)
    gt_dir = base / "ground_truth"
    resumes_dir = base / "resumes"
    pdf_dir = base / "documents" / "pdf"
    docx_dir = base / "documents" / "docx"

    if not gt_dir.exists():
        raise BenchmarkEvaluationError(f"Ground truth directory not found: {gt_dir}")

    per_document: List[Dict[str, Any]] = []
    format_counts = {"txt": 0, "pdf": 0, "docx": 0}

    for gt_path in sorted(gt_dir.glob("*.json")):
        stem = gt_path.stem
        gt = json.loads(gt_path.read_text(encoding="utf-8"))

        txt_path = resumes_dir / f"{stem}.txt"
        if txt_path.exists():
            txt = txt_path.read_text(encoding="utf-8")
            per_document.append(evaluate_resume_text(txt, gt, str(txt_path), "txt"))
            format_counts["txt"] += 1

        pdf_path = pdf_dir / f"{stem}.pdf"
        if pdf_path.exists():
            pdf_text = extract_text(pdf_path.name, pdf_path.read_bytes())
            per_document.append(evaluate_resume_text(pdf_text, gt, str(pdf_path), "pdf"))
            format_counts["pdf"] += 1

        docx_path = docx_dir / f"{stem}.docx"
        if docx_path.exists():
            docx_text = extract_text(docx_path.name, docx_path.read_bytes())
            per_document.append(evaluate_resume_text(docx_text, gt, str(docx_path), "docx"))
            format_counts["docx"] += 1

    aggregate_by_format = {}
    for fmt in ("txt", "pdf", "docx"):
        subset = [r for r in per_document if r["format"] == fmt]
        if subset:
            aggregate_by_format[fmt] = _summarize_format(subset)

    results = {
        "total_documents": len(per_document),
        "format_counts": format_counts,
        "aggregate_by_format": aggregate_by_format,
        "overall_aggregate": _summarize_format(per_document),
        "per_document": per_document,
    }

    if output_dir:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "benchmark_results.json").write_text(
            json.dumps(results, indent=2, default=str),
            encoding="utf-8",
        )
        (out_path / "benchmark_report.md").write_text(
            _build_markdown_report(results),
            encoding="utf-8",
        )

    return results


if __name__ == "__main__":
    summary = run_benchmark()
    print(f"Evaluated {summary['total_documents']} documents: {summary['format_counts']}")
    for fmt, agg in summary["aggregate_by_format"].items():
        print(
            f"[{fmt.upper()}] PI={agg['personal_info_accuracy']:.2%} "
            f"SkillsF1={agg['technical_skills']['f1']:.2%} "
            f"EduF1={agg['education']['f1']:.2%} "
            f"ExpF1={agg['experience']['f1']:.2%} "
            f"InternF1={agg['internships']['f1']:.2%} "
            f"ProjF1={agg['projects']['f1']:.2%} "
            f"CertF1={agg['certifications']['f1']:.2%} "
            f"AchF1={agg['achievements']['f1']:.2%} "
            f"SecF1={agg['sections']['f1']:.2%} "
            f"AvoidViol={agg['total_avoid_skill_violations']}"
        )
