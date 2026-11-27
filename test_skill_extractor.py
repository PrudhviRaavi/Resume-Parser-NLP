
from modules.skill_extractor import (
    extract_technical_skills,
    get_skill_statistics,
    SkillExtractionError,
)


def test_basic_extraction():
    text = """
    Skills: Python, Java, React, Django, MySQL,
    Machine Learning, NLP, Git, Docker and AWS.
    """

    skills = extract_technical_skills(text)

    assert "Python" in skills["Programming Languages"]
    assert "Java" in skills["Programming Languages"]
    assert "React" in skills["Frameworks & Libraries"]
    assert "Django" in skills["Frameworks & Libraries"]
    assert "MySQL" in skills["Databases"]
    assert "Machine Learning" in skills["AI & Machine Learning"]
    assert "Natural Language Processing" in skills["AI & Machine Learning"]
    assert "Git" in skills["Tools & Platforms"]
    assert "Docker" in skills["Tools & Platforms"]
    assert "AWS" in skills["Tools & Platforms"]

    print("Basic extraction: PASSED")


def test_case_insensitive_matching():
    text = "PYTHON, javaScript, REACT and machine learning"

    skills = extract_technical_skills(text)

    assert "Python" in skills["Programming Languages"]
    assert "JavaScript" in skills["Programming Languages"]
    assert "React" in skills["Frameworks & Libraries"]
    assert "Machine Learning" in skills["AI & Machine Learning"]

    print("Case-insensitive matching: PASSED")


def test_duplicate_removal():
    text = "Python Python python PYTHON"

    skills = extract_technical_skills(text)

    assert skills["Programming Languages"].count("Python") == 1

    print("Duplicate removal: PASSED")



def test_partial_word_matching():
    text = """
    I enjoy programming and writing.
    JavaScript is a popular programming language.
    """

    skills = extract_technical_skills(text)

    assert "Java" not in skills.get("Programming Languages", [])
    assert "Python" not in skills.get("Programming Languages", [])

    print("Partial-word matching: PASSED")


def test_special_character_skills():
    text = "C++, C#, CI/CD and Node.js"

    skills = extract_technical_skills(text)

    assert "C++" in skills["Programming Languages"]
    assert "C#" in skills["Programming Languages"]
    assert "CI/CD" in skills["Development & Other Technologies"]
    assert "Node.js" in skills["Frameworks & Libraries"]

    print("Special-character skills: PASSED")


def test_empty_input():
    try:
        extract_technical_skills("")
        assert False, "Expected SkillExtractionError"
    except SkillExtractionError:
        pass

    print("Empty input validation: PASSED")


def test_invalid_input():
    try:
        extract_technical_skills(None)
        assert False, "Expected SkillExtractionError"
    except SkillExtractionError:
        pass

    print("Invalid input validation: PASSED")


def test_skill_statistics():
    skills = {
        "Programming Languages": ["Python", "Java"],
        "Databases": ["MySQL"],
        "AI & Machine Learning": ["Machine Learning"],
    }

    stats = get_skill_statistics(skills)

    assert stats["total_unique_skills"] == 4
    assert stats["total_categories"] == 3
    assert stats["category_counts"]["Programming Languages"] == 2

    print("Skill statistics: PASSED")


if __name__ == "__main__":
    test_basic_extraction()
    test_case_insensitive_matching()
    test_duplicate_removal()
    test_partial_word_matching()
    test_special_character_skills()
    test_empty_input()
    test_invalid_input()
    test_skill_statistics()

    print("\nAll skill extractor tests completed!")
