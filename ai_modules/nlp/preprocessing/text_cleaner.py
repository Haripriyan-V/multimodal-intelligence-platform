"""Text normalization, tokenization, stemming, lemmatization, and keyword extraction."""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
import re
from typing import Any, Dict, List

from nltk.stem import PorterStemmer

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
DECIMAL_DOT_PATTERN = re.compile(r"(?<=\d)\.(?=\d)")
ABBREVIATION_PATTERN = re.compile(
    r"\b(Mr|Mrs|Ms|Dr|Prof|Sr|Jr|Inc|Ltd|Corp|Co|vs|etc|e\.g|i\.e|U\.S|U\.K|No|Fig|Jan|Feb|Mar|Apr|Aug|Sept|Oct|Nov|Dec)\.",
    re.IGNORECASE,
)
SENTENCE_SPLIT_PATTERN = re.compile(r"(?<=[.!?])\s+|\n+")
_DECIMAL_TOKEN = "\x00DEC_DOT\x00"
_ABBR_TOKEN = "\x00ABBR_DOT\x00"
_STEMMER = PorterStemmer()


@lru_cache(maxsize=1)
def get_spacy_nlp():
    """Load the local spaCy English model if installed; return None otherwise."""
    try:
        import spacy

        return spacy.load("en_core_web_sm")
    except Exception:
        return None


def normalize_text(
    text: str,
    lowercase: bool = True,
    remove_urls: bool = True,
    remove_punctuation: bool = False,
) -> str:
    """Normalize raw text safely with URL and special-character handling."""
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


def stem_tokens(tokens: List[str]) -> List[str]:
    """Apply Porter stemming to a list of tokens."""
    return [_STEMMER.stem(tok) for tok in tokens]


def lemmatize_text(text: str, remove_stopwords: bool = True) -> List[str]:
    """Lemmatize text using spaCy en_core_web_sm when available, else fallback to tokens."""
    nlp = get_spacy_nlp()
    if nlp is None:
        return tokenize_text(text, remove_stopwords=remove_stopwords)

    cleaned = normalize_text(text, lowercase=False, remove_urls=True)
    doc = nlp(cleaned)
    lemmas: List[str] = []
    for tok in doc:
        if tok.is_space or tok.is_punct:
            continue
        lemma = tok.lemma_.strip().lower()
        if not lemma or lemma == "-pron-":
            lemma = tok.text.lower()
        if remove_stopwords and (tok.is_stop or lemma in STOPWORDS or len(lemma) <= 1):
            continue
        lemmas.append(lemma)
    return lemmas


def _regex_split_sentences(text: str) -> List[str]:
    """Split text into sentences while preserving decimals (e.g. $4.5) and common abbreviations."""
    protected = DECIMAL_DOT_PATTERN.sub(_DECIMAL_TOKEN, text.strip())
    protected = ABBREVIATION_PATTERN.sub(lambda m: m.group(0)[:-1] + _ABBR_TOKEN, protected)
    raw_parts = SENTENCE_SPLIT_PATTERN.split(protected)
    sentences: List[str] = []
    for part in raw_parts:
        restored = part.replace(_DECIMAL_TOKEN, ".").replace(_ABBR_TOKEN, ".").strip()
        if restored:
            sentences.append(restored)
    return sentences


def split_sentences(text: str) -> List[str]:
    """Split text into non-empty sentences using spaCy or decimal-aware regex fallback."""
    if not isinstance(text, str) or not text.strip():
        return []
    nlp = get_spacy_nlp()
    if nlp is not None:
        doc = nlp(text.strip())
        raw_sents = [sent.text.strip() for sent in doc.sents if sent.text.strip()]
        if raw_sents:
            # Guard against rare decimal boundary splits (e.g., "$4." + "5 million")
            merged: List[str] = []
            for sent in raw_sents:
                if merged and merged[-1].endswith(".") and len(merged[-1]) >= 2 and merged[-1][-2].isdigit() and sent[0].isdigit():
                    merged[-1] = f"{merged[-1]}{sent}"
                else:
                    merged.append(sent)
            return merged
    return _regex_split_sentences(text)


def extract_keyphrases(text: str, top_k: int = 8) -> List[Dict[str, Any]]:
    """Extract noun-phrase keyphrases via spaCy when available, else filtered bigrams."""
    nlp = get_spacy_nlp()
    if nlp is not None:
        doc = nlp(normalize_text(text, lowercase=False, remove_urls=True))
        phrases = []
        for chunk in doc.noun_chunks:
            phrase = re.sub(r"\s+", " ", chunk.text.strip().lower())
            words = [w for w in phrase.split() if w not in STOPWORDS]
            if len(words) >= 2:
                phrases.append(" ".join(words))
        counts = Counter(phrases)
        return [{"keyphrase": p, "count": c} for p, c in counts.most_common(top_k)]

    tokens = tokenize_text(text, remove_stopwords=True)
    bigrams = [f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)]
    counts = Counter(bigrams)
    return [{"keyphrase": p, "count": c} for p, c in counts.most_common(top_k)]


def preprocess_text_pipeline(text: str, top_k_keywords: int = 8) -> Dict[str, Any]:
    """Run full preprocessing (normalization, tokenization, stemming, lemmatization, keywords)."""
    normalized = normalize_text(text)
    all_tokens = tokenize_text(text, remove_stopwords=False)
    filtered_tokens = tokenize_text(text, remove_stopwords=True)
    stemmed = stem_tokens(filtered_tokens)
    lemmatized = lemmatize_text(text, remove_stopwords=True)
    sentences = split_sentences(text)
    counts = Counter(lemmatized or filtered_tokens)

    return {
        "character_count": len(text),
        "sentence_count": len(sentences),
        "token_count": len(all_tokens),
        "filtered_token_count": len(filtered_tokens),
        "unique_token_count": len(set(lemmatized or filtered_tokens)),
        "normalized_preview": normalized[:300],
        "tokens_sample": filtered_tokens[:20],
        "stemmed_sample": stemmed[:20],
        "lemmatized_sample": lemmatized[:20],
        "top_keywords": [
            {"keyword": word, "count": count}
            for word, count in counts.most_common(top_k_keywords)
        ],
        "keyphrases": extract_keyphrases(text, top_k=min(top_k_keywords, 6)),
        "spacy_enabled": get_spacy_nlp() is not None,
    }
