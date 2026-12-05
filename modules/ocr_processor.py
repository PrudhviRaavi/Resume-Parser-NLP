"""
Optional Local OCR Processor (Phase 10.2).

Detects scanned/image-only PDFs and provides optional local OCR extraction
using PyMuPDF page rendering + local Tesseract OCR (never cloud APIs).
OCR is strictly optional; normal text-based PDF parsing never depends on it.
"""

import importlib.util
import shutil
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import pymupdf
from PIL import Image


class OCRProcessingError(Exception):
    """Raised when OCR cannot be initialized or executed."""


def get_ocr_status(tesseract_cmd: Optional[str] = None) -> Dict[str, Any]:
    """
    Inspect local OCR availability without making network calls.
    """
    resolved_cmd = tesseract_cmd if (tesseract_cmd and Path(tesseract_cmd).exists()) else shutil.which("tesseract")
    pytesseract_installed = importlib.util.find_spec("pytesseract") is not None
    available = bool(resolved_cmd)
    setup_instructions = (
        "Optional local OCR requires Tesseract OCR installed locally "
        "(e.g., Windows: 'winget install UB-Mannheim.TesseractOCR', "
        "macOS: 'brew install tesseract', Ubuntu/Debian: 'sudo apt install tesseract-ocr'). "
        "Standard text-based PDF and DOCX resumes work without OCR."
    )
    return {
        "available": available,
        "tesseract_cmd": resolved_cmd,
        "pytesseract_installed": pytesseract_installed,
        "setup_instructions": setup_instructions,
    }


def detect_scanned_pdf(file_bytes: bytes, min_chars_per_page: int = 30) -> Dict[str, Any]:
    """
    Inspect a PDF to determine whether it has little or no extractable text
    and likely requires OCR.
    """
    if not file_bytes:
        raise OCRProcessingError("PDF bytes cannot be empty.")

    try:
        with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
            if pdf.is_encrypted:
                raise OCRProcessingError("Password-protected PDFs cannot be inspected for OCR.")
            total_pages = len(pdf)
            if total_pages == 0:
                raise OCRProcessingError("PDF contains no pages.")

            low_text_pages: List[int] = []
            extracted_chars = 0
            for idx, page in enumerate(pdf, start=1):
                txt = (page.get_text("text") or "").strip()
                extracted_chars += len(txt)
                if len(txt) < min_chars_per_page:
                    low_text_pages.append(idx)

            needs_ocr = extracted_chars == 0 or len(low_text_pages) == total_pages
            reason = (
                "No extractable text found; PDF appears to be scanned/image-based."
                if extracted_chars == 0
                else (
                    f"All {total_pages} page(s) have minimal extractable text (< {min_chars_per_page} chars/page)."
                    if needs_ocr
                    else "PDF contains extractable text; OCR is not required."
                )
            )
            return {
                "is_scanned": needs_ocr,
                "needs_ocr": needs_ocr,
                "total_pages": total_pages,
                "low_text_pages": low_text_pages,
                "extracted_chars": extracted_chars,
                "reason": reason,
            }
    except OCRProcessingError:
        raise
    except Exception as exc:
        raise OCRProcessingError(f"Unable to inspect PDF for OCR: {exc}") from exc


def _run_tesseract_on_image(
    image: Image.Image,
    language: str,
    tesseract_cmd: str,
) -> str:
    """Run local Tesseract binary on a PIL image via temporary PNG file."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        img_path = Path(tmp_dir) / "page.png"
        image.save(img_path, format="PNG")
        proc = subprocess.run(
            [tesseract_cmd, str(img_path), "stdout", "-l", language],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or f"Tesseract exited with code {proc.returncode}")
        return proc.stdout


def extract_text_with_ocr(
    file_bytes: bytes,
    language: str = "eng",
    dpi: int = 200,
    tesseract_cmd: Optional[str] = None,
    ocr_runner: Optional[Callable[[Image.Image, str], str]] = None,
) -> Dict[str, Any]:
    """
    Extract text from PDF pages using local OCR, preserving page boundaries
    and safely handling unreadable pages.
    """
    if not file_bytes:
        raise OCRProcessingError("PDF bytes cannot be empty.")

    status = get_ocr_status(tesseract_cmd=tesseract_cmd)
    if ocr_runner is None and not status["available"]:
        raise OCRProcessingError(
            "Local Tesseract OCR is not installed or not on PATH. "
            + status["setup_instructions"]
        )

    runner = ocr_runner or (
        lambda img, lang: _run_tesseract_on_image(img, lang, str(status["tesseract_cmd"]))
    )

    page_outputs: List[str] = []
    warnings: List[str] = []
    pages_processed = 0

    try:
        with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
            if pdf.is_encrypted:
                raise OCRProcessingError("Password-protected PDFs are not supported for OCR.")
            if len(pdf) == 0:
                raise OCRProcessingError("The PDF document contains no pages.")

            zoom = max(72, dpi) / 72.0
            matrix = pymupdf.Matrix(zoom, zoom)

            for page_num, page in enumerate(pdf, start=1):
                try:
                    pix = page.get_pixmap(matrix=matrix, alpha=False)
                    img = Image.open(BytesIO(pix.tobytes("png")))
                    text = str(runner(img, language) or "").strip()
                    pages_processed += 1
                    if text:
                        page_outputs.append(f"--- Page {page_num} ---\n{text}")
                    else:
                        warnings.append(f"Page {page_num} produced no OCR text.")
                except Exception as page_err:
                    warnings.append(f"Page {page_num} could not be OCR-processed: {page_err}")
    except OCRProcessingError:
        raise
    except Exception as exc:
        raise OCRProcessingError(f"OCR processing failed: {exc}") from exc

    combined_text = "\n\n".join(page_outputs).strip()
    return {
        "text": combined_text,
        "pages_processed": pages_processed,
        "warnings": warnings,
        "ocr_engine": "custom_runner" if ocr_runner is not None else "tesseract_local",
        "limitations": [
            "OCR accuracy depends on scan resolution, skew, and font clarity.",
            "Complex multi-column or handwritten scans may contain character recognition errors.",
        ],
    }
