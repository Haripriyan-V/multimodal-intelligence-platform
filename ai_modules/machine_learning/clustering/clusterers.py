"""Supported Scikit-learn clustering algorithms."""

from __future__ import annotations

from typing import Any, Dict, Optional

from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans

CLUSTERING_ALGORITHMS = ("kmeans", "agglomerative", "dbscan")


def get_clusterer(
    algorithm: str = "kmeans",
    n_clusters: int = 3,
    random_state: int = 42,
    hyperparams: Optional[Dict[str, Any]] = None,
):
    """Instantiate a Scikit-learn clustering estimator."""
    params = dict(hyperparams or {})
    algo = algorithm.strip().lower()

    if algo == "kmeans":
        if n_clusters < 2:
            raise ValueError("n_clusters must be at least 2 for KMeans.")
        params.setdefault("n_clusters", n_clusters)
        params.setdefault("n_init", 10)
        params.setdefault("random_state", random_state)
        return KMeans(**params)
    if algo == "agglomerative":
        if n_clusters < 2:
            raise ValueError("n_clusters must be at least 2 for AgglomerativeClustering.")
        params.setdefault("n_clusters", n_clusters)
        return AgglomerativeClustering(**params)
    if algo == "dbscan":
        params.setdefault("eps", 0.5)
        params.setdefault("min_samples", 5)
        return DBSCAN(**params)

    raise ValueError(
        f"Unsupported clustering algorithm '{algorithm}'. "
        f"Supported: {list(CLUSTERING_ALGORITHMS)}"
    )
