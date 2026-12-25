"""Natural Language Processing (NLP) module."""

from ai_modules.nlp.language_detection.detector import detect_language
from ai_modules.nlp.named_entity_recognition.ner import extract_named_entities
from ai_modules.nlp.preprocessing.document_loader import (
    SUPPORTED_TEXT_EXTENSIONS,
    extract_text_from_upload,
)
from ai_modules.nlp.preprocessing.text_cleaner import (
    extract_keyphrases,
    lemmatize_text,
    normalize_text,
    preprocess_text_pipeline,
    split_sentences,
    stem_tokens,
    tokenize_text,
)
from ai_modules.nlp.question_answering.qa import answer_question_from_text
from ai_modules.nlp.sentiment_analysis.analyzer import (
    analyze_sentiment,
    analyze_sentiment_lexicon,
)
from ai_modules.nlp.similarity.similarity import compute_text_similarity
from ai_modules.nlp.text_classification.classifier import (
    DEFAULT_CATEGORIES,
    classify_text,
)
from ai_modules.nlp.text_summarization.summarizer import summarize_text

__all__ = [
    "SUPPORTED_TEXT_EXTENSIONS",
    "extract_text_from_upload",
    "normalize_text",
    "tokenize_text",
    "stem_tokens",
    "lemmatize_text",
    "split_sentences",
    "extract_keyphrases",
    "preprocess_text_pipeline",
    "analyze_sentiment_lexicon",
    "analyze_sentiment",
    "extract_named_entities",
    "detect_language",
    "summarize_text",
    "DEFAULT_CATEGORIES",
    "classify_text",
    "answer_question_from_text",
    "compute_text_similarity",
]
