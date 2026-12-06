
from modules.nlp.nlp_engine import (
    NLPEngineError,
    get_nlp_model,
    process_text,
    analyze_text,
)


def test_model_loading():
    model1 = get_nlp_model()
    model2 = get_nlp_model()

    assert model1 is model2
    print("Model loading and caching: PASSED")


def test_text_processing():
    text = (
        "Prudhvi is a software developer. "
        "He works with Python and React."
    )

    doc = process_text(text)

    assert len(doc) > 0
    assert doc.text == text
    print("Text processing: PASSED")


def test_token_extraction():
    text = "Python developer builds applications."

    result = analyze_text(text)

    assert "Python" in result["tokens"]
    assert "developer" in result["tokens"]
    print("Token extraction: PASSED")


def test_lemmatization():
    text = "Developing applications and building systems."

    result = analyze_text(text)

    assert "develop" in result["lemmas"]
    assert "application" in result["lemmas"]
    print("Lemmatization: PASSED")


def test_pos_tagging():
    text = "Python developers build applications."

    result = analyze_text(text)

    assert len(result["pos_tags"]) > 0
    assert all(
        "token" in item
        and "pos" in item
        and "tag" in item
        for item in result["pos_tags"]
    )
    print("POS tagging: PASSED")


def test_sentence_extraction():
    text = (
        "I develop web applications. "
        "I also work with machine learning."
    )

    result = analyze_text(text)

    assert len(result["sentences"]) == 2
    assert result["sentences"][0]["text"] == (
        "I develop web applications."
    )
    print("Sentence extraction: PASSED")


def test_sentence_character_positions():
    text = "Python is useful. React is popular."

    result = analyze_text(text)

    for sentence in result["sentences"]:
        extracted = text[
            sentence["start_char"]:sentence["end_char"]
        ]

        assert extracted == sentence["text"]

    print("Sentence character positions: PASSED")


def test_named_entity_extraction():
    text = (
        "Prudhvi works at Microsoft in Hyderabad. "
        "He develops Python applications."
    )

    result = analyze_text(text)

    assert len(result["entities"]) > 0

    assert all(
        "text" in entity
        and "label" in entity
        and "start_char" in entity
        and "end_char" in entity
        for entity in result["entities"]
    )

    print("Named entity extraction: PASSED")


def test_original_text_preservation():
    text = "  Python Developer  "

    result = analyze_text(text)

    assert result["original_text"] == text
    print("Original text preservation: PASSED")


def test_invalid_input():
    invalid_inputs = ["", "   ", None, 123]

    for value in invalid_inputs:
        try:
            process_text(value)
            assert False, f"Expected error for input: {value!r}"

        except NLPEngineError:
            pass

    print("Invalid input handling: PASSED")


if __name__ == "__main__":
    print("\n========== NLP ENGINE TESTS ==========\n")

    tests = [
        test_model_loading,
        test_text_processing,
        test_token_extraction,
        test_lemmatization,
        test_pos_tagging,
        test_sentence_extraction,
        test_sentence_character_positions,
        test_named_entity_extraction,
        test_original_text_preservation,
        test_invalid_input,
    ]

    passed = 0

    for test in tests:
        test()
        passed += 1

    print("\n======================================")
    print(f"Tests passed: {passed}/{len(tests)}")
    print("======================================")
