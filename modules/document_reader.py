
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
from docx.table import Table
from docx.text.paragraph import Paragraph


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


def _extract_cell_lines(cell, seen_tcs: set) -> list[str]:
    """Extract paragraphs and nested tables from a DOCX table cell in order."""
    tc = cell._tc
    if tc in seen_tcs:
        return []
    seen_tcs.add(tc)

    lines: list[str] = []
    for child in cell._tc:
        tag = child.tag
        if tag.endswith("}p"):
            text = Paragraph(child, cell).text.strip()
            if text:
                lines.append(text)
        elif tag.endswith("}tbl"):
            lines.extend(_extract_table_lines(Table(child, cell)))
    return lines


def _extract_table_lines(table: Table) -> list[str]:
    """
    Extract text from a DOCX table while preserving column reading order
    for multi-line / layout tables and row joining for compact data tables.
    """
    rows = table.rows
    if not rows:
        return []

    max_cols = max((len(row.cells) for row in rows), default=0)
    if max_cols == 0:
        return []

    # Inspect cells to determine if this is a multi-line layout table.
    is_layout_table = len(rows) == 1 and max_cols >= 2
    if not is_layout_table:
        for row in rows:
            for cell in row.cells:
                non_empty_paras = [p.text.strip() for p in cell.paragraphs if p.text.strip()]
                if len(non_empty_paras) > 1 or cell.tables or any("\n" in p for p in non_empty_paras):
                    is_layout_table = True
                    break
            if is_layout_table:
                break

    seen_tcs: set = set()
    extracted: list[str] = []

    if is_layout_table:
        # Read column-by-column so multi-column resume layouts keep sections intact.
        for col_idx in range(max_cols):
            col_lines: list[str] = []
            for row in rows:
                if col_idx < len(row.cells):
                    col_lines.extend(_extract_cell_lines(row.cells[col_idx], seen_tcs))
            if col_lines:
                extracted.extend(col_lines)
                extracted.append("")
        while extracted and extracted[-1] == "":
            extracted.pop()
        return extracted

    # Compact single-line data table: preserve row-wise " | " formatting.
    for row in rows:
        row_parts: list[str] = []
        for cell in row.cells:
            cell_lines = _extract_cell_lines(cell, seen_tcs)
            if cell_lines:
                row_parts.append(" ".join(cell_lines))
        if row_parts:
            extracted.append(" | ".join(row_parts))

    return extracted


def extract_docx_text(file_bytes: bytes) -> str:
    """
    Extract paragraphs and table content from a DOCX document
    in body order, handling multi-column layout tables and nested tables.
    """

    try:
        document = Document(BytesIO(file_bytes))

        extracted_content: list[str] = []

        for child in document.element.body:
            tag = child.tag
            if tag.endswith("}p"):
                text = Paragraph(child, document).text.strip()
                if text:
                    extracted_content.append(text)
            elif tag.endswith("}tbl"):
                table_lines = _extract_table_lines(Table(child, document))
                if table_lines:
                    extracted_content.extend(table_lines)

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
