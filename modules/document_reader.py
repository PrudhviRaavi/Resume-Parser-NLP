
"""
Document Reader
---------------
Extracts text from PDF and DOCX resume files.

Supported formats:
- PDF  (.pdf)
- DOCX (.docx)

Uses:
- PyMuPDF for PDF extraction
- python-docx for DOCX extraction
"""

from io import BytesIO
from pathlib import Path

import pymupdf
from docx import Document


class DocumentReadError(Exception):
    """Raised when a document cannot be read or processed."""


def validate_file(file_name: str, file_bytes: bytes) -> str:
    """
    Validate the uploaded document.

    Returns:
        File extension in lowercase.
    """

    if not file_name:
        raise DocumentReadError("File name is missing.")

    if not file_bytes:
        raise DocumentReadError("The uploaded file is empty.")

    extension = Path(file_name).suffix.lower()

    if extension not in {".pdf", ".docx"}:
        raise DocumentReadError(
            "Unsupported file format. Please upload a PDF or DOCX file."
        )

    # Limit document size to 10 MB.
    max_size = 10 * 1024 * 1024

    if len(file_bytes) > max_size:
        raise DocumentReadError(
            "File size exceeds the 10 MB limit."
        )

    return extension


def extract_pdf_text(file_bytes: bytes) -> str:
    """
    Extract text from all pages of a PDF document.
    """

    try:
        with pymupdf.open(
            stream=file_bytes,
            filetype="pdf"
        ) as pdf:

            if pdf.is_encrypted:
                raise DocumentReadError(
                    "Password-protected PDFs are not supported."
                )

            if len(pdf) == 0:
                raise DocumentReadError(
                    "The PDF document contains no pages."
                )

            extracted_pages = []

            for page_number, page in enumerate(pdf, start=1):
                page_text = page.get_text("text")

                if page_text.strip():
                    extracted_pages.append(
                        f"\n--- Page {page_number} ---\n"
                        f"{page_text}"
                    )

            extracted_text = "\n".join(extracted_pages).strip()

            if not extracted_text:
                raise DocumentReadError(
                    "No readable text found in the PDF. "
                    "It may be a scanned document requiring OCR."
                )

            return extracted_text

    except DocumentReadError:
        raise

    except Exception as error:
        raise DocumentReadError(
            f"Unable to read PDF document: {error}"
        ) from error


def extract_docx_text(file_bytes: bytes) -> str:
    """
    Extract paragraphs and table content from a DOCX document.
    """

    try:
        document = Document(BytesIO(file_bytes))

        extracted_content = []

        # Extract paragraphs.
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()

            if text:
                extracted_content.append(text)

        # Extract tables.
        for table in document.tables:
            for row in table.rows:
                row_content = [
                    cell.text.strip()
                    for cell in row.cells
                    if cell.text.strip()
                ]

                if row_content:
                    extracted_content.append(
                        " | ".join(row_content)
                    )

        extracted_text = "\n".join(extracted_content).strip()

        if not extracted_text:
            raise DocumentReadError(
                "No readable text found in the DOCX document."
            )

        return extracted_text

    except DocumentReadError:
        raise

    except Exception as error:
        raise DocumentReadError(
            f"Unable to read DOCX document: {error}"
        ) from error


def extract_text(file_name: str, file_bytes: bytes) -> str:
    """
    Main document extraction function.

    Automatically identifies the file format and
    calls the appropriate extraction function.
    """

    extension = validate_file(file_name, file_bytes)

    if extension == ".pdf":
        return extract_pdf_text(file_bytes)

    if extension == ".docx":
        return extract_docx_text(file_bytes)

    raise DocumentReadError("Unsupported document format.")
