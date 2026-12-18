"""Document question answering via TF-IDF retrieval and optional DistilBERT SQuAD."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ai_modules.nlp.preprocessing.text_cleaner import split_sentences


@lru_cache(maxsize=2)
def _get_qa_pipeline(allow_download: bool = False):
    import os

    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    from transformers import pipeline

    return pipeline(
        "question-answering",
        model="distilbert-base-cased-distilled-squad",
        device=-1,
        model_kwargs={"local_files_only": not allow_download},
    )


def answer_question_from_text(
    context: str,
    question: str,
    use_transformer: bool = True,
) -> Dict[str, Any]:
    """Answer a natural-language question grounded in the provided text context."""
    if not isinstance(context, str) or not context.strip():
        raise ValueError("Context text must be a non-empty string.")
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question must be a non-empty string.")

    sentences = split_sentences(context)
    if not sentences:
        raise ValueError("No readable sentences found in context text.")

    # Retrieve top-3 relevant sentences via TF-IDF cosine similarity
    try:
        vec = TfidfVectorizer(stop_words="english")
        matrix = vec.fit_transform(sentences + [question])
        sims = cosine_similarity(matrix[-1:], matrix[:-1]).ravel()
    except ValueError:
        vec = TfidfVectorizer()
        matrix = vec.fit_transform(sentences + [question])
        sims = cosine_similarity(matrix[-1:], matrix[:-1]).ravel()

    ranked_idx = np.argsort(sims)[::-1].tolist()
    top_passages: List[Dict[str, Any]] = [
        {"sentence": sentences[i], "similarity": round(float(sims[i]), 4)}
        for i in ranked_idx[:3]
    ]
    best_passage = top_passages[0]["sentence"]
    best_sim = top_passages[0]["similarity"]
    retrieval_context = " ".join(p["sentence"] for p in top_passages)

    fallback_reason: str | None = None
    if use_transformer:
        try:
            qa = _get_qa_pipeline()
            res = qa(question=question.strip(), context=retrieval_context[:2000])
            return {
                "method": "transformer:distilbert-base-cased-distilled-squad",
                "question": question.strip(),
                "answer": res["answer"].strip(),
                "confidence": round(float(res["score"]), 4),
                "supporting_passages": top_passages,
                "fallback_reason": None,
            }
        except Exception as exc:
            fallback_reason = f"Transformer QA unavailable ({exc}); returned top retrieved passage."

    return {
        "method": "retrieval:tfidf_cosine",
        "question": question.strip(),
        "answer": best_passage,
        "confidence": best_sim,
        "supporting_passages": top_passages,
        "fallback_reason": fallback_reason,
    }
