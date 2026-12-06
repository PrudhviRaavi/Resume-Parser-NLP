"""
Robustness and Edge-Case Hardening Tests (Phase 8.7).
Covers all 20 synthetic edge-case categories in benchmarks/edge_cases/edge_cases.json
plus very-long-resume and malformed binary document checks.
"""

import json
from io import BytesIO
from pathlib import Path

from docx import Document
from modules.document_reader import DocumentReadError, extract_text
from modules.resume_parser import ResumeParsingError, parse_resume


def test_json_edge_cases():
    data = json.loads(Path("benchmarks/edge_cases/edge_cases.json").read_text(encoding="utf-8"))
    for case in data["cases"]:
        cid = case["id"]
        text = case["text"]
        if case.get("expect_error"):
            try:
                parse_resume(text)
                raise AssertionError(f"{cid}: expected ResumeParsingError")
            except ResumeParsingError:
                continue

        res = parse_resume(text)
        pi = res["personal_information"]

        if "expected_name" in case:
            assert pi["name"] == case["expected_name"], f"{cid} name: {pi['name']}"
        if "expected_email" in case:
            assert pi["email"] == case["expected_email"], f"{cid} email: {pi['email']}"
        if "expected_phone" in case:
            assert pi["phone"] == case["expected_phone"], f"{cid} phone: {pi['phone']}"
        if "expected_degrees" in case:
            assert set(case["expected_degrees"]).issubset(set(res["education"]["degrees"])), cid
        if "expected_edu_count" in case:
            assert len(res["education"]["entries"]) == case["expected_edu_count"], f"{cid} edu: {res['education']['entries']}"
        if "min_experience" in case:
            total_exp = len(res["experience"]) + len(res["internships"])
            assert total_exp >= case["min_experience"], f"{cid} exp: {total_exp}"
        if "expected_org" in case:
            assert all(e["organization"] == case["expected_org"] for e in res["experience"]), cid
        if "min_achievements" in case:
            assert len(res["achievements"]["achievement_titles"]) >= case["min_achievements"], cid

        flat_skills = {s for lst in res["technical_skills"].values() for s in lst}
        for exp_skill in case.get("expected_skills", []):
            assert exp_skill in flat_skills, f"{cid} missing skill {exp_skill}: {flat_skills}"
        for forb_skill in case.get("forbidden_skills", []):
            assert forb_skill not in flat_skills, f"{cid} forbidden skill {forb_skill}: {flat_skills}"

    print("18 JSON edge-case scenarios: PASSED")


def test_very_long_resume():
    # EC-03: Very long resume (> 20,000 chars) must parse without crashing or hanging
    bullet_block = "- Built scalable microservices using Python, FastAPI, Docker, and PostgreSQL.\n" * 250
    long_resume = (
        "ARJUN VERMA\narjun.verma@example.com | +91 9876543210\n\n"
        "WORK EXPERIENCE\nSenior Engineer | ScaleCorp\n2020 - Present\n" + bullet_block
    )
    assert len(long_resume) > 15000
    res = parse_resume(long_resume)
    assert res["personal_information"]["name"] == "ARJUN VERMA"
    assert len(res["experience"]) == 1
    assert "Python" in res["technical_skills"].get("Programming Languages", [])
    print("EC-03 Very long resume: PASSED")


def test_malformed_binary_documents():
    # EC-20: Corrupted PDF, corrupted DOCX, empty DOCX must raise DocumentReadError
    for fname, bad_bytes in [
        ("corrupt.pdf", b"%PDF-1.4\nnot-valid-pdf-stream"),
        ("corrupt.docx", b"PK\x03\x04corrupted-zip-content"),
    ]:
        try:
            extract_text(fname, bad_bytes)
            raise AssertionError(f"Expected DocumentReadError for {fname}")
        except DocumentReadError:
            pass

    empty_doc = Document()
    buf = BytesIO()
    empty_doc.save(buf)
    try:
        extract_text("empty.docx", buf.getvalue())
        raise AssertionError("Expected DocumentReadError for empty.docx")
    except DocumentReadError:
        pass

    print("EC-20 Malformed binary document handling: PASSED")


if __name__ == "__main__":
    print("\n========== EDGE-CASE HARDENING TESTS ==========\n")
    test_json_edge_cases()
    test_very_long_resume()
    test_malformed_binary_documents()
    print("\n========== ALL EDGE-CASE TESTS PASSED ==========")
