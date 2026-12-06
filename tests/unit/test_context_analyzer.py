
"""
Tests for contextual sentence and entity analysis.
"""

from types import SimpleNamespace

from modules.nlp.context_analyzer import (
    ContextAnalysisError,
    analyze_context,
    _find_skill_matches,
    _interpret_entity,
)


SAMPLE_RESUME = """
PROFESSIONAL SUMMARY
Software developer with experience building web applications.

TECHNICAL SKILLS
Python, React, FastAPI, and MySQL.

WORK EXPERIENCE
Developed a web application using Python, React, and FastAPI.
Improved application performance by 30%.

PROJECTS
Built a resume parser using Python and spaCy.
"""


def test_sentence_classification():
    result = analyze_context(SAMPLE_RESUME)

    classifications = {
        sentence["classification"]
        for sentence in result["sentences"]
    }

    assert "professional_summary" in classifications
    assert "skill_statement" in classifications
    assert "responsibility" in classifications
    assert "achievement" in classifications
    assert "project_description" in classifications

    print("Sentence classification: PASSED")


def test_skill_extraction():
    result = analyze_context(SAMPLE_RESUME)

    extracted_skills = {
        item["skill"]
        for item in result["skill_matches"]
    }

    expected_skills = {
        "Python",
        "React",
        "FastAPI",
        "MySQL",
        "spaCy",
    }

    assert expected_skills.issubset(extracted_skills)

    print("Contextual skill extraction: PASSED")


def test_skill_character_positions():
    result = analyze_context(SAMPLE_RESUME)

    for item in result["skill_matches"]:
        original_match = SAMPLE_RESUME[
            item["start_char"]:item["end_char"]
        ]

        assert original_match == item["matched_text"]
        assert item["start_char"] < item["end_char"]

    print("Skill character positions: PASSED")


def test_entity_interpretation():
    # Simulate a spaCy entity that incorrectly labels Django
    # as a person. The skill matcher should identify it as
    # a technology instead.
    fake_entity = SimpleNamespace(
        text="Django",
        label_="PERSON",
        start_char=0,
        end_char=6,
    )

    skill_matches = [{
        "skill": "Django",
        "category": "Frameworks & Libraries",
        "matched_text": "Django",
        "start_char": 0,
        "end_char": 6,
    }]

    result = _interpret_entity(
        fake_entity,
        skill_matches,
        "I developed an application using Django.",
    )

    assert result["original_label"] == "PERSON"
    assert result["interpreted_type"] == "TECHNOLOGY"
    assert result["text"] == "Django"

    print("Contextual entity interpretation: PASSED")


def test_relationship_extraction():
    result = analyze_context(SAMPLE_RESUME)

    assert len(result["relationships"]) > 0

    relationship = result["relationships"][0]

    assert relationship["action"]
    assert relationship["skills"]
    assert relationship["evidence"]

    print("Action-skill relationship extraction: PASSED")


def test_original_text_preservation():
    result = analyze_context(SAMPLE_RESUME)

    assert result["original_text"] == SAMPLE_RESUME

    for sentence in result["sentences"]:
        original_sentence = SAMPLE_RESUME[
            sentence["start_char"]:sentence["end_char"]
        ]

        assert original_sentence == sentence["text"]

    print("Original text and sentence positions: PASSED")


def test_empty_input():
    try:
        analyze_context("")
    except ContextAnalysisError:
        print("Empty input handling: PASSED")
        return

    raise AssertionError("Empty input should raise ContextAnalysisError")


def test_invalid_input():
    try:
        analyze_context(None)
    except ContextAnalysisError:
        print("Invalid input handling: PASSED")
        return

    raise AssertionError("Invalid input should raise ContextAnalysisError")


if __name__ == "__main__":
    print("\n========== CONTEXT ANALYZER TESTS ==========\n")

    test_sentence_classification()
    test_skill_extraction()
    test_skill_character_positions()
    test_entity_interpretation()
    test_relationship_extraction()
    test_original_text_preservation()
    test_empty_input()
    test_invalid_input()

    print("\n========== TESTING COMPLETED ==========")
