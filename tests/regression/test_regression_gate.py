"""
Tests for Phase 8.5 Automated Benchmark Regression Gate.
Uses in-memory and temporary fixtures; never modifies benchmarks/baseline.json.
"""

import copy
import json
import tempfile
from pathlib import Path

from benchmarks.regression_gate import (
    RegressionGateError,
    compare_against_baseline,
    run_regression_gate,
)


def _sample_baseline():
    return json.loads(Path("benchmarks/baseline.json").read_text(encoding="utf-8"))


def test_identical_metrics_pass():
    base = _sample_baseline()
    curr = {"total_documents": 21, "format_counts": base["format_counts"], "aggregate_by_format": copy.deepcopy(base["aggregate_by_format"])}
    report = compare_against_baseline(base, curr)
    assert report["status"] == "PASS"
    assert report["regressed_metrics"] == []
    assert report["improved_metrics"] == []
    assert report["failure_reasons"] == []
    print("Identical metrics PASS: PASSED")


def test_improvement_passes():
    base = _sample_baseline()
    curr = {"total_documents": 21, "format_counts": base["format_counts"], "aggregate_by_format": copy.deepcopy(base["aggregate_by_format"])}
    curr["aggregate_by_format"]["pdf"]["certifications"]["f1"] = 0.95
    report = compare_against_baseline(base, curr)
    assert report["status"] == "PASS"
    assert any(m["format"] == "pdf" and m["metric"] == "certifications.f1" for m in report["improved_metrics"])
    print("Improvement PASS: PASSED")


def test_decline_within_tolerance_passes():
    base = _sample_baseline()
    curr = {"total_documents": 21, "format_counts": base["format_counts"], "aggregate_by_format": copy.deepcopy(base["aggregate_by_format"])}
    orig = curr["aggregate_by_format"]["txt"]["technical_skills"]["f1"]
    curr["aggregate_by_format"]["txt"]["technical_skills"]["f1"] = round(orig - 0.009, 4)
    report = compare_against_baseline(base, curr)
    assert report["status"] == "PASS"
    assert len(report["within_tolerance_declines"]) == 1
    assert report["regressed_metrics"] == []
    print("Decline within 1pp tolerance PASS: PASSED")


def test_decline_over_tolerance_fails():
    base = _sample_baseline()
    curr = {"total_documents": 21, "format_counts": base["format_counts"], "aggregate_by_format": copy.deepcopy(base["aggregate_by_format"])}
    orig = curr["aggregate_by_format"]["docx"]["education"]["f1"]
    curr["aggregate_by_format"]["docx"]["education"]["f1"] = round(orig - 0.02, 4)
    report = compare_against_baseline(base, curr)
    assert report["status"] == "FAIL"
    assert any(m["format"] == "docx" and m["metric"] == "education.f1" for m in report["regressed_metrics"])
    assert len(report["failure_reasons"]) >= 1
    print("Decline > 1pp FAIL: PASSED")


def test_avoid_list_violation_increase_fails():
    base = _sample_baseline()
    curr = {"total_documents": 21, "format_counts": base["format_counts"], "aggregate_by_format": copy.deepcopy(base["aggregate_by_format"])}
    curr["aggregate_by_format"]["txt"]["total_avoid_skill_violations"] += 1
    report = compare_against_baseline(base, curr)
    assert report["status"] == "FAIL"
    assert any("Avoid-list" in r for r in report["failure_reasons"])
    print("Avoid-list violation increase FAIL: PASSED")


def test_missing_metrics_and_incompatible_schemas():
    base = _sample_baseline()
    # Missing category metric
    bad_curr = {"aggregate_by_format": copy.deepcopy(base["aggregate_by_format"])}
    del bad_curr["aggregate_by_format"]["txt"]["experience"]
    try:
        compare_against_baseline(base, bad_curr)
        raise AssertionError("Expected RegressionGateError for missing category")
    except RegressionGateError:
        pass

    # Missing format
    bad_fmt = {"aggregate_by_format": {"txt": copy.deepcopy(base["aggregate_by_format"]["txt"])}}
    try:
        compare_against_baseline(base, bad_fmt)
        raise AssertionError("Expected RegressionGateError for missing PDF/DOCX format")
    except RegressionGateError:
        pass

    # Missing baseline file
    try:
        run_regression_gate(baseline_path="benchmarks/nonexistent_baseline.json", compare_only=True, output_dir=None)
        raise AssertionError("Expected RegressionGateError for missing baseline")
    except RegressionGateError:
        pass

    print("Missing metrics & incompatible schemas: PASSED")


def test_performance_warning_does_not_fail_accuracy():
    base = _sample_baseline()
    curr = {"total_documents": 21, "format_counts": base["format_counts"], "aggregate_by_format": copy.deepcopy(base["aggregate_by_format"])}
    curr["aggregate_by_format"]["pdf"]["avg_runtime_ms"] *= 1.5  # +50% slowdown
    report = compare_against_baseline(base, curr)
    assert report["status"] == "PASS"
    assert len(report["performance_warnings"]) == 1
    assert report["performance_warnings"][0]["format"] == "pdf"
    print("Performance warning without accuracy FAIL: PASSED")


def test_format_independence_and_temp_report_generation():
    base = _sample_baseline()
    curr = {"total_documents": 21, "format_counts": base["format_counts"], "aggregate_by_format": copy.deepcopy(base["aggregate_by_format"])}
    # Large improvement in TXT must NOT mask a >1pp regression in PDF
    curr["aggregate_by_format"]["txt"]["technical_skills"]["f1"] = 1.0
    curr["aggregate_by_format"]["pdf"]["personal_info_accuracy"] -= 0.05
    report = compare_against_baseline(base, curr)
    assert report["status"] == "FAIL"
    assert any(m["format"] == "txt" for m in report["improved_metrics"])
    assert any(m["format"] == "pdf" for m in report["regressed_metrics"])

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        b_path = tmp / "baseline.json"
        r_path = tmp / "results.json"
        out_dir = tmp / "out"
        b_path.write_text(json.dumps(base), encoding="utf-8")
        r_path.write_text(json.dumps({
            "total_documents": 21,
            "format_counts": base["format_counts"],
            "aggregate_by_format": base["aggregate_by_format"],
        }), encoding="utf-8")
        rep = run_regression_gate(
            baseline_path=str(b_path),
            results_path=str(r_path),
            output_dir=str(out_dir),
            compare_only=True,
        )
        assert rep["status"] == "PASS"
        assert (out_dir / "regression_report.json").exists()
        assert (out_dir / "regression_report.md").exists()

    print("Format independence & report generation: PASSED")


if __name__ == "__main__":
    print("\n========== REGRESSION GATE TESTS ==========\n")
    test_identical_metrics_pass()
    test_improvement_passes()
    test_decline_within_tolerance_passes()
    test_decline_over_tolerance_fails()
    test_avoid_list_violation_increase_fails()
    test_missing_metrics_and_incompatible_schemas()
    test_performance_warning_does_not_fail_accuracy()
    test_format_independence_and_temp_report_generation()
    print("\n========== ALL REGRESSION GATE TESTS PASSED ==========")
