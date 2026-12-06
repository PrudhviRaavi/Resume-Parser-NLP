"""
Tests for Phase 8.3 Offline Benchmark Evaluator.
"""

import json
from pathlib import Path

from benchmarks.evaluate_benchmark import (
    BenchmarkEvaluationError,
    compute_prf,
    evaluate_resume_text,
    normalize_date,
    normalize_phone,
    normalize_text,
    normalize_url,
    run_benchmark,
)
from modules.document_reader import extract_text


def test_normalization_and_prf_metrics():
    assert normalize_text("  Hello   WORLD \n") == "hello world"
    assert normalize_url("https://www.GitHub.com/User/Repo/") == "github.com/user/repo"
    assert normalize_phone("+91 (981) 122-3344") == "919811223344"
    assert normalize_date("January 2023") == "jan 2023"
    assert normalize_date("2022/09") == "2022-09"
    assert normalize_date("03/2020") == "2020-03"
    assert normalize_date("Ongoing") == "present"

    m = compute_prf(tp=3, fp=1, fn=2)
    assert m["precision"] == 0.75
    assert m["recall"] == 0.6
    assert m["f1"] == 0.6667

    empty_m = compute_prf(0, 0, 0)
    assert empty_m["f1"] == 1.0
    print("Normalization & PRF metrics: PASSED")


def test_evaluate_known_resume_and_one_to_one():
    txt = Path("benchmarks/resumes/03_same_company_promotions.txt").read_text(encoding="utf-8")
    gt = json.loads(Path("benchmarks/ground_truth/03_same_company_promotions.json").read_text(encoding="utf-8"))

    res = evaluate_resume_text(txt, gt, source_label="03_same_company_promotions.txt", format_type="txt")
    assert res["benchmark_id"] == "BM-03"
    assert res["personal_information"]["fields"]["email"]["status"] == "matched"
    assert res["personal_information"]["fields"]["portfolio"]["status"] == "absent_correct"
    assert res["experience"]["gt_count"] == 3
    # One-to-one matching must never let matched_count exceed min(gt, pred)
    assert res["experience"]["tp"] <= min(res["experience"]["gt_count"], res["experience"]["pred_count"])
    print("Known resume & one-to-one matching: PASSED")


def test_false_positive_avoid_and_empty_categories():
    txt = Path("benchmarks/resumes/06_incomplete_missing_sections.txt").read_text(encoding="utf-8")
    gt = json.loads(Path("benchmarks/ground_truth/06_incomplete_missing_sections.json").read_text(encoding="utf-8"))

    res = evaluate_resume_text(txt, gt, format_type="txt")
    assert res["education"]["f1"] == 1.0
    assert res["experience"]["f1"] == 1.0
    assert res["projects"]["f1"] == 1.0
    assert res["certifications"]["f1"] == 1.0
    assert res["achievements"]["f1"] == 1.0

    # Prose "express" in BM-02 should be caught in avoid_list_violations if parser matches it.
    txt2 = Path("benchmarks/resumes/02_experienced_multi_role.txt").read_text(encoding="utf-8")
    gt2 = json.loads(Path("benchmarks/ground_truth/02_experienced_multi_role.json").read_text(encoding="utf-8"))
    res2 = evaluate_resume_text(txt2, gt2, format_type="txt")
    assert "avoid_list_violations" in res2["technical_skills"]
    print("Empty categories & avoid-list detection: PASSED")


def test_pdf_and_docx_evaluation_paths(tmp_path=None):
    gt = json.loads(Path("benchmarks/ground_truth/01_fresher_standard.json").read_text(encoding="utf-8"))

    pdf_bytes = Path("benchmarks/documents/pdf/01_fresher_standard.pdf").read_bytes()
    pdf_txt = extract_text("01_fresher_standard.pdf", pdf_bytes)
    pdf_res = evaluate_resume_text(pdf_txt, gt, source_label="01_fresher_standard.pdf", format_type="pdf")
    assert pdf_res["format"] == "pdf"
    assert pdf_res["personal_information"]["fields"]["email"]["status"] == "matched"

    docx_bytes = Path("benchmarks/documents/docx/01_fresher_standard.docx").read_bytes()
    docx_txt = extract_text("01_fresher_standard.docx", docx_bytes)
    docx_res = evaluate_resume_text(docx_txt, gt, source_label="01_fresher_standard.docx", format_type="docx")
    assert docx_res["format"] == "docx"
    assert docx_res["personal_information"]["fields"]["email"]["status"] == "matched"
    print("PDF & DOCX evaluation paths: PASSED")


def test_report_generation_and_malformed_inputs():
    out_dir = Path("benchmarks/results")
    summary = run_benchmark(benchmarks_dir="benchmarks", output_dir=str(out_dir))
    assert summary["total_documents"] == 21
    assert (out_dir / "benchmark_results.json").exists()
    assert (out_dir / "benchmark_report.md").exists()

    for bad_txt in ("", "   ", None):
        try:
            evaluate_resume_text(bad_txt, {"benchmark_id": "X"})
            raise AssertionError("Expected BenchmarkEvaluationError")
        except BenchmarkEvaluationError:
            pass

    for bad_gt in ({}, None, "invalid"):
        try:
            evaluate_resume_text("Valid text", bad_gt)
            raise AssertionError("Expected BenchmarkEvaluationError")
        except BenchmarkEvaluationError:
            pass

    print("Report generation & malformed input handling: PASSED")


if __name__ == "__main__":
    print("\n========== BENCHMARK EVALUATOR TESTS ==========\n")
    test_normalization_and_prf_metrics()
    test_evaluate_known_resume_and_one_to_one()
    test_false_positive_avoid_and_empty_categories()
    test_pdf_and_docx_evaluation_paths()
    test_report_generation_and_malformed_inputs()
    print("\n========== ALL EVALUATOR TESTS PASSED ==========")
