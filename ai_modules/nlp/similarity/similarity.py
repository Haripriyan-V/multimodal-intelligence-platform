"""TF-IDF cosine text similarity for comparing two text passages."""

from __future__ import annotations

from typing import Any, Dict

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def compute_text_similarity(text_a: str, text_b: str) -> Dict[str, Any]:
    """Compute TF-IDF cosine similarity between two non-empty texts."""
    if not isinstance(text_a, str) or not text_a.strip():
        raise ValueError("text_a must be a non-empty string.")
    if not isinstance(text_b, str) or not text_b.strip():
        raise ValueError("text_b must be a non-empty string.")

    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    try:
        mat = vec.fit_transform([text_a.strip(), text_b.strip()])
        sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
    except ValueError:
        # Fallback when stop_words removes all tokens (e.g., short stopwords-only strings)
        vec_raw = TfidfVectorizer()
        mat = vec_raw.fit_transform([text_a.strip(), text_b.strip()])
        sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])

    sim_clamped = round(max(0.0, min(1.0, sim)), 4)
    if sim_clamped >= 0.7:
        level = "high"
    elif sim_clamped >= 0.35:
        level = "moderate"
    else:
        level = "low"

    return {
        "similarity_score": sim_clamped,
        "similarity_level": level,
        "method": "sklearn:tfidf_cosine",
    }
