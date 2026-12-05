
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


def _extract_pdf_page_layout_text(page) -> str:
    """
    Extract text from a PDF page using block coordinates to detect
    two-column / multi-column layouts while preserving single-column output.
    """
    blocks = page.get_text("blocks")
    text_blocks = [
        b for b in blocks
        if len(b) >= 7 and b[6] == 0 and str(b[4]).strip()
    ]
    if len(text_blocks) < 4:
        return page.get_text("text")

    page_w = float(page.rect.width or 612.0)
    mid_x = page_w * 0.5

    # Identify full-width banners (e.g., top name/header spanning across columns)
    banners = []
    left_col = []
    right_col = []
    ambiguous = []

    for b in text_blocks:
        x0, y0, x1, y1, txt = float(b[0]), float(b[1]), float(b[2]), float(b[3]), str(b[4]).strip()
        width_ratio = (x1 - x0) / page_w if page_w > 0 else 1.0
        if width_ratio >= 0.58 and x0 < mid_x and x1 > mid_x:
            banners.append((y0, x0, txt))
        elif x1 <= mid_x + page_w * 0.04:
            left_col.append((y0, x0, txt))
        elif x0 >= mid_x - page_w * 0.04:
            right_col.append((y0, x0, txt))
        else:
            ambiguous.append((y0, x0, txt))

    # Only switch to column-ordered extraction when there is clear two-column separation
    if len(left_col) >= 2 and len(right_col) >= 2 and len(ambiguous) <= 1:
        banners.sort(key=lambda t: (t[0], t[1]))
        left_col.sort(key=lambda t: (t[0], t[1]))
        right_col.sort(key=lambda t: (t[0], t[1]))
        top_y = min(b[0] for b in left_col + right_col)
        top_banners = [t[2] for t in banners if t[0] <= top_y]
        bottom_banners = [t[2] for t in banners if t[0] > top_y]
        ordered_parts = (
            top_banners
            + [t[2] for t in left_col]
            + [t[2] for t in right_col]
            + [t[2] for t in sorted(ambiguous, key=lambda t: (t[0], t[1]))]
            + bottom_banners
        )
        return "\n".join(ordered_parts)

    return page.get_text("text")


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
                page_text = _extract_pdf_page_layout_text(page)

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


def _extract_textbox_lines(element, parent) -> list[str]:
    """Extract text from any DOCX floating text boxes (w:txbxContent) inside an XML element."""
    txbx_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}txbxContent"
    p_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"
    lines: list[str] = []
    for txbx in element.iter(txbx_ns):
        for p_el in txbx.findall(p_ns):
            txt = Paragraph(p_el, parent).text.strip()
            if txt:
                lines.append(txt)
    return lines


def extract_docx_text(file_bytes: bytes) -> str:
    """
    Extract headers, paragraphs, text boxes, table content, and footers from a
    DOCX document in reading order, handling multi-column layout tables and
    nested tables.
    """

    try:
        document = Document(BytesIO(file_bytes))

        header_lines: list[str] = []
        footer_lines: list[str] = []
        seen_hf: set[str] = set()
        for sec in document.sections:
            for p in sec.header.paragraphs:
                txt = p.text.strip()
                if txt and txt not in seen_hf:
                    seen_hf.add(txt)
                    header_lines.append(txt)
            for p in sec.footer.paragraphs:
                txt = p.text.strip()
                if txt and txt not in seen_hf:
                    seen_hf.add(txt)
                    footer_lines.append(txt)

        extracted_content: list[str] = list(header_lines)

        for child in document.element.body:
            tag = child.tag
            if tag.endswith("}p"):
                text = Paragraph(child, document).text.strip()
                if text:
                    extracted_content.append(text)
                for tb_line in _extract_textbox_lines(child, document):
                    if tb_line and tb_line != text:
                        extracted_content.append(tb_line)
            elif tag.endswith("}tbl"):
                table_lines = _extract_table_lines(Table(child, document))
                if table_lines:
                    extracted_content.extend(table_lines)

        for fl in footer_lines:
            if fl not in extracted_content:
                extracted_content.append(fl)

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
