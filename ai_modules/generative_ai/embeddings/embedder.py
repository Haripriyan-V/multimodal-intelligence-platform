"""Text embedding engine using SentenceTransformers with deterministic TF-IDF fallback."""

from __future__ import annotations

from functools import lru_cache
import os
from typing import List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


@lru_cache(maxsize=2)
def _load_sentence_transformer(model_name: str, local_files_only: bool = True):
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name, local_files_only=local_files_only)


class TextEmbedder:
    """Generate L2-normalized dense embeddings for RAG indexing and retrieval."""

    def __init__(
        self,
        model_name: Optional[str] = None,
        allow_download: bool = False,
    ):
        self.model_name = model_name or os.getenv(
            "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
        )
        self.allow_download = allow_download
        self._st_model = None
        self._tfidf: Optional[TfidfVectorizer] = None
        self.backend_name: str = "uninitialized"
        self.fallback_reason: Optional[str] = None
        self._init_backend()

    def _init_backend(self) -> None:
        try:
            self._st_model = _load_sentence_transformer(
                self.model_name, local_files_only=not self.allow_download
            )
            self.backend_name = f"sentence_transformers:{self.model_name}"
            self.fallback_reason = None
        except Exception as exc:
            self._st_model = None
            self.backend_name = "fallback:tfidf_l2"
            self.fallback_reason = (
                f"SentenceTransformer '{self.model_name}' unavailable locally ({exc}); "
                "using L2-normalized TF-IDF embeddings."
            )

    def fit_and_embed_corpus(self, texts: List[str]) -> np.ndarray:
        """Fit corpus vocabulary (when using TF-IDF fallback) and return float32 unit vectors."""
        if not texts:
            return np.zeros((0, 1), dtype=np.float32)

        if self._st_model is not None:
            vecs = self._st_model.encode(
                texts, convert_to_numpy=True, normalize_embeddings=True
            )
            return np.asarray(vecs, dtype=np.float32)

        self._tfidf = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            max_features=4096,
        )
        matrix = self._tfidf.fit_transform(texts).toarray().astype(np.float32)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return matrix / norms

    def embed_query(self, query: str) -> np.ndarray:
        """Embed a single query string into the same vector space as the corpus."""
        if self._st_model is not None:
            vec = self._st_model.encode(
                [query], convert_to_numpy=True, normalize_embeddings=True
            )
            return np.asarray(vec, dtype=np.float32)

        if self._tfidf is None:
            raise RuntimeError("TF-IDF embedder has not been fitted on any document corpus.")
        vec = self._tfidf.transform([query]).toarray().astype(np.float32)
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        return vec

    def status(self) -> Tuple[str, Optional[str]]:
        return self.backend_name, self.fallback_reason
