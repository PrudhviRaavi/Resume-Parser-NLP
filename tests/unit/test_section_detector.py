
from modules.nlp.section_detector import (
    SectionDetectionError,
    normalize_heading,
    detect_heading,
    detect_sections,
    group_sections_by_category,
    extract_section_content,
)


def test_heading_normalization():
    assert normalize_heading("TECHNICAL SKILLS") == "technical skills"
    assert normalize_heading("2. Education:") == "education"
    assert normalize_heading("• Work Experience") == "work experience"
    print("Heading normalization: PASSED")


def test_heading_detection():
    result = detect_heading("Technical Skills")

    assert result is not None
    assert result["category"] == "skills"

    result = detect_heading("Professional Experience")

    assert result is not None
    assert result["category"] == "experience"

    print("Heading detection: PASSED")


def test_heading_variations():
    cases = {
        "Academic Background": "education",
        "Internship Experience": "internships",
        "Personal Projects": "projects",
        "Professional Certifications": "certifications",
        "Awards and Achievements": "achievements",
    }

    for heading, expected_category in cases.items():
        result = detect_heading(heading)

        assert result is not None, heading
        assert result["category"] == expected_category, heading

    print("Heading variations: PASSED")


def test_false_positive_rejection():
    cases = [
        "I developed a Python application.",
        "Worked with multiple technologies.",
        "Built and deployed a web application.",
        "Responsible for developing backend APIs.",
    ]

    for line in cases:
        assert detect_heading(line) is None

    print("False positive rejection: PASSED")


def test_section_extraction():
    text = (
        "John Doe\n"
        "Technical Skills\n"
        "Python, Java, React\n"
        "Education\n"
        "Bachelor of Technology\n"
        "Projects\n"
        "Resume Parser NLP\n"
    )

    sections = detect_sections(text)

    assert len(sections) == 3
    assert sections[0]["category"] == "skills"
    assert "Python, Java, React" in sections[0]["content"]
    assert sections[1]["category"] == "education"
    assert "Bachelor of Technology" in sections[1]["content"]
    assert sections[2]["category"] == "projects"

    print("Section extraction: PASSED")


def test_section_boundaries():
    text = (
        "Skills\n"
        "Python and Java\n"
        "Education\n"
        "Bachelor of Technology\n"
    )

    sections = detect_sections(text)

    assert "Education" not in sections[0]["content"]
    assert "Bachelor of Technology" in sections[1]["content"]

    print("Section boundaries: PASSED")


def test_character_positions():
    text = (
        "Technical Skills\n"
        "Python, Java\n"
        "Education\n"
        "B.Tech\n"
    )

    sections = detect_sections(text)

    for section in sections:
        assert (
            text[section["start_char"]:section["end_char"]]
            == section["heading"]
        )

        assert (
            text[
                section["content_start_char"]:
                section["content_end_char"]
            ].strip()
            == section["content"]
        )

    print("Character positions: PASSED")


def test_grouping_and_content():
    text = (
        "Skills\n"
        "Python\n"
        "Education\n"
        "B.Tech\n"
        "Skills\n"
        "React\n"
    )

    sections = detect_sections(text)
    grouped = group_sections_by_category(sections)

    assert len(grouped["skills"]) == 2

    contents = extract_section_content(sections, "skills")

    assert len(contents) == 2
    assert "Python" in contents[0]
    assert "React" in contents[1]

    print("Section grouping: PASSED")


def test_invalid_input():
    for value in ["", "   ", None, 123]:
        try:
            detect_sections(value)
            assert False, f"Expected error for {value!r}"
        except SectionDetectionError:
            pass

    print("Invalid input handling: PASSED")


def test_unusual_heading_formats():
    cases = {
        "1. EDUCATION": "education",
        "TECHNICAL SKILLS:": "skills",
        "• PROJECTS": "projects",
        "CERTIFICATIONS & LICENSES": "certifications",
        "PROFESSIONAL EXPERIENCE": "experience",
        "  ACADEMIC BACKGROUND  ": "education",
    }

    for heading, expected in cases.items():
        result = detect_heading(heading)

        actual = result["category"] if result else None

        assert actual == expected, (
            f"{heading!r}: expected {expected}, got {actual}"
        )

    print("Unusual heading formats: PASSED")

if __name__ == "__main__":
    print("\n========== SECTION DETECTOR TESTS ==========\n")

    tests = [
        test_heading_normalization,
        test_heading_detection,
        test_heading_variations,
        test_false_positive_rejection,
        test_section_extraction,
        test_section_boundaries,
        test_character_positions,
        test_grouping_and_content,
        test_invalid_input,
        test_unusual_heading_formats,
    ]

    passed = 0

    for test in tests:
        test()
        passed += 1

    print("\n============================================")
    print(f"Tests passed: {passed}/{len(tests)}")
    print("============================================")
