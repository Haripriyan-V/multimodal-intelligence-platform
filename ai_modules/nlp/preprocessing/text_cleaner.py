"""Text normalization, tokenization, and keyword extraction utilities."""

from __future__ import annotations

from collections import Counter
import re
from typing import Any, Dict, List

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "can", "could", "did", "do", "does", "for", "from", "had", "has", "have",
    "he", "her", "here", "him", "his", "how", "i", "if", "in", "into", "is",
    "it", "its", "may", "me", "might", "more", "most", "my", "no", "not", "of",
    "on", "or", "our", "out", "she", "should", "so", "some", "such", "than",
    "that", "the", "their", "them", "then", "there", "these", "they", "this",
    "those", "to", "too", "under", "up", "very", "was", "we", "were", "what",
    "when", "where", "which", "who", "will", "with", "would", "you", "your",
}

URL_PATTERN = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9']+")
SENTENCE_SPLIT_PATTERN = re.compile(r"[.!?]+")


def normalize_text(
    text: str,
    lowercase: bool = True,
    remove_urls: bool = True,
    remove_punctuation: bool = False,
) -> str:
    """Normalize raw text safely without external corpus dependencies."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Input text must be a non-empty string.")

    cleaned = text.strip()
    if remove_urls:
        cleaned = URL_PATTERN.sub(" ", cleaned)
    if lowercase:
        cleaned = cleaned.lower()
    if remove_punctuation:
        cleaned = re.sub(r"[^\w\s']", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def tokenize_text(text: str, remove_stopwords: bool = True) -> List[str]:
    """Tokenize text into alphanumeric tokens with optional stopword filtering."""
    normalized = normalize_text(text, lowercase=True, remove_urls=True)
    tokens = TOKEN_PATTERN.findall(normalized)
    if remove_stopwords:
        tokens = [tok for tok in tokens if tok not in STOPWORDS and len(tok) > 1]
    return tokens


def preprocess_text_pipeline(text: str, top_k_keywords: int = 8) -> Dict[str, Any]:
    """Run full deterministic text preprocessing and return token statistics."""
    normalized = normalize_text(text)
    all_tokens = tokenize_text(text, remove_stopwords=False)
    filtered_tokens = tokenize_text(text, remove_stopwords=True)
    sentences = [s.strip() for s in SENTENCE_SPLIT_PATTERN.split(text) if s.strip()]
    counts = Counter(filtered_tokens)

    return {
        "character_count": len(text),
        "sentence_count": len(sentences),
        "token_count": len(all_tokens),
        "filtered_token_count": len(filtered_tokens),
        "unique_token_count": len(set(filtered_tokens)),
        "normalized_preview": normalized[:300],
        "top_keywords": [
            {"keyword": word, "count": count}
            for word, count in counts.most_common(top_k_keywords)
        ],
    }
