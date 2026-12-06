"""
Dataset validation tests for Phase 8.2 Synthetic Resume Benchmark Dataset.

Verifies:
- Every TXT resume has a matching ground-truth JSON file.
- Every ground-truth JSON follows the required schema with no missing keys.
- Benchmark IDs are unique.
- All PDF and DOCX variants are readable via document_reader.extract_text()
  and preserve the expected source content.
"""

import json
from pathlib import Path

from modules.document_reader import extract_text


REQUIRED_GT_KEYS = {
    "benchmark_id",
    "source_file",
    "profile_type",
    "personal_information",
    "education",
    "experience",
    "internships",
    "projects",
    "technical_skills",
    "false_positive_skills_to_avoid",
    "certifications",
    "achievements",
    "expected_sections",
    "absent_sections",
}

REQUIRED_PI_KEYS = {
    "name",
    "email",
    "phone",
    "linkedin",
    "github",
    "portfolio",
    "location",
}


def test_matching_resumes_and_ground_truth():
    resumes_dir = Path("benchmarks/resumes")
    gt_dir = Path("benchmarks/ground_truth")

    txt_files = sorted(resumes_dir.glob("*.txt"))
    gt_files = sorted(gt_dir.glob("*.json"))

    assert len(txt_files) >= 10, f"Expected >= 10 resumes, found {len(txt_files)}"
    assert [p.stem for p in txt_files] == [p.stem for p in gt_files], (
        "Mismatch between resume stems and ground-truth JSON stems"
    )
    print(f"Matching resumes & ground-truth files ({len(txt_files)}): PASSED")


def test_ground_truth_schema_and_unique_ids():
    gt_dir = Path("benchmarks/ground_truth")
    seen_ids = set()

    for gt_path in sorted(gt_dir.glob("*.json")):
        data = json.loads(gt_path.read_text(encoding="utf-8"))
        missing_keys = REQUIRED_GT_KEYS - set(data.keys())
        assert not missing_keys, f"{gt_path.name} missing keys: {missing_keys}"

        bm_id = data["benchmark_id"]
        assert bm_id not in seen_ids, f"Duplicate benchmark_id: {bm_id}"
        seen_ids.add(bm_id)

        source_path = Path(data["source_file"])
        assert source_path.exists(), f"Missing source_file: {source_path}"

        pi = data["personal_information"]
        assert isinstance(pi, dict)
        assert REQUIRED_PI_KEYS.issubset(pi.keys()), f"{gt_path.name} missing PI keys"

        for list_key in (
            "education",
            "experience",
            "internships",
            "projects",
            "technical_skills",
            "false_positive_skills_to_avoid",
            "certifications",
            "achievements",
            "expected_sections",
            "absent_sections",
        ):
            assert isinstance(data[list_key], list), f"{gt_path.name} {list_key} must be a list"

    print(f"Ground-truth schema & unique IDs ({len(seen_ids)}): PASSED")


def test_pdf_and_docx_variants_preserve_content():
    gt_dir = Path("benchmarks/ground_truth")
    pdf_files = sorted(Path("benchmarks/documents/pdf").glob("*.pdf"))
    docx_files = sorted(Path("benchmarks/documents/docx").glob("*.docx"))

    assert len(pdf_files) >= 5, f"Expected >= 5 PDF variants, found {len(pdf_files)}"
    assert len(docx_files) >= 5, f"Expected >= 5 DOCX variants, found {len(docx_files)}"

    for doc_path in pdf_files + docx_files:
        stem = doc_path.stem
        gt_path = gt_dir / f"{stem}.json"
        assert gt_path.exists(), f"No ground truth for document {doc_path}"
        gt = json.loads(gt_path.read_text(encoding="utf-8"))

        extracted = extract_text(doc_path.name, doc_path.read_bytes())
        assert extracted.strip(), f"Empty extracted text from {doc_path}"

        # Verify key source identifiers (email and first name token) survived conversion.
        email = gt["personal_information"]["email"]
        assert email in extracted, f"Email {email} missing in {doc_path.name}"
        name_token = gt["personal_information"]["name"].split()[0]
        assert name_token in extracted, f"Name token {name_token} missing in {doc_path.name}"

    print(f"PDF ({len(pdf_files)}) & DOCX ({len(docx_files)}) content preservation: PASSED")


if __name__ == "__main__":
    print("\n========== BENCHMARK DATASET VALIDATION ==========\n")
    test_matching_resumes_and_ground_truth()
    test_ground_truth_schema_and_unique_ids()
    test_pdf_and_docx_variants_preserve_content()
    print("\n========== DATASET VALIDATION PASSED ==========")
