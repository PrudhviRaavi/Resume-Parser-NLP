
import re
import unicodedata
from typing import Any

import nltk
import spacy

from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import sent_tokenize, word_tokenize


# =========================================================
# 1. CUSTOM EXCEPTION
# =========================================================

class TextPreprocessingError(Exception):
    """Raised when resume text preprocessing fails."""
    pass


# =========================================================
# 2. INITIALIZATION
# =========================================================

# Load spaCy model only when required.
_nlp = None

# Initialize NLTK components.
lemmatizer = WordNetLemmatizer()
english_stopwords = set(stopwords.words("english"))


def get_spacy_model():
    """Load and cache the spaCy English model."""

    global _nlp

    if _nlp is None:
        try:
            _nlp = spacy.load("en_core_web_sm")
        except OSError as error:
            raise TextPreprocessingError(
                "spaCy model 'en_core_web_sm' is not installed."
            ) from error

    return _nlp


# =========================================================
# 3. TEXT CLEANING
# =========================================================

def clean_text(text: str) -> str:
    """
    Remove unnecessary formatting noise while preserving
    meaningful resume content and punctuation.
    """

    if not isinstance(text, str):
        raise TextPreprocessingError(
            "Input must be a string."
        )

    if not text.strip():
        raise TextPreprocessingError(
            "Resume text cannot be empty."
        )

    # Normalize Unicode characters.
    text = unicodedata.normalize("NFKC", text)

    # Remove null bytes and unwanted control characters.
    text = re.sub(
        r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]",
        " ",
        text
    )

    # Normalize line endings.
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove excessive whitespace.
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines.
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# =========================================================
# 4. TEXT NORMALIZATION
# =========================================================

def normalize_text(text: str) -> str:
    """
    Standardize text for NLP processing.

    Original text remains unchanged.
    """

    if not isinstance(text, str):
        raise TextPreprocessingError(
            "Input must be a string."
        )

    # Convert text to lowercase.
    text = text.lower()

    # Normalize spaces around newlines.
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", text)

    # Collapse repeated spaces.
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =========================================================
# 5. TOKENIZATION
# =========================================================

def tokenize_text(text: str) -> list[str]:
    """Split text into individual tokens."""

    if not text.strip():
        return []

    try:
        return word_tokenize(text)

    except LookupError as error:
        raise TextPreprocessingError(
            "NLTK tokenization resources are missing."
        ) from error


# =========================================================
# 6. STOPWORD REMOVAL
# =========================================================

def remove_stopwords(tokens: list[str]) -> list[str]:
    """
    Remove common English stopwords and standalone
    punctuation tokens.

    Original tokens are not modified.
    """

    filtered_tokens = []

    for token in tokens:

        if token.lower() in english_stopwords:
            continue

        # Remove tokens containing only punctuation.
        if re.fullmatch(r"[^\w]+", token):
            continue

        filtered_tokens.append(token)

    return filtered_tokens


# =========================================================
# 7. PART-OF-SPEECH TAGGING
# =========================================================

def get_pos_tags(tokens: list[str]) -> list[dict[str, str]]:
    """
    Identify grammatical categories using NLTK POS tagging.
    """

    if not tokens:
        return []

    try:
        tagged_tokens = nltk.pos_tag(tokens)

        return [
            {
                "token": token,
                "pos": tag
            }
            for token, tag in tagged_tokens
        ]

    except LookupError as error:
        raise TextPreprocessingError(
            "NLTK POS tagging resources are missing."
        ) from error


# =========================================================
# 8. LEMMATIZATION
# =========================================================

def get_wordnet_pos(tag: str) -> str:
    """Convert NLTK POS tags into WordNet POS categories."""

    if tag.startswith("J"):
        return "a"

    if tag.startswith("V"):
        return "v"

    if tag.startswith("N"):
        return "n"

    if tag.startswith("R"):
        return "r"

    return "n"


def lemmatize_tokens(
    pos_tags: list[dict[str, str]]
) -> list[str]:
    """
    Convert words into their base dictionary forms.
    Uses POS information for better accuracy.
    """

    lemmas = []

    for item in pos_tags:

        token = item["token"]
        pos = get_wordnet_pos(item["pos"])

        lemma = lemmatizer.lemmatize(token, pos=pos)

        lemmas.append(lemma)

    return lemmas


# =========================================================
# 9. SENTENCE TOKENIZATION
# =========================================================

def extract_sentences(text: str) -> list[str]:
    """Split resume text into individual sentences."""

    if not text.strip():
        return []

    try:
        return sent_tokenize(text)

    except LookupError as error:
        raise TextPreprocessingError(
            "NLTK sentence tokenization resources are missing."
        ) from error


# =========================================================
# 10. NAMED ENTITY RECOGNITION
# =========================================================

def extract_named_entities(text: str) -> list[dict[str, Any]]:
    """
    Identify named entities using spaCy.

    Examples:
    PERSON, ORG, GPE, DATE, LOC, MONEY.
    """

    if not text.strip():
        return []

    nlp = get_spacy_model()
    doc = nlp(text)

    entities = []

    for entity in doc.ents:

        entities.append({
            "text": entity.text,
            "label": entity.label_,
            "description": spacy.explain(entity.label_)
        })

    return entities


# =========================================================
# 11. MAIN PREPROCESSING PIPELINE
# =========================================================

def preprocess_text(text: str) -> dict[str, Any]:
    """
    Execute the complete NLP preprocessing pipeline.

    Returns original text, cleaned text, normalized text,
    tokens, filtered tokens, lemmas, POS tags,
    sentences and named entities.
    """

    try:

        # Preserve original extracted text.
        original_text = text

        # Clean and normalize.
        cleaned = clean_text(text)
        normalized = normalize_text(cleaned)

        # Tokenization.
        tokens = tokenize_text(normalized)

        # Stopword removal.
        filtered_tokens = remove_stopwords(tokens)

        # POS tagging.
        pos_tags = get_pos_tags(filtered_tokens)

        # Lemmatization.
        lemmas = lemmatize_tokens(pos_tags)

        # Sentence extraction.
        sentences = extract_sentences(cleaned)

        # Named Entity Recognition.
        entities = extract_named_entities(cleaned)

        return {
            "original_text": original_text,
            "cleaned_text": cleaned,
            "normalized_text": normalized,
            "tokens": tokens,
            "filtered_tokens": filtered_tokens,
            "lemmas": lemmas,
            "pos_tags": pos_tags,
            "sentences": sentences,
            "entities": entities
        }

    except TextPreprocessingError:
        raise

    except Exception as error:
        raise TextPreprocessingError(
            f"Text preprocessing failed: {error}"
        ) from error
