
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

    print("\nAll document reader tests completed!")


if __name__ == "__main__":
    run_tests()
