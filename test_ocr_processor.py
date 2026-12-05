"""
Tests for Phase 10.2 Scanned Document and Optional Local OCR Support.
"""

from io import BytesIO

import pymupdf
from PIL import Image, ImageDraw

from modules.ocr_processor import (
    OCRProcessingError,
    detect_scanned_pdf,
    extract_text_with_ocr,
    get_ocr_status,
)


def _build_scanned_pdf_bytes(num_pages: int = 2) -> bytes:
    """Create a synthetic image-only PDF (no extractable text layer)."""
    pdf = pymupdf.open()
    for i in range(1, num_pages + 1):
        img = Image.new("RGB", (600, 200), color="white")
        draw = ImageDraw.Draw(img)
        draw.text((20, 40), f"Synthetic Scanned Page {i}", fill="black")
        buf = BytesIO()
        img.save(buf, format="PNG")

        page = pdf.new_page(width=600, height=200)
        page.insert_image(page.rect, stream=buf.getvalue())

    out = pdf.tobytes()
    pdf.close()
    return out


def test_detect_scanned_vs_text_pdf():
    scanned_bytes = _build_scanned_pdf_bytes(num_pages=2)
    scan_info = detect_scanned_pdf(scanned_bytes)
    assert scan_info["is_scanned"] is True
    assert scan_info["needs_ocr"] is True
    assert scan_info["total_pages"] == 2
    assert scan_info["extracted_chars"] == 0

    text_pdf = pymupdf.open()
    p = text_pdf.new_page()
    p.insert_text((50, 50), "John Doe - Software Engineer with Python and SQL experience.")
    text_bytes = text_pdf.tobytes()
    text_pdf.close()

    text_info = detect_scanned_pdf(text_bytes)
    assert text_info["is_scanned"] is False
    assert text_info["needs_ocr"] is False
    print("Scanned vs text PDF detection: PASSED")


def test_ocr_status_and_graceful_missing_tesseract():
    status = get_ocr_status(tesseract_cmd="C:/nonexistent/tesseract.exe")
    assert "available" in status
    assert "setup_instructions" in status

    if not status["available"]:
        scanned_bytes = _build_scanned_pdf_bytes(num_pages=1)
        try:
            extract_text_with_ocr(scanned_bytes)
            raise AssertionError("Expected OCRProcessingError when Tesseract is unavailable")
        except OCRProcessingError as err:
            assert "Tesseract" in str(err)
    print("OCR status & graceful missing executable handling: PASSED")


def test_ocr_page_boundaries_unicode_and_error_recovery():
    scanned_bytes = _build_scanned_pdf_bytes(num_pages=2)
    calls = {"n": 0}

    def fake_ocr_runner(image: Image.Image, language: str) -> str:
        calls["n"] += 1
        assert image.width > 0 and image.height > 0
        assert language == "eng"
        if calls["n"] == 1:
            return "Élodie Laurent\nPython Developer"
        raise RuntimeError("Simulated unreadable scan page")

    res = extract_text_with_ocr(scanned_bytes, language="eng", ocr_runner=fake_ocr_runner)
    assert res["pages_processed"] == 1
    assert "--- Page 1 ---" in res["text"]
    assert "Élodie Laurent" in res["text"]
    assert len(res["warnings"]) == 1
    assert "Page 2" in res["warnings"][0]
    assert len(res["limitations"]) >= 1
    print("OCR page boundaries, Unicode & unreadable page recovery: PASSED")


if __name__ == "__main__":
    print("\n========== OCR PROCESSOR TESTS ==========\n")
    test_detect_scanned_vs_text_pdf()
    test_ocr_status_and_graceful_missing_tesseract()
    test_ocr_page_boundaries_unicode_and_error_recovery()
    print("\n========== ALL OCR PROCESSOR TESTS PASSED ==========\n")
