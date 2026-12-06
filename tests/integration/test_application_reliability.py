"""
Tests for Phase 10.8 Application Reliability and Error Recovery.
"""

from analytics.dashboard_helpers import run_resume_analytics
from analytics.explainable_job_matcher import (
    ExplainableJobMatchError,
    explain_job_match,
)
from analytics.multi_job_matcher import (
    MultiJobMatchError,
    evaluate_candidate_against_jobs,
)
from analytics.report_exporter import (
    ReportExportError,
    export_report_json,
    export_report_markdown,
    export_report_pdf,
)
from analytics.resume_comparison import ResumeComparisonError, compare_resumes
from analytics.resume_intelligence_report import generate_intelligence_report
from modules.document_reader import DocumentReadError, extract_text
from modules.ocr_processor import OCRProcessingError, extract_text_with_ocr
from modules.privacy_security import (
    PrivacySecurityError,
    compute_content_digest,
    validate_upload_security,
)
from modules.resume_parser import ResumeParsingError, parse_resume


def test_upload_and_corrupt_file_recovery():
    # 1. Empty upload
    for fn in (validate_upload_security, extract_text):
        try:
            fn("empty.pdf", b"")
            raise AssertionError("Expected error for empty upload")
        except (PrivacySecurityError, DocumentReadError):
            pass

    # 2. Unsupported formats
    for ext in ("notes.txt", "data.csv", "run.exe"):
        try:
            validate_upload_security(ext, b"hello")
            raise AssertionError(f"Expected error for {ext}")
        except PrivacySecurityError:
            pass

    # 3. Corrupt PDF
    try:
        extract_text("corrupt.pdf", b"%PDF-1.4\ncorrupt-payload")
        raise AssertionError("Expected DocumentReadError for corrupt PDF")
    except DocumentReadError:
        pass

    # 4. Corrupt DOCX
    try:
        extract_text("corrupt.docx", b"PK\x03\x04corrupt-zip-data")
        raise AssertionError("Expected DocumentReadError for corrupt DOCX")
    except DocumentReadError:
        pass

    # 5. Oversized file (> 10 MB)
    try:
        validate_upload_security("huge.pdf", b"%PDF-" + b"x" * (10 * 1024 * 1024 + 10))
        raise AssertionError("Expected PrivacySecurityError for >10 MB file")
    except PrivacySecurityError:
        pass

    print("Upload, corrupt & oversized file recovery: PASSED")


def test_large_document_and_missing_sections():
    # Large valid resume text (~500 lines)
    lines = ["MARIA GOMEZ", "maria@example.com", "SKILLS", "Python, Docker, SQL", "WORK EXPERIENCE"]
    for i in range(120):
        lines.append(f"- Built service module {i} using Python and Docker.")
    big_text = "\n".join(lines)
    parsed_big = parse_resume(big_text)
    assert parsed_big["personal_information"]["email"] == "maria@example.com"

    # Incomplete resume with missing sections (must not fabricate education/experience)
    minimal = parse_resume("ONLY A NAME\nSummary: Looking for roles.")
    assert minimal["education"].get("entries", []) == []
    assert minimal["experience"] == []
    report = generate_intelligence_report(minimal)
    assert report["job_match_and_gap_analysis"] is None
    assert report["education_summary"] == []

    # Empty resume text raises ResumeParsingError
    try:
        parse_resume("   ")
        raise AssertionError("Expected ResumeParsingError")
    except ResumeParsingError:
        pass

    print("Large document & incomplete resume handling: PASSED")


def test_successive_uploads_cache_isolation_and_config_errors():
    res_a = "ALICE ONE\nalice@one.com\nSKILLS\nPython, Rust"
    res_b = "BOB TWO\nbob@two.com\nSKILLS\nJava, Kubernetes"

    bundle_a = run_resume_analytics(res_a)
    bundle_b = run_resume_analytics(res_b)
    bundle_a_repeat = run_resume_analytics(res_a)

    # No cross-resume leakage
    assert bundle_a["parsed"]["personal_information"]["email"] == "alice@one.com"
    assert bundle_b["parsed"]["personal_information"]["email"] == "bob@two.com"
    assert bundle_a["skill_analysis"]["total_unique_skills"] == bundle_a_repeat["skill_analysis"]["total_unique_skills"]
    assert compute_content_digest(res_a.encode()) != compute_content_digest(res_b.encode())

    # Missing JD & Export failures & Invalid config weights
    try:
        explain_job_match(bundle_a["parsed"], "")
        raise AssertionError("Expected ExplainableJobMatchError")
    except ExplainableJobMatchError:
        pass

    for exporter in (export_report_json, export_report_markdown, export_report_pdf):
        try:
            exporter({})
            raise AssertionError("Expected ReportExportError")
        except ReportExportError:
            pass

    try:
        compare_resumes(
            [{"label": "A", "parsed_resume": bundle_a["parsed"]}, {"label": "B", "parsed_resume": bundle_b["parsed"]}],
            weights={"technical_skills": 0.0, "demonstrated_skills": 0.0, "education": 0.0, "relevant_experience": 0.0, "projects": 0.0, "certifications": 0.0, "achievements": 0.0, "resume_completeness": 0.0, "evidence_quality": 0.0},
        )
        raise AssertionError("Expected ResumeComparisonError for zero-sum weights")
    except ResumeComparisonError:
        pass

    try:
        evaluate_candidate_against_jobs(bundle_a["parsed"], [{"job_description": "Python"}], weights={"technical_skill_match": -1.0})
        raise AssertionError("Expected MultiJobMatchError")
    except MultiJobMatchError:
        pass

    # Optional OCR missing binary fails cleanly
    try:
        extract_text_with_ocr(b"%PDF-1.4\n", tesseract_cmd="C:/nonexistent/tesseract.exe")
        raise AssertionError("Expected OCRProcessingError")
    except OCRProcessingError:
        pass

    print("Successive uploads, cache isolation & invalid config recovery: PASSED")


if __name__ == "__main__":
    print("\n========== APPLICATION RELIABILITY TESTS ==========\n")
    test_upload_and_corrupt_file_recovery()
    test_large_document_and_missing_sections()
    test_successive_uploads_cache_isolation_and_config_errors()
    print("\n========== ALL APPLICATION RELIABILITY TESTS PASSED ==========\n")
