"""
Cross-Format Consistency Evaluator (Phase 8.8).

Compares extraction outputs for equivalent resumes across TXT, PDF, and DOCX
without modifying ground truth or forcing artificial parity.
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from benchmarks.evaluate_benchmark import (
    normalize_date,
    normalize_phone,
    normalize_text,
    normalize_url,
)
from modules.document_reader import extract_text
from modules.resume_parser import parse_resume


class CrossFormatEvaluationError(Exception):
    """Raised when cross-format evaluation cannot proceed."""


def _skill_set(parsed: Dict[str, Any]) -> Set[str]:
    skills = parsed.get("technical_skills", {})
    return {
        normalize_text(s)
        for lst in skills.values()
        if isinstance(lst, list)
        for s in lst
        if normalize_text(s)
    }


def _section_set(parsed: Dict[str, Any]) -> Set[str]:
    return {
        sec.get("category")
        for sec in parsed.get("sections", [])
        if isinstance(sec, dict) and sec.get("category") and str(sec.get("content", "")).strip()
    }


def _set_similarity(a: Set[str], b: Set[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    return round(len(a & b) / len(union), 4) if union else 1.0


def compare_parsed_formats(
    base_parsed: Dict[str, Any],
    other_parsed: Dict[str, Any],
    base_format: str = "txt",
    other_format: str = "pdf",
) -> Dict[str, Any]:
    """Compare two parsed_resume outputs for the same underlying resume."""
    differences: List[Dict[str, Any]] = []

    # 1. Personal information (7 fields)
    pi_fields = ("name", "email", "phone", "location", "linkedin", "github", "portfolio")
    pi_base = base_parsed.get("personal_information", {})
    pi_other = other_parsed.get("personal_information", {})
    pi_matches = 0
    for f in pi_fields:
        bv, ov = pi_base.get(f), pi_other.get(f)
        if f in {"linkedin", "github", "portfolio"}:
            bn, on = normalize_url(bv), normalize_url(ov)
        elif f == "phone":
            bn, on = normalize_phone(bv), normalize_phone(ov)
        else:
            bn, on = normalize_text(bv), normalize_text(ov)
        if bn == on:
            pi_matches += 1
        else:
            differences.append({
                "category": "personal_information",
                "field": f,
                base_format: bv,
                other_format: ov,
            })
    pi_parity = round(pi_matches / len(pi_fields), 4)

    # 2. Technical skills
    s_base, s_other = _skill_set(base_parsed), _skill_set(other_parsed)
    skill_parity = _set_similarity(s_base, s_other)
    if s_base != s_other:
        differences.append({
            "category": "technical_skills",
            "field": "skill_set",
            f"only_in_{base_format}": sorted(s_base - s_other),
            f"only_in_{other_format}": sorted(s_other - s_base),
        })

    # 3. Sections
    sec_base, sec_other = _section_set(base_parsed), _section_set(other_parsed)
    section_parity = _set_similarity(sec_base, sec_other)
    if sec_base != sec_other:
        differences.append({
            "category": "sections",
            "field": "detected_categories",
            f"only_in_{base_format}": sorted(sec_base - sec_other),
            f"only_in_{other_format}": sorted(sec_other - sec_base),
        })

    # 4. List-based entry counts & titles/names
    edu_b = {(normalize_text(e.get("degree")), normalize_text(e.get("institution"))) for e in base_parsed.get("education", {}).get("entries", [])}
    edu_o = {(normalize_text(e.get("degree")), normalize_text(e.get("institution"))) for e in other_parsed.get("education", {}).get("entries", [])}
    edu_parity = _set_similarity({f"{a}|{b}" for a, b in edu_b}, {f"{a}|{b}" for a, b in edu_o})
    if edu_b != edu_o:
        differences.append({"category": "education", "field": "entries", base_format: sorted(map(str, edu_b)), other_format: sorted(map(str, edu_o))})

    exp_b = {(normalize_text(e.get("job_title")), normalize_text(e.get("organization")), normalize_date(e.get("start_date"))) for e in base_parsed.get("experience", [])}
    exp_o = {(normalize_text(e.get("job_title")), normalize_text(e.get("organization")), normalize_date(e.get("start_date"))) for e in other_parsed.get("experience", [])}
    exp_parity = _set_similarity({f"{a}|{b}|{c}" for a, b, c in exp_b}, {f"{a}|{b}|{c}" for a, b, c in exp_o})
    if exp_b != exp_o:
        differences.append({"category": "experience", "field": "entries", base_format: len(exp_b), other_format: len(exp_o)})

    int_b = {(normalize_text(e.get("job_title")), normalize_text(e.get("organization"))) for e in base_parsed.get("internships", [])}
    int_o = {(normalize_text(e.get("job_title")), normalize_text(e.get("organization"))) for e in other_parsed.get("internships", [])}
    intern_parity = _set_similarity({f"{a}|{b}" for a, b in int_b}, {f"{a}|{b}" for a, b in int_o})

    proj_b = {normalize_text(e.get("title")) for e in base_parsed.get("projects", {}).get("entries", [])}
    proj_o = {normalize_text(e.get("title")) for e in other_parsed.get("projects", {}).get("entries", [])}
    proj_parity = _set_similarity(proj_b, proj_o)
    if proj_b != proj_o:
        differences.append({"category": "projects", "field": "titles", base_format: sorted(proj_b), other_format: sorted(proj_o)})

    cert_b = {normalize_text(e.get("name")) for e in base_parsed.get("certifications", {}).get("entries", [])}
    cert_o = {normalize_text(e.get("name")) for e in other_parsed.get("certifications", {}).get("entries", [])}
    cert_parity = _set_similarity(cert_b, cert_o)
    if cert_b != cert_o:
        differences.append({"category": "certifications", "field": "names", f"only_in_{base_format}": sorted(cert_b - cert_o), f"only_in_{other_format}": sorted(cert_o - cert_b)})

    ach_b = {normalize_text(t).rstrip(".") for t in base_parsed.get("achievements", {}).get("achievement_titles", [])}
    ach_o = {normalize_text(t).rstrip(".") for t in other_parsed.get("achievements", {}).get("achievement_titles", [])}
    ach_parity = _set_similarity(ach_b, ach_o)

    overall_parity = round(
        (pi_parity + skill_parity + section_parity + edu_parity + exp_parity + intern_parity + proj_parity + cert_parity + ach_parity) / 9.0,
        4,
    )

    return {
        "pair": f"{base_format}_vs_{other_format}",
        "overall_parity": overall_parity,
        "personal_info_parity": pi_parity,
        "skills_parity": skill_parity,
        "sections_parity": section_parity,
        "education_parity": edu_parity,
        "experience_parity": exp_parity,
        "internships_parity": intern_parity,
        "projects_parity": proj_parity,
        "certifications_parity": cert_parity,
        "achievements_parity": ach_parity,
        "difference_count": len(differences),
        "differences": differences,
    }


def evaluate_cross_format(
    benchmarks_dir: str = "benchmarks",
    output_dir: Optional[str] = "benchmarks/results",
) -> Dict[str, Any]:
    """Compare equivalent TXT vs PDF and TXT vs DOCX documents in benchmarks/."""
    base = Path(benchmarks_dir)
    resumes_dir = base / "resumes"
    pdf_dir = base / "documents" / "pdf"
    docx_dir = base / "documents" / "docx"

    if not resumes_dir.exists():
        raise CrossFormatEvaluationError(f"Resumes directory not found: {resumes_dir}")

    comparisons: List[Dict[str, Any]] = []

    for txt_path in sorted(resumes_dir.glob("*.txt")):
        stem = txt_path.stem
        pdf_path = pdf_dir / f"{stem}.pdf"
        docx_path = docx_dir / f"{stem}.docx"
        if not pdf_path.exists() and not docx_path.exists():
            continue

        txt_parsed = parse_resume(txt_path.read_text(encoding="utf-8"))

        if pdf_path.exists():
            pdf_parsed = parse_resume(extract_text(pdf_path.name, pdf_path.read_bytes()))
            comp = compare_parsed_formats(txt_parsed, pdf_parsed, "txt", "pdf")
            comp["stem"] = stem
            comparisons.append(comp)

        if docx_path.exists():
            docx_parsed = parse_resume(extract_text(docx_path.name, docx_path.read_bytes()))
            comp = compare_parsed_formats(txt_parsed, docx_parsed, "txt", "docx")
            comp["stem"] = stem
            comparisons.append(comp)

    if not comparisons:
        raise CrossFormatEvaluationError("No equivalent cross-format document pairs found.")

    avg_overall = round(sum(c["overall_parity"] for c in comparisons) / len(comparisons), 4)
    by_pair: Dict[str, Dict[str, Any]] = {}
    for pair in ("txt_vs_pdf", "txt_vs_docx"):
        sub = [c for c in comparisons if c["pair"] == pair]
        if sub:
            by_pair[pair] = {
                "count": len(sub),
                "avg_overall_parity": round(sum(c["overall_parity"] for c in sub) / len(sub), 4),
                "avg_skills_parity": round(sum(c["skills_parity"] for c in sub) / len(sub), 4),
                "avg_sections_parity": round(sum(c["sections_parity"] for c in sub) / len(sub), 4),
                "avg_certifications_parity": round(sum(c["certifications_parity"] for c in sub) / len(sub), 4),
            }

    report = {
        "total_comparisons": len(comparisons),
        "avg_overall_parity": avg_overall,
        "summary_by_pair": by_pair,
        "comparisons": comparisons,
    }

    if output_dir:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "cross_format_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        md_lines = [
            "# Cross-Format Consistency Report (Phase 8.8)",
            "",
            f"- **Total Comparisons**: {len(comparisons)}",
            f"- **Average Overall Parity**: {avg_overall:.2%}",
            "",
            "## Summary by Format Pair",
            "",
            "| Pair | Docs | Overall Parity | Skills Parity | Sections Parity | Certs Parity |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for pair, stats in by_pair.items():
            md_lines.append(
                f"| `{pair}` | {stats['count']} | {stats['avg_overall_parity']:.2%} | "
                f"{stats['avg_skills_parity']:.2%} | {stats['avg_sections_parity']:.2%} | "
                f"{stats['avg_certifications_parity']:.2%} |"
            )
        md_lines.extend(["", "## Per-Document Differences", ""])
        for c in comparisons:
            md_lines.append(f"- **{c['stem']} ({c['pair']})**: overall={c['overall_parity']:.2%}, diffs={c['difference_count']}")
            for d in c["differences"]:
                md_lines.append(f"  - `{d['category']}.{d['field']}`: {d}")
        (out / "cross_format_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return report


if __name__ == "__main__":
    rep = evaluate_cross_format()
    print(f"Comparisons: {rep['total_comparisons']} | Avg Overall Parity: {rep['avg_overall_parity']:.2%}")
    for pair, stats in rep["summary_by_pair"].items():
        print(f"  {pair}: overall={stats['avg_overall_parity']:.2%} skills={stats['avg_skills_parity']:.2%} certs={stats['avg_certifications_parity']:.2%}")
