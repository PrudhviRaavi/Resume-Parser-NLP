
from io import BytesIO

import pymupdf
from docx import Document

from modules.document_reader import (
    extract_text,
    DocumentReadError
)


def create_test_pdf():
    """Generate a sample PDF in memory."""

    pdf = pymupdf.open()

    page = pdf.new_page()

    page.insert_text(
        (72, 72),
        "John Smith\n"
        "Python Developer\n"
        "Email: john@example.com\n"
        "Skills: Python, SQL, Machine Learning\n"
        "Education: B.Tech Computer Science"
    )

    pdf_bytes = pdf.tobytes()
    pdf.close()

    return pdf_bytes


def create_test_docx():
    """Generate a sample DOCX in memory."""

    document = Document()

    document.add_heading("John Smith", level=1)

    document.add_paragraph("Python Developer")
    document.add_paragraph("Email: john@example.com")
    document.add_paragraph(
        "Skills: Python, SQL, Machine Learning"
    )
    document.add_paragraph(
        "Education: B.Tech Computer Science"
    )

    buffer = BytesIO()
    document.save(buffer)

    return buffer.getvalue()


def run_tests():

    print("\n========== PDF TEST ==========")

    pdf_bytes = create_test_pdf()

    pdf_text = extract_text(
        "sample_resume.pdf",
        pdf_bytes
    )

    print(pdf_text)

    assert "John Smith" in pdf_text
    assert "Python" in pdf_text

    print("\nPDF extraction: PASSED")

    print("\n========== DOCX TEST ==========")

    docx_bytes = create_test_docx()

    docx_text = extract_text(
        "sample_resume.docx",
        docx_bytes
    )

    print(docx_text)

    assert "John Smith" in docx_text
    assert "Machine Learning" in docx_text

    print("\nDOCX extraction: PASSED")

    print("\n========== VALIDATION TEST ==========")

    try:
        extract_text("resume.txt", b"Test content")
    except DocumentReadError:
        print("Unsupported file validation: PASSED")

    try:
        extract_text("empty.pdf", b"")
    except DocumentReadError:
        print("Empty file validation: PASSED")

    print("\n========== DOCX LAYOUT REGRESSION TESTS ==========")

    # 1. Two-column layout table with paragraphs before/after, empty cells, and headings
    doc_layout = Document()
    doc_layout.add_paragraph("JANE DOE")
    doc_layout.add_paragraph("jane@example.com")
    tbl = doc_layout.add_table(rows=2, cols=2)
    tbl.rows[0].cells[0].text = "TECHNICAL SKILLS\nPython\nFastAPI"
    tbl.rows[0].cells[1].text = "WORK EXPERIENCE\nBackend Engineer | Acme\n- Built APIs."
    tbl.rows[1].cells[0].text = ""  # Empty cell
    tbl.rows[1].cells[1].text = "PROJECTS\nAPI Gateway"
    doc_layout.add_paragraph("INTERESTS\nOpen Source")

    buf = BytesIO()
    doc_layout.save(buf)
    layout_text = extract_text("two_col.docx", buf.getvalue())

    assert "JANE DOE" in layout_text
    # Left column content should appear before right column content, without " | " interleaving.
    assert "TECHNICAL SKILLS\nPython\nFastAPI" in layout_text
    assert "WORK EXPERIENCE\nBackend Engineer | Acme" in layout_text
    assert layout_text.index("JANE DOE") < layout_text.index("TECHNICAL SKILLS")
    assert layout_text.index("FastAPI") < layout_text.index("WORK EXPERIENCE")
    assert layout_text.index("API Gateway") < layout_text.index("INTERESTS")
    assert "FastAPI | WORK EXPERIENCE" not in layout_text
    print("Two-column DOCX table & paragraph ordering: PASSED")

    # 2. Multiple tables + nested table + merged cell deduplication
    doc_multi = Document()
    doc_multi.add_paragraph("HEADER")
    t1 = doc_multi.add_table(rows=1, cols=2)
    t1.rows[0].cells[0].merge(t1.rows[0].cells[1])
    t1.rows[0].cells[0].text = "Merged Banner"
    t2 = doc_multi.add_table(rows=1, cols=2)
    t2.rows[0].cells[0].text = "Left Block"
    nested = t2.rows[0].cells[1].add_table(rows=2, cols=2)
    nested.rows[0].cells[0].text = "Skill"
    nested.rows[0].cells[1].text = "Level"
    nested.rows[1].cells[0].text = "Python"
    nested.rows[1].cells[1].text = "Daily"

    buf2 = BytesIO()
    doc_multi.save(buf2)
    multi_text = extract_text("multi_nested.docx", buf2.getvalue())

    assert multi_text.count("Merged Banner") == 1
    assert "Left Block" in multi_text
    assert "Python | Daily" in multi_text
    print("Multiple tables, merged cells & nested tables: PASSED")

    print("\nAll document reader tests completed!")


if __name__ == "__main__":
    run_tests()
