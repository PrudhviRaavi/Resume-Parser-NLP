"""
Tests for Phase 8.8 Cross-Format Consistency Evaluator.
"""

from pathlib import Path

from benchmarks.cross_format_evaluator import (
    CrossFormatEvaluationError,
    compare_parsed_formats,
    evaluate_cross_format,
)


def test_identical_and_differing_parsed_outputs():
    sample = {
        "personal_information": {"name": "Alex Doe", "email": "alex@example.com", "phone": "+1 555 234 5678"},
        "technical_skills": {"Programming Languages": ["Python", "Go"]},
        "sections": [{"category": "skills", "content": "Python, Go"}],
        "education": {"entries": [{"degree": "Bachelor of Technology", "institution": "State Univ"}]},
        "experience": [{"job_title": "Engineer", "organization": "Acme", "start_date": "2022/09"}],
        "internships": [],
        "projects": {"entries": [{"title": "Parser"}]},
        "certifications": {"entries": [{"name": "AWS Cloud Practitioner"}]},
        "achievements": {"achievement_titles": ["Hackathon Winner."]},
    }
    same = compare_parsed_formats(sample, sample, "txt", "pdf")
    assert same["overall_parity"] == 1.0
    assert same["difference_count"] == 0

    diff = {**sample, "technical_skills": {"Programming Languages": ["Python"]}}
    d_res = compare_parsed_formats(sample, diff, "txt", "docx")
    assert d_res["skills_parity"] == 0.5
    assert d_res["difference_count"] == 1
    print("Identical & differing cross-format comparison: PASSED")


def test_benchmark_cross_format_evaluation():
    rep = evaluate_cross_format(benchmarks_dir="benchmarks", output_dir="benchmarks/results")
    assert rep["total_comparisons"] == 11  # 5 PDF + 6 DOCX
    assert rep["avg_overall_parity"] >= 0.90
    assert Path("benchmarks/results/cross_format_report.json").exists()
    assert Path("benchmarks/results/cross_format_report.md").exists()

    try:
        evaluate_cross_format(benchmarks_dir="benchmarks/nonexistent_dir", output_dir=None)
        raise AssertionError("Expected CrossFormatEvaluationError")
    except CrossFormatEvaluationError:
        pass
    print("Benchmark cross-format evaluation & report generation: PASSED")


if __name__ == "__main__":
    print("\n========== CROSS-FORMAT CONSISTENCY TESTS ==========\n")
    test_identical_and_differing_parsed_outputs()
    test_benchmark_cross_format_evaluation()
    print("\n========== ALL CROSS-FORMAT TESTS PASSED ==========")
