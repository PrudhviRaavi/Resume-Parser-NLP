"""
Tests for Phase 7.1 Resume Extraction Validation.
"""

import copy
from pathlib import Path

from analytics.extraction_validator import (
    ExtractionValidationError,
    validate_extraction,
)
from modules.resume_parser import parse_resume


def test_complete_valid_resume():
    text = Path("test_data/sample_resume.txt").read_text(encoding="utf-8")
    parsed = parse_resume(text)
    snapshot = copy.deepcopy(parsed)

    report = validate_extraction(parsed)

    # Ensure original parsed_resume was not mutated.
    assert parsed == snapshot
    assert report["validation_status"] in {"valid", "warnings"}
    assert "field_coverage" in report
    assert report["field_coverage"]["personal_information"]["has_name"] is True
    assert report["field_coverage"]["education"]["entry_count"] >= 1
    assert report["field_coverage"]["experience"]["entry_count"] >= 1
    assert report["field_coverage"]["projects"]["entry_count"] >= 1
    assert report["summary"]
    print("Complete valid resume validation: PASSED")


def test_raw_section_text_without_entries():
    synthetic = {
        "personal_information": {"name": "Alex Doe", "email": "alex@example.com"},
        "technical_skills": {"Programming Languages": ["Python"]},
        "education": {"entries": [], "degrees": [], "education_entries": ["Some unparsed edu"]},
        "work_experience": {"experience_sections": ["Some unparsed job"]},
        "experience": [],
        "internships": [],
        "projects": {"entries": [], "project_names": [], "project_sections": ["Some unparsed proj"]},
        "certifications": {"entries": [], "certification_names": [], "certification_sections": ["Cert text"]},
        "achievements": {"achievement_titles": [], "achievement_descriptions": [], "achievement_sections": ["Ach text"]},
        "sections": [
            {"category": "education", "content": "Unparsed education text"},
            {"category": "experience", "content": "Unparsed experience text"},
            {"category": "projects", "content": "Unparsed project text"},
            {"category": "certifications", "content": "Unparsed cert text"},
            {"category": "achievements", "content": "Unparsed achievement text"},
        ],
    }

    report = validate_extraction(synthetic)
    failure_sections = {
        issue["section"]
        for issue in report["issues"]
        if issue["issue_type"] == "extraction_failure"
    }

    assert report["validation_status"] == "incomplete"
    assert {"education", "experience", "projects", "certifications", "achievements"}.issubset(failure_sections)
    print("Raw section without structured entries: PASSED")


def test_genuinely_missing_vs_extraction_failure():
    fresher_minimal = {
        "personal_information": {"name": "Samira Patel", "email": "samira@example.com"},
        "technical_skills": {"Programming Languages": ["SQL"]},
        "education": {"entries": [], "degrees": []},
        "work_experience": {},
        "experience": [],
        "internships": [],
        "projects": {"entries": [], "project_names": []},
        "certifications": {"entries": [], "certification_names": []},
        "achievements": {},
        "sections": [
            {"category": "skills", "content": "SQL"},
        ],
    }

    report = validate_extraction(fresher_minimal)
    missing_sections = {
        i["section"] for i in report["issues"] if i["issue_type"] == "missing_information"
    }
    failure_sections = {
        i["section"] for i in report["issues"] if i["issue_type"] == "extraction_failure"
    }

    assert "education" in missing_sections
    assert "experience" in missing_sections
    assert "projects" in missing_sections
    assert failure_sections == set()
    print("Missing information vs extraction failure: PASSED")


def test_invalid_and_reversed_dates():
    synthetic = {
        "personal_information": {"name": "Jordan Lee", "email": "jordan@example.com"},
        "technical_skills": {"Programming Languages": ["Python"]},
        "education": {
            "degrees": ["Bachelor of Technology"],
            "entries": [
                {"degree": "Bachelor of Technology", "institution": "State Univ", "start_year": "2026", "end_year": "2022"},
            ],
        },
        "experience": [
            {
                "job_title": "Software Engineer",
                "organization": "Acme Corp",
                "start_date": "Jan 2025",
                "end_date": "Jan 2023",
            },
            {
                "job_title": "Analyst",
                "organization": "Beta Inc",
                "start_date": "InvalidDate",
                "end_date": "Present",
            },
        ],
        "internships": [],
        "projects": {"entries": [{"title": "Tracker", "description": "Built tracker."}]},
        "certifications": {"entries": []},
        "achievements": {},
        "sections": [],
    }

    report = validate_extraction(synthetic)
    date_issues = [i for i in report["issues"] if i["issue_type"] == "invalid_date"]

    assert len(date_issues) == 3
    assert report["validation_status"] == "warnings"
    print("Invalid and reversed dates: PASSED")


def test_suspicious_results_and_missing_fields():
    synthetic = {
        "personal_information": {
            "name": "User123@mail.com",
            "email": None,
            "phone": None,
            "location": "Cybersecurity",
        },
        "technical_skills": {"Programming Languages": ["Python"]},
        "education": {"entries": [{"degree": None, "institution": "ABC College"}], "degrees": []},
        "experience": [
            {"job_title": "Developer", "organization": None, "start_date": "2023", "end_date": "2024"},
            {"job_title": "Developer", "organization": "Acme", "start_date": "2022", "end_date": "2023"},
            {"job_title": "Developer", "organization": "Acme", "start_date": "2022", "end_date": "2023"},
        ],
        "internships": [],
        "projects": {
            "entries": [
                {"title": "to classify network traffic.", "description": ""},
                {"title": "Portfolio Site", "description": "Built site."},
                {"title": "Portfolio Site", "description": "Duplicate."},
            ],
        },
        "certifications": {"entries": [{"name": None, "issuer": None}]},
        "achievements": {},
        "sections": [],
    }

    report = validate_extraction(synthetic)
    suspicious = [i for i in report["issues"] if i["issue_type"] == "suspicious_result"]
    missing = [i for i in report["issues"] if i["issue_type"] == "missing_field"]

    assert len(suspicious) >= 5  # name, location, lowercase project, dup project, dup exp
    assert len(missing) >= 4
    print("Suspicious results and missing fields: PASSED")


def test_malformed_and_empty_inputs():
    malformed_nested = {
        "personal_information": "broken",
        "technical_skills": ["not", "a", "dict"],
        "education": "broken",
        "experience": "broken",
        "internships": 123,
        "projects": None,
        "certifications": "broken",
        "achievements": [],
        "sections": "broken",
    }
    report = validate_extraction(malformed_nested)
    assert report["validation_status"] == "incomplete"
    assert any(i["issue_type"] == "malformed_data" for i in report["issues"])

    for bad in ({}, None, "invalid", [], 42):
        try:
            validate_extraction(bad)
            raise AssertionError(f"Expected ExtractionValidationError for {bad!r}")
        except ExtractionValidationError:
            pass

    print("Malformed and empty input handling: PASSED")


if __name__ == "__main__":
    print("\n========== EXTRACTION VALIDATOR TESTS ==========\n")
    test_complete_valid_resume()
    test_raw_section_text_without_entries()
    test_genuinely_missing_vs_extraction_failure()
    test_invalid_and_reversed_dates()
    test_suspicious_results_and_missing_fields()
    test_malformed_and_empty_inputs()
    print("\n========== ALL VALIDATOR TESTS PASSED ==========")
