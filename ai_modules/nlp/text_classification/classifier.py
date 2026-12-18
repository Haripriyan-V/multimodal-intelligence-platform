"""Configurable zero-shot / semantic TF-IDF text classification."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ai_modules.nlp.preprocessing.text_cleaner import get_spacy_nlp, lemmatize_text

DEFAULT_CATEGORIES = [
    "Finance & Markets",
    "Business & Sales",
    "Technology & AI",
    "Customer Feedback & Support",
    "Healthcare & Science",
    "Operations & Logistics",
]

CATEGORY_DESCRIPTORS: Dict[str, str] = {
    "finance": "finance markets stock revenue profit profitability expenses quarterly earnings margin price investment",
    "business": "business sales revenue enterprise customer retention growth strategy corporate quarterly",
    "technology": "technology ai software cloud machine learning model api platform automation digital",
    "customer": "customer feedback support ticket issue service satisfaction complaint review response",
    "healthcare": "healthcare medical clinical patient diagnosis hospital treatment biology science",
    "operations": "operations logistics supply chain delivery shipping warehouse inventory bottleneck",
    "sports": "sports football cricket basketball tournament match player score team coach championship",
}


@lru_cache(maxsize=2)
def _get_zero_shot_pipeline(allow_download: bool = False):
    import os

    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    from transformers import pipeline

    return pipeline(
        "zero-shot-classification",
        model="valhalla/distilbart-mnli-12-1",
        device=-1,
        model_kwargs={"local_files_only": not allow_download},
    )


def _expand_label(label: str) -> str:
    lower = label.lower()
    extras = [desc for key, desc in CATEGORY_DESCRIPTORS.items() if key in lower]
    return f"{label} {' '.join(extras)}".strip()


def classify_text(
    text: str,
    categories: Optional[Sequence[str]] = None,
    mode: str = "semantic",
) -> Dict[str, Any]:
    """Classify text into configurable categories using zero-shot NLI or lemmatized TF-IDF similarity."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Input text must be a non-empty string.")

    labels = [c.strip() for c in (categories or DEFAULT_CATEGORIES) if c and c.strip()]
    if len(labels) < 2:
        raise ValueError("Provide at least 2 candidate categories for text classification.")

    fallback_reason: str | None = None
    if mode == "transformer":
        try:
            clf = _get_zero_shot_pipeline()
            res = clf(text[:1500], candidate_labels=labels)
            ranked = [
                {"category": lbl, "score": round(float(sc), 4)}
                for lbl, sc in zip(res["labels"], res["scores"])
            ]
            return {
                "method": "transformer:zero-shot-nli",
                "predicted_category": ranked[0]["category"],
                "confidence": ranked[0]["score"],
                "scores": ranked,
                "fallback_reason": None,
            }
        except Exception as exc:
            fallback_reason = f"Zero-shot transformer unavailable ({exc}); used semantic similarity scoring."

    doc_lemmas = " ".join(lemmatize_text(text, remove_stopwords=True)) or text
    expanded_labels = [" ".join(lemmatize_text(_expand_label(lbl), remove_stopwords=True)) or lbl for lbl in labels]

    corpus = [doc_lemmas] + expanded_labels
    vec = TfidfVectorizer(ngram_range=(1, 2), analyzer="word")
    tfidf = vec.fit_transform(corpus)
    word_sims = cosine_similarity(tfidf[0:1], tfidf[1:]).ravel()

    combined = word_sims.copy()
    nlp = get_spacy_nlp()
    if nlp is not None and nlp.vocab.vectors_length > 0:
        doc_obj = nlp(text[:1000])
        spacy_sims = np.array([max(0.0, float(doc_obj.similarity(nlp(lbl)))) for lbl in labels])
        combined = 0.65 * combined + 0.35 * spacy_sims

    exp_scores = np.exp((combined - np.max(combined)) * 6.0)
    probs = exp_scores / np.sum(exp_scores)

    ranked = sorted(
        [
            {"category": lbl, "score": round(float(p), 4)}
            for lbl, p in zip(labels, probs)
        ],
        key=lambda item: item["score"],
        reverse=True,
    )

    return {
        "method": "semantic:lemmatized_tfidf",
        "predicted_category": ranked[0]["category"],
        "confidence": ranked[0]["score"],
        "scores": ranked,
        "fallback_reason": fallback_reason,
    }
