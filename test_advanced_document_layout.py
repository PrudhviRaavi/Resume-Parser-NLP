"""
Tests for Phase 10.1 Advanced Document Layout Understanding.
"""

from io import BytesIO

import pymupdf
from docx import Document
from docx.oxml import parse_xml

from modules.document_reader import extract_docx_text, extract_pdf_text


def test_two_column_pdf_reading_order():
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)

    # Full-width top banner
    page.insert_text((50, 50), "ELENA ROSTOVA - SENIOR BACKEND ENGINEER", fontsize=14)

    # Left column blocks
    page.insert_text((50, 120), "SKILLS", fontsize=12)
    page.insert_text((50, 140), "Python, FastAPI, Docker", fontsize=10)
    page.insert_text((50, 200), "EDUCATION", fontsize=12)
    page.insert_text((50, 220), "M.Sc. Computer Science, ETH Zürich", fontsize=10)

    # Right column blocks
    page.insert_text((340, 120), "EXPERIENCE", fontsize=12)
    page.insert_text((340, 140), "Backend Lead at CloudScale", fontsize=10)
    page.insert_text((340, 160), "• Built distributed APIs.", fontsize=10)

    pdf_bytes = doc.tobytes()
    doc.close()

    text = extract_pdf_text(pdf_bytes)
    assert "ELENA ROSTOVA" in text
    assert "ETH Zürich" in text
    # Left column must appear before right column (no horizontal interleaving)
    idx_skills = text.index("SKILLS")
    idx_edu = text.index("M.Sc. Computer Science")
    idx_exp = text.index("EXPERIENCE")
    assert idx_skills < idx_edu < idx_exp
    print("Two-column PDF reading order & Unicode: PASSED")


def test_docx_mixed_layout_nested_table_header_and_textbox():
    doc = Document()
    doc.sections[0].header.paragraphs[0].text = "Élodie Laurent | elodie@example.com"
    doc.sections[0].footer.paragraphs[0].text = "Portfolio: github.com/elodie"

    doc.add_paragraph("SUMMARY")
    doc.add_paragraph("Backend Engineer specializing in Python.")

    # Two-column layout table with nested table in right column
    table = doc.add_table(rows=1, cols=2)
    left_cell = table.cell(0, 0)
    left_cell.text = "SKILLS\nPython\nPostgreSQL"

    right_cell = table.cell(0, 1)
    right_cell.text = "EXPERIENCE"
    nested = right_cell.add_table(rows=1, cols=2)
    nested.cell(0, 0).text = "2022 - 2024"
    nested.cell(0, 1).text = "Cloud Engineer"

    # Inject a floating w:txbxContent text box inside a paragraph
    p_with_box = doc.add_paragraph()
    txbx_xml = (
        '<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:pict><v:shape xmlns:v="urn:schemas-microsoft-com:vml">'
        '<v:textbox><w:txbxContent>'
        '<w:p><w:r><w:t>CERTIFICATION: AWS Solutions Architect</w:t></w:r></w:p>'
        '</w:txbxContent></v:textbox></v:shape></w:pict></w:r>'
    )
    p_with_box._p.append(parse_xml(txbx_xml))

    buf = BytesIO()
    doc.save(buf)

    text = extract_docx_text(buf.getvalue())
    assert "Élodie Laurent | elodie@example.com" in text
    assert "Portfolio: github.com/elodie" in text
    assert "PostgreSQL" in text
    assert "2022 - 2024" in text
    assert "Cloud Engineer" in text
    assert text.index("2022 - 2024") < text.index("Cloud Engineer")
    assert "CERTIFICATION: AWS Solutions Architect" in text
    print("DOCX mixed layout, nested table, header/footer & textbox: PASSED")


if __name__ == "__main__":
    print("\n========== ADVANCED DOCUMENT LAYOUT TESTS ==========\n")
    test_two_column_pdf_reading_order()
    test_docx_mixed_layout_nested_table_header_and_textbox()
    print("\n========== ALL ADVANCED DOCUMENT LAYOUT TESTS PASSED ==========\n")
