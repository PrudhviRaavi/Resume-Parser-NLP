
from typing import Any, Dict, List, Optional

import spacy
from spacy.language import Language
from spacy.tokens import Doc


class NLPEngineError(Exception):
    """Custom exception for NLP engine errors."""
    pass


# Cached spaCy model shared across the application.
_nlp: Optional[Language] = None


def get_nlp_model() -> Language:
    """
    Load the spaCy English model once and reuse it.

    Raises:
        NLPEngineError: If the model is not installed or cannot be loaded.
    """
    global _nlp

    if _nlp is not None:
        return _nlp

    try:
        _nlp = spacy.load("en_core_web_sm")

    except OSError as error:
        raise NLPEngineError(
            "spaCy English model 'en_core_web_sm' is not installed. "
            "Install it using: "
            "python -m spacy download en_core_web_sm"
        ) from error

    except Exception as error:
        raise NLPEngineError(
            f"Unable to load the spaCy model: {error}"
        ) from error

    return _nlp


def process_text(text: str) -> Doc:
    """
    Process text using the shared spaCy model.

    Returns:
        spaCy Doc containing tokens, sentences, POS tags and entities.
    """
    if not isinstance(text, str):
        raise NLPEngineError("Input must be a string.")

    if not text.strip():
        raise NLPEngineError("Input text cannot be empty.")

    try:
        nlp = get_nlp_model()
        return nlp(text)

    except NLPEngineError:
        raise

    except Exception as error:
        raise NLPEngineError(
            f"Unable to process resume text: {error}"
        ) from error


def extract_tokens(doc: Doc) -> List[str]:
    """Extract tokens while excluding whitespace tokens."""
    return [
        token.text
        for token in doc
        if not token.is_space
    ]


def extract_lemmas(doc: Doc) -> List[str]:
    """Extract lowercase lemmas while excluding punctuation and spaces."""
    return [
        token.lemma_.lower()
        for token in doc
        if not token.is_space and not token.is_punct
    ]


def extract_pos_tags(doc: Doc) -> List[Dict[str, str]]:
    """Extract token text, coarse POS and detailed POS tags."""
    return [
        {
            "token": token.text,
            "pos": token.pos_,
            "tag": token.tag_,
        }
        for token in doc
        if not token.is_space
    ]


def extract_sentences(doc: Doc) -> List[Dict[str, Any]]:
    """Extract sentences with their original character positions."""
    return [
        {
            "text": sentence.text.strip(),
            "start_char": sentence.start_char,
            "end_char": sentence.end_char,
        }
        for sentence in doc.sents
        if sentence.text.strip()
    ]


def extract_named_entities(doc: Doc) -> List[Dict[str, Any]]:
    """Extract named entities with labels and character positions."""
    return [
        {
            "text": entity.text,
            "label": entity.label_,
            "description": spacy.explain(entity.label_) or "",
            "start_char": entity.start_char,
            "end_char": entity.end_char,
        }
        for entity in doc.ents
    ]


def analyze_text(text: str) -> Dict[str, Any]:
    """
    Run the shared NLP pipeline and return reusable analysis results.

    The original input is preserved without modification.
    """
    doc = process_text(text)

    return {
        "original_text": text,
        "tokens": extract_tokens(doc),
        "lemmas": extract_lemmas(doc),
        "pos_tags": extract_pos_tags(doc),
        "sentences": extract_sentences(doc),
        "entities": extract_named_entities(doc),
    }
