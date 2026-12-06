
from modules.text_preprocessor import (
    clean_text,
    normalize_text,
    tokenize_text,
    remove_stopwords,
    get_pos_tags,
    lemmatize_tokens,
    extract_sentences,
    extract_named_entities,
    preprocess_text,
    TextPreprocessingError
)


# =========================================================
# SAMPLE RESUME
# =========================================================

sample_resume = """
JOHN SMITH

Python Developer

Email: john.smith@example.com
Phone: +91 9876543210

SUMMARY

John Smith is a Python developer with 3 years of experience
in software development and machine learning.

EXPERIENCE

Software Engineer at Google, Bangalore.
Worked on Python, Django, SQL and Machine Learning.

EDUCATION

B.Tech in Computer Science from ABC University in 2023.

SKILLS

Python, Java, SQL, Machine Learning, NLP, React.js.
"""


# =========================================================
# TEST 1: TEXT CLEANING
# =========================================================

print("\n========== TEST 1: TEXT CLEANING ==========")

cleaned = clean_text(sample_resume)

assert isinstance(cleaned, str)
assert "JOHN SMITH" in cleaned

print("Text cleaning: PASSED")


# =========================================================
# TEST 2: NORMALIZATION
# =========================================================

print("\n========== TEST 2: NORMALIZATION ==========")

normalized = normalize_text(cleaned)

assert normalized == normalized.lower()
assert "john smith" in normalized

print("Text normalization: PASSED")


# =========================================================
# TEST 3: TOKENIZATION
# =========================================================

print("\n========== TEST 3: TOKENIZATION ==========")

tokens = tokenize_text(normalized)

assert len(tokens) > 0
assert "python" in tokens

print("Tokenization: PASSED")
print("Total tokens:", len(tokens))


# =========================================================
# TEST 4: STOPWORD REMOVAL
# =========================================================

print("\n========== TEST 4: STOPWORD REMOVAL ==========")

filtered = remove_stopwords(tokens)

assert len(filtered) <= len(tokens)
assert "python" in filtered

print("Stopword removal: PASSED")
print("Filtered tokens:", len(filtered))


# =========================================================
# TEST 5: POS TAGGING
# =========================================================

print("\n========== TEST 5: POS TAGGING ==========")

pos_tags = get_pos_tags(filtered)

assert len(pos_tags) == len(filtered)
assert all("token" in item and "pos" in item for item in pos_tags)

print("POS tagging: PASSED")
print("Sample POS tags:", pos_tags[:5])


# =========================================================
# TEST 6: LEMMATIZATION
# =========================================================

print("\n========== TEST 6: LEMMATIZATION ==========")

lemmas = lemmatize_tokens(pos_tags)

assert len(lemmas) == len(pos_tags)

print("Lemmatization: PASSED")
print("Sample lemmas:", lemmas[:10])


# =========================================================
# TEST 7: SENTENCE EXTRACTION
# =========================================================

print("\n========== TEST 7: SENTENCE EXTRACTION ==========")

sentences = extract_sentences(cleaned)

assert len(sentences) > 0

print("Sentence extraction: PASSED")
print("Total sentences:", len(sentences))


# =========================================================
# TEST 8: NAMED ENTITY RECOGNITION
# =========================================================

print("\n========== TEST 8: NAMED ENTITY RECOGNITION ==========")

entities = extract_named_entities(cleaned)

assert isinstance(entities, list)
assert all(
    "text" in entity and "label" in entity
    for entity in entities
)

print("Named Entity Recognition: PASSED")

for entity in entities:
    print(entity)


# =========================================================
# TEST 9: COMPLETE PIPELINE
# =========================================================

print("\n========== TEST 9: COMPLETE PIPELINE ==========")

result = preprocess_text(sample_resume)

assert result["original_text"] == sample_resume
assert len(result["tokens"]) > 0
assert len(result["filtered_tokens"]) > 0
assert len(result["lemmas"]) > 0
assert len(result["sentences"]) > 0

print("Complete preprocessing pipeline: PASSED")

print("\nOutput keys:")
for key in result:
    print("-", key)


# =========================================================
# TEST 10: EMPTY INPUT VALIDATION
# =========================================================

print("\n========== TEST 10: INPUT VALIDATION ==========")

try:
    preprocess_text("   ")
    raise AssertionError("Empty input should have failed.")

except TextPreprocessingError:
    print("Empty input validation: PASSED")


print("\n==========================================")
print("ALL NLP PREPROCESSING TESTS COMPLETED!")
print("==========================================")
