"""
Automated Benchmark Regression Gate (Phase 8.5).

Compares current Phase 8.3 benchmark results against the frozen Phase 8.4.4
baseline (benchmarks/baseline.json) separately for TXT, PDF, and DOCX.

Exits 0 on PASS and non-zero on FAIL or schema/input error.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is on sys.path when invoked as `python benchmarks/regression_gate.py`
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from benchmarks.evaluate_benchmark import run_benchmark


class RegressionGateError(Exception):
    """Raised when baseline or benchmark results are missing or incompatible."""


METRIC_CATEGORIES = (
    "technical_skills",
    "education",
    "experience",
    "internships",
    "projects",
    "certifications",
    "achievements",
    "sections",
)
PRF_KEYS = ("precision", "recall", "f1")
DEFAULT_ACCURACY_TOLERANCE = 0.01  # 1 percentage point (raw 0..1 scale)
DEFAULT_RUNTIME_WARN_RATIO = 1.25  # +25% slowdown warning threshold
_EPS = 1e-9


def load_json_file(path: Path, label: str) -> Dict[str, Any]:
    """Load and validate a JSON file."""
    if not path.exists():
        raise RegressionGateError(f"{label} file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise RegressionGateError(f"Invalid JSON in {label} ({path}): {err}") from err
    if not isinstance(data, dict) or not data:
        raise RegressionGateError(f"{label} must be a non-empty JSON object: {path}")
    return data


def _validate_format_block(block: Any, fmt: str, source_label: str) -> Dict[str, Any]:
    """Validate that a per-format aggregate block contains all required metrics."""
    if not isinstance(block, dict):
        raise RegressionGateError(f"{source_label} missing format block for '{fmt}'.")

    required_top = {"personal_info_accuracy", "total_avoid_skill_violations", "avg_runtime_ms"}
    missing_top = required_top - set(block.keys())
    if missing_top:
        raise RegressionGateError(
            f"{source_label} format '{fmt}' missing required keys: {sorted(missing_top)}"
        )

    if not isinstance(block["personal_info_accuracy"], (int, float)):
        raise RegressionGateError(f"{source_label} format '{fmt}' invalid personal_info_accuracy.")
    if not isinstance(block["total_avoid_skill_violations"], int):
        raise RegressionGateError(f"{source_label} format '{fmt}' invalid total_avoid_skill_violations.")

    for cat in METRIC_CATEGORIES:
        cat_block = block.get(cat)
        if not isinstance(cat_block, dict):
            raise RegressionGateError(f"{source_label} format '{fmt}' missing category '{cat}'.")
        for key in PRF_KEYS:
            if not isinstance(cat_block.get(key), (int, float)):
                raise RegressionGateError(
                    f"{source_label} format '{fmt}' category '{cat}' missing numeric '{key}'."
                )

    return block


def compare_against_baseline(
    baseline: Dict[str, Any],
    current: Dict[str, Any],
    tolerance: float = DEFAULT_ACCURACY_TOLERANCE,
    runtime_warn_ratio: float = DEFAULT_RUNTIME_WARN_RATIO,
) -> Dict[str, Any]:
    """
    Compare current benchmark results against a frozen baseline per format.

    Returns a structured regression report dict with status PASS or FAIL.
    """
    if not isinstance(baseline, dict) or "aggregate_by_format" not in baseline:
        raise RegressionGateError("Baseline JSON missing 'aggregate_by_format'.")
    if not isinstance(current, dict) or "aggregate_by_format" not in current:
        raise RegressionGateError("Current benchmark JSON missing 'aggregate_by_format'.")

    base_formats = baseline["aggregate_by_format"]
    curr_formats = current["aggregate_by_format"]
    if not isinstance(base_formats, dict) or not base_formats:
        raise RegressionGateError("Baseline 'aggregate_by_format' must be a non-empty mapping.")
    if not isinstance(curr_formats, dict) or not curr_formats:
        raise RegressionGateError("Current 'aggregate_by_format' must be a non-empty mapping.")

    improved_metrics: List[Dict[str, Any]] = []
    unchanged_metrics: List[Dict[str, Any]] = []
    within_tolerance_declines: List[Dict[str, Any]] = []
    regressed_metrics: List[Dict[str, Any]] = []
    avoid_violation_changes: List[Dict[str, Any]] = []
    false_positive_changes: List[Dict[str, Any]] = []
    performance_warnings: List[Dict[str, Any]] = []
    format_comparisons: Dict[str, Any] = {}
    failure_reasons: List[str] = []

    for fmt, raw_base in sorted(base_formats.items()):
        if fmt not in curr_formats:
            raise RegressionGateError(f"Current benchmark results missing format '{fmt}' present in baseline.")

        base_blk = _validate_format_block(raw_base, fmt, "Baseline")
        curr_blk = _validate_format_block(curr_formats[fmt], fmt, "Current")

        # 1. Compare accuracy / P / R / F1 metrics
        metric_pairs: List[tuple] = [
            ("personal_info_accuracy", float(base_blk["personal_info_accuracy"]), float(curr_blk["personal_info_accuracy"]))
        ]
        for cat in METRIC_CATEGORIES:
            for key in PRF_KEYS:
                metric_pairs.append((
                    f"{cat}.{key}",
                    float(base_blk[cat][key]),
                    float(curr_blk[cat][key]),
                ))

        fmt_regressions = 0
        fmt_improvements = 0

        for metric_name, b_val, c_val in metric_pairs:
            delta = c_val - b_val
            entry = {
                "format": fmt,
                "metric": metric_name,
                "baseline": b_val,
                "current": c_val,
                "delta": round(delta, 6),
            }
            if delta > _EPS:
                improved_metrics.append(entry)
                fmt_improvements += 1
            elif abs(delta) <= _EPS:
                unchanged_metrics.append(entry)
            elif -delta <= tolerance + _EPS:
                within_tolerance_declines.append(entry)
            else:
                regressed_metrics.append(entry)
                fmt_regressions += 1
                failure_reasons.append(
                    f"[{fmt.upper()}] {metric_name} regressed from {b_val:.2%} to {c_val:.2%} "
                    f"(delta {delta:+.2%}, limit {-tolerance:.2%})."
                )

        # 2. Avoid-list violations
        b_avoid = int(base_blk["total_avoid_skill_violations"])
        c_avoid = int(curr_blk["total_avoid_skill_violations"])
        avoid_delta = c_avoid - b_avoid
        avoid_entry = {
            "format": fmt,
            "baseline": b_avoid,
            "current": c_avoid,
            "delta": avoid_delta,
        }
        avoid_violation_changes.append(avoid_entry)
        if avoid_delta > 0:
            failure_reasons.append(
                f"[{fmt.upper()}] Avoid-list skill violations increased from {b_avoid} to {c_avoid}."
            )

        # 3. False-positive count tracking across categories
        for cat in METRIC_CATEGORIES:
            b_fp = base_blk[cat].get("fp")
            c_fp = curr_blk[cat].get("fp")
            if isinstance(b_fp, int) and isinstance(c_fp, int) and c_fp != b_fp:
                false_positive_changes.append({
                    "format": fmt,
                    "category": cat,
                    "baseline_fp": b_fp,
                    "current_fp": c_fp,
                    "delta_fp": c_fp - b_fp,
                })

        # 4. Performance monitoring (warnings only, never fails accuracy gate)
        b_ms = float(base_blk["avg_runtime_ms"])
        c_ms = float(curr_blk["avg_runtime_ms"])
        ratio = (c_ms / b_ms) if b_ms > 0 else 1.0
        if b_ms > 0 and ratio > runtime_warn_ratio:
            performance_warnings.append({
                "format": fmt,
                "baseline_ms": b_ms,
                "current_ms": c_ms,
                "slowdown_pct": round((ratio - 1.0) * 100, 2),
                "message": (
                    f"[{fmt.upper()}] Average runtime increased by {(ratio - 1.0) * 100:.1f}% "
                    f"({b_ms:.2f} ms -> {c_ms:.2f} ms)."
                ),
            })

        format_comparisons[fmt] = {
            "document_count_baseline": base_blk.get("document_count"),
            "document_count_current": curr_blk.get("document_count"),
            "avg_runtime_ms_baseline": b_ms,
            "avg_runtime_ms_current": c_ms,
            "improvements": fmt_improvements,
            "regressions": fmt_regressions,
            "avoid_violations_baseline": b_avoid,
            "avoid_violations_current": c_avoid,
        }

    status = "FAIL" if failure_reasons else "PASS"

    return {
        "status": status,
        "tolerance": tolerance,
        "baseline_reference": {
            "baseline_phase": baseline.get("baseline_phase"),
            "commit_reference": baseline.get("commit_reference"),
            "format_counts": baseline.get("format_counts"),
        },
        "current_summary": {
            "total_documents": current.get("total_documents"),
            "format_counts": current.get("format_counts"),
        },
        "format_comparisons": format_comparisons,
        "improved_metrics": improved_metrics,
        "unchanged_metrics": unchanged_metrics,
        "within_tolerance_declines": within_tolerance_declines,
        "regressed_metrics": regressed_metrics,
        "avoid_violation_changes": avoid_violation_changes,
        "false_positive_changes": false_positive_changes,
        "performance_warnings": performance_warnings,
        "failure_reasons": failure_reasons,
    }


def build_regression_markdown(report: Dict[str, Any]) -> str:
    """Render a GitHub-readable Markdown regression report."""
    ref = report["baseline_reference"]
    lines = [
        "# Benchmark Regression Gate Report (Phase 8.5)",
        "",
        f"- **Result**: **{report['status']}**",
        f"- **Baseline**: {ref.get('baseline_phase')} (commit `{ref.get('commit_reference')}`)",
        f"- **Accuracy Decline Tolerance**: {report['tolerance']:.2%}",
        f"- **Regressed Metrics**: {len(report['regressed_metrics'])}",
        f"- **Improved Metrics**: {len(report['improved_metrics'])}",
        f"- **Unchanged Metrics**: {len(report['unchanged_metrics'])}",
        f"- **Performance Warnings**: {len(report['performance_warnings'])}",
        "",
        "## Format-Wise Comparison",
        "",
        "| Format | Docs (Base/Curr) | Runtime ms (Base/Curr) | Improvements | Regressions | Avoid Violations (Base/Curr) |",
        "|---|---|---|---:|---:|---|",
    ]

    for fmt, comp in report["format_comparisons"].items():
        lines.append(
            f"| {fmt.upper()} | {comp['document_count_baseline']} / {comp['document_count_current']} | "
            f"{comp['avg_runtime_ms_baseline']} / {comp['avg_runtime_ms_current']} | "
            f"{comp['improvements']} | {comp['regressions']} | "
            f"{comp['avoid_violations_baseline']} / {comp['avoid_violations_current']} |"
        )

    if report["failure_reasons"]:
        lines.extend(["", "## Failures", ""])
        for reason in report["failure_reasons"]:
            lines.append(f"- {reason}")

    if report["improved_metrics"]:
        lines.extend(["", "## Improved Metrics", ""])
        for item in report["improved_metrics"]:
            lines.append(
                f"- **[{item['format'].upper()}] {item['metric']}**: "
                f"{item['baseline']:.2%} → {item['current']:.2%} ({item['delta']:+.2%})"
            )

    if report["within_tolerance_declines"]:
        lines.extend(["", "## Declines Within Tolerance", ""])
        for item in report["within_tolerance_declines"]:
            lines.append(
                f"- **[{item['format'].upper()}] {item['metric']}**: "
                f"{item['baseline']:.2%} → {item['current']:.2%} ({item['delta']:+.2%})"
            )

    if report["false_positive_changes"]:
        lines.extend(["", "## False Positive Count Changes", ""])
        for item in report["false_positive_changes"]:
            lines.append(
                f"- **[{item['format'].upper()}] {item['category']}**: "
                f"FP {item['baseline_fp']} → {item['current_fp']} ({item['delta_fp']:+d})"
            )

    if report["performance_warnings"]:
        lines.extend(["", "## Performance Warnings", ""])
        for w in report["performance_warnings"]:
            lines.append(f"- {w['message']}")

    return "\n".join(lines) + "\n"


def run_regression_gate(
    baseline_path: str = "benchmarks/baseline.json",
    results_path: str = "benchmarks/results/benchmark_results.json",
    output_dir: Optional[str] = "benchmarks/results",
    compare_only: bool = False,
    benchmarks_dir: str = "benchmarks",
    tolerance: float = DEFAULT_ACCURACY_TOLERANCE,
) -> Dict[str, Any]:
    """Run the benchmark (unless compare_only=True) and evaluate against baseline."""
    baseline = load_json_file(Path(baseline_path), "Baseline")

    if compare_only:
        current = load_json_file(Path(results_path), "Benchmark results")
    else:
        current = run_benchmark(benchmarks_dir=benchmarks_dir, output_dir=output_dir)

    report = compare_against_baseline(baseline, current, tolerance=tolerance)

    if output_dir:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "regression_report.json").write_text(
            json.dumps(report, indent=2),
            encoding="utf-8",
        )
        (out / "regression_report.md").write_text(
            build_regression_markdown(report),
            encoding="utf-8",
        )

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Resume-Parser-NLP benchmark regression gate.")
    parser.add_argument("--baseline", default="benchmarks/baseline.json", help="Path to frozen baseline JSON.")
    parser.add_argument("--results", default="benchmarks/results/benchmark_results.json", help="Path to existing results JSON when using --compare-only.")
    parser.add_argument("--output-dir", default="benchmarks/results", help="Directory for regression reports.")
    parser.add_argument("--compare-only", action="store_true", help="Compare existing benchmark_results.json without rerunning extraction.")
    parser.add_argument("--tolerance", type=float, default=DEFAULT_ACCURACY_TOLERANCE, help="Allowed accuracy decline (default: 0.01 = 1pp).")
    args = parser.parse_args()

    try:
        report = run_regression_gate(
            baseline_path=args.baseline,
            results_path=args.results,
            output_dir=args.output_dir,
            compare_only=args.compare_only,
            tolerance=args.tolerance,
        )
    except RegressionGateError as err:
        print(f"[REGRESSION GATE ERROR] {err}")
        return 2

    print(
        f"Regression Gate Status: {report['status']} | "
        f"Baseline: {report['baseline_reference'].get('baseline_phase')} "
        f"({report['baseline_reference'].get('commit_reference')})"
    )
    print(
        f"Improved: {len(report['improved_metrics'])} | "
        f"Unchanged: {len(report['unchanged_metrics'])} | "
        f"Within-tolerance: {len(report['within_tolerance_declines'])} | "
        f"Regressed: {len(report['regressed_metrics'])} | "
        f"Perf warnings: {len(report['performance_warnings'])}"
    )
    for w in report["performance_warnings"]:
        print(f"WARNING: {w['message']}")
    for r in report["failure_reasons"]:
        print(f"FAILURE: {r}")

    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
