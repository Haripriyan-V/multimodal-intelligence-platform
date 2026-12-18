"""Extractive TF-IDF and optional transformer abstractive text summarization."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from ai_modules.nlp.preprocessing.text_cleaner import split_sentences


@lru_cache(maxsize=2)
def _get_abstractive_summarizer(allow_download: bool = False):
    import os

    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    from transformers import pipeline

    return pipeline(
        "summarization",
        model="sshleifer/distilbart-cnn-12-6",
        device=-1,
        model_kwargs={"local_files_only": not allow_download},
    )


def summarize_text(
    text: str,
    max_sentences: int = 3,
    mode: str = "extractive",
) -> Dict[str, Any]:
    """Summarize text using TF-IDF extractive scoring or optional DistilBART abstractive mode."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Input text must be a non-empty string.")
    if max_sentences < 1 or max_sentences > 10:
        raise ValueError("max_sentences must be between 1 and 10.")

    sentences = split_sentences(text)
    if not sentences:
        raise ValueError("No sentences found to summarize.")

    if mode == "abstractive" and len(text.split()) >= 35:
        try:
            summarizer = _get_abstractive_summarizer()
            out = summarizer(text[:3000], max_length=130, min_length=25, do_sample=False)[0]
            summary_txt = out["summary_text"].strip()
            return {
                "method": "abstractive:distilbart-cnn-12-6",
                "summary": summary_txt,
                "selected_sentences": [summary_txt],
                "original_sentence_count": len(sentences),
                "compression_ratio": round(len(summary_txt) / max(len(text), 1), 3),
                "fallback_reason": None,
            }
        except Exception as exc:
            fallback_reason = f"Abstractive summarizer unavailable ({exc}); used TF-IDF extractive summarization."
    else:
        fallback_reason = None

    if len(sentences) <= max_sentences:
        joined = " ".join(sentences)
        return {
            "method": "extractive:tfidf",
            "summary": joined,
            "selected_sentences": sentences,
            "original_sentence_count": len(sentences),
            "compression_ratio": round(len(joined) / max(len(text), 1), 3),
            "fallback_reason": fallback_reason,
        }

    try:
        vec = TfidfVectorizer(stop_words="english")
        tfidf = vec.fit_transform(sentences)
        scores = np.asarray(tfidf.sum(axis=1)).ravel()
    except ValueError:
        scores = np.array([len(s.split()) for s in sentences], dtype=float)

    # Slight boost for opening sentence to preserve topic framing
    if len(scores) > 0:
        scores[0] *= 1.15

    top_indices = sorted(np.argsort(scores)[-max_sentences:].tolist())
    selected = [sentences[i] for i in top_indices]
    summary_text = " ".join(selected)

    return {
        "method": "extractive:tfidf",
        "summary": summary_text,
        "selected_sentences": selected,
        "original_sentence_count": len(sentences),
        "compression_ratio": round(len(summary_text) / max(len(text), 1), 3),
        "fallback_reason": fallback_reason,
    }
