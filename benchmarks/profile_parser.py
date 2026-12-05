"""
Performance Profiler for Resume-Parser-NLP (Phase 8.6).

Measures multi-run stage-by-stage and format-by-format execution time
(mean and median ms) across TXT, PDF, and DOCX benchmark documents.
"""

import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from modules.certification_extractor import extract_certification_information
from modules.document_reader import extract_text
from modules.education_extractor import extract_education_information
from modules.experience_extractor import extract_work_experience
from modules.nlp.context_analyzer import analyze_context
from modules.nlp.nlp_engine import get_nlp_model
from modules.nlp.section_detector import detect_sections
from modules.personal_info_extractor import extract_personal_information
from modules.project_extractor import extract_project_information
from modules.resume_parser import parse_resume
from modules.skill_extractor import extract_technical_skills


def _time_call(fn: Callable, *args, **kwargs) -> float:
    """Measure a single function call in milliseconds."""
    t0 = time.perf_counter()
    fn(*args, **kwargs)
    return (time.perf_counter() - t0) * 1000.0


def profile_parser(
    benchmarks_dir: str = "benchmarks",
    runs: int = 3,
    output_dir: str = "benchmarks/results",
) -> Dict[str, Any]:
    """Run multi-iteration profiling across stages and document formats."""
    base = Path(benchmarks_dir)
    resumes_dir = base / "resumes"
    pdf_dir = base / "documents" / "pdf"
    docx_dir = base / "documents" / "docx"

    # Measure cold spaCy model load once, then warm steady-state runs.
    t_load0 = time.perf_counter()
    get_nlp_model()
    model_load_ms = round((time.perf_counter() - t_load0) * 1000.0, 2)

    documents: List[Dict[str, Any]] = []
    for p in sorted(resumes_dir.glob("*.txt")):
        documents.append({"name": p.name, "format": "txt", "path": p, "text": p.read_text(encoding="utf-8")})
    for p in sorted(pdf_dir.glob("*.pdf")):
        documents.append({"name": p.name, "format": "pdf", "path": p, "bytes": p.read_bytes()})
    for p in sorted(docx_dir.glob("*.docx")):
        documents.append({"name": p.name, "format": "docx", "path": p, "bytes": p.read_bytes()})

    # Warmup once on first TXT so spaCy/regex caches are initialized.
    if documents:
        warm_txt = documents[0].get("text") or extract_text(documents[0]["name"], documents[0]["bytes"])
        parse_resume(warm_txt)

    stage_timings: Dict[str, List[float]] = {
        "document_read": [],
        "section_detector": [],
        "context_analyzer": [],
        "personal_info": [],
        "technical_skills": [],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
        "full_parse_resume": [],
    }
    format_totals: Dict[str, List[float]] = {"txt": [], "pdf": [], "docx": []}

    for doc in documents:
        fmt = doc["format"]
        for _ in range(runs):
            if fmt == "txt":
                text = doc["text"]
                doc_ms = 0.0
            else:
                t0 = time.perf_counter()
                text = extract_text(doc["name"], doc["bytes"])
                doc_ms = (time.perf_counter() - t0) * 1000.0
                stage_timings["document_read"].append(doc_ms)

            sec_t0 = time.perf_counter()
            sections = detect_sections(text)
            stage_timings["section_detector"].append((time.perf_counter() - sec_t0) * 1000.0)

            stage_timings["context_analyzer"].append(_time_call(analyze_context, text, sections=sections))
            stage_timings["personal_info"].append(_time_call(extract_personal_information, text))
            stage_timings["technical_skills"].append(_time_call(extract_technical_skills, text))
            stage_timings["education"].append(_time_call(extract_education_information, text))
            stage_timings["experience"].append(_time_call(extract_work_experience, text))
            stage_timings["projects"].append(_time_call(extract_project_information, text))
            stage_timings["certifications"].append(_time_call(extract_certification_information, text))

            full_ms = _time_call(parse_resume, text)
            stage_timings["full_parse_resume"].append(full_ms)
            format_totals[fmt].append(doc_ms + full_ms)

    def _stats(vals: List[float]) -> Dict[str, Any]:
        if not vals:
            return {"count": 0, "mean_ms": 0.0, "median_ms": 0.0, "min_ms": 0.0, "max_ms": 0.0}
        return {
            "count": len(vals),
            "mean_ms": round(statistics.mean(vals), 2),
            "median_ms": round(statistics.median(vals), 2),
            "min_ms": round(min(vals), 2),
            "max_ms": round(max(vals), 2),
        }

    stages_summary = {k: _stats(v) for k, v in stage_timings.items()}
    formats_summary = {k: _stats(v) for k, v in format_totals.items()}

    report = {
        "runs_per_document": runs,
        "document_count": len(documents),
        "spacy_model_init_ms": model_load_ms,
        "stages": stages_summary,
        "formats": formats_summary,
    }

    if output_dir:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "performance_report.json").write_text(
            json.dumps(report, indent=2),
            encoding="utf-8",
        )
        md_lines = [
            "# Parser Performance Profile (Phase 8.6)",
            "",
            f"- **Documents Profiled**: {len(documents)} | **Runs per Document**: {runs}",
            f"- **spaCy Model Init**: {model_load_ms} ms",
            "",
            "## Format Summary (End-to-End Extract + Parse)",
            "",
            "| Format | Samples | Mean (ms) | Median (ms) | Min (ms) | Max (ms) |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for fmt, st_data in formats_summary.items():
            md_lines.append(
                f"| {fmt.upper()} | {st_data['count']} | {st_data['mean_ms']} | "
                f"{st_data['median_ms']} | {st_data['min_ms']} | {st_data['max_ms']} |"
            )
        md_lines.extend([
            "",
            "## Stage Breakdown",
            "",
            "| Stage | Samples | Mean (ms) | Median (ms) | Max (ms) |",
            "|---|---:|---:|---:|---:|",
        ])
        for stage, st_data in stages_summary.items():
            md_lines.append(
                f"| `{stage}` | {st_data['count']} | {st_data['mean_ms']} | "
                f"{st_data['median_ms']} | {st_data['max_ms']} |"
            )
        (out / "performance_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return report


if __name__ == "__main__":
    rep = profile_parser()
    print(f"spaCy init: {rep['spacy_model_init_ms']} ms")
    print("Formats:", rep["formats"])
    for st_name, st_vals in rep["stages"].items():
        print(f"  {st_name:20s}: mean={st_vals['mean_ms']:7.2f} ms  median={st_vals['median_ms']:7.2f} ms")
