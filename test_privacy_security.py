"""
Tests for Phase 10.7 Privacy, Security & Local Data Management.
"""

from io import BytesIO

import pymupdf
from docx import Document

from modules.privacy_security import (
    DATA_RETENTION_POLICY,
    PrivacySecurityError,
    compute_content_digest,
    redact_sensitive_text,
    sanitize_filename,
    validate_upload_security,
)


def test_filename_sanitization_and_traversal_blocking():
    assert sanitize_filename("../../etc/passwd.pdf") == "passwd.pdf"
    assert sanitize_filename("C:\\Users\\test\\my resume (1).docx") == "my_resume_1_.docx"
    try:
        sanitize_filename("bad\x00name.pdf")
        raise AssertionError("Expected PrivacySecurityError for null byte")
    except PrivacySecurityError:
        pass
    print("Filename sanitization & path traversal protection: PASSED")


def test_magic_bytes_size_and_extension_validation():
    pdf = pymupdf.open()
    pdf.new_page().insert_text((50, 50), "Test")
    pdf_bytes = pdf.tobytes()
    pdf.close()

    meta_pdf = validate_upload_security("resume.pdf", pdf_bytes)
    assert meta_pdf["extension"] == ".pdf"
    assert len(meta_pdf["sha256_prefix"]) == 12

    doc = Document()
    doc.add_paragraph("Test")
    buf = BytesIO()
    doc.save(buf)
    docx_bytes = buf.getvalue()
    meta_docx = validate_upload_security("resume.docx", docx_bytes)
    assert meta_docx["extension"] == ".docx"

    # Spoofed PDF header
    try:
        validate_upload_security("fake.pdf", b"not really a pdf")
        raise AssertionError("Expected PrivacySecurityError for spoofed PDF")
    except PrivacySecurityError:
        pass

    # Unsupported extension
    try:
        validate_upload_security("script.exe", b"MZ...")
        raise AssertionError("Expected PrivacySecurityError for .exe")
    except PrivacySecurityError:
        pass

    # Oversized upload
    try:
        validate_upload_security("big.pdf", b"%PDF-" + b"0" * 100, max_size_bytes=50)
        raise AssertionError("Expected PrivacySecurityError for oversized file")
    except PrivacySecurityError:
        pass

    print("Magic bytes, extension & size validation: PASSED")


def test_cache_isolation_and_redaction():
    d1 = compute_content_digest(b"Resume A content")
    d2 = compute_content_digest(b"Resume B content")
    assert d1 != d2

    redacted = redact_sensitive_text("Contact john.doe@example.com or +1 555 123 4567")
    assert "john.doe@example.com" not in redacted
    assert "555 123 4567" not in redacted
    assert "[REDACTED_EMAIL]" in redacted
    assert "[REDACTED_PHONE]" in redacted
    assert DATA_RETENTION_POLICY["external_network_calls"] is False
    print("Cache isolation & sensitive text redaction: PASSED")


if __name__ == "__main__":
    print("\n========== PRIVACY & SECURITY TESTS ==========\n")
    test_filename_sanitization_and_traversal_blocking()
    test_magic_bytes_size_and_extension_validation()
    test_cache_isolation_and_redaction()
    print("\n========== ALL PRIVACY & SECURITY TESTS PASSED ==========\n")
