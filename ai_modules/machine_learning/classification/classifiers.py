"""Supported Scikit-learn classification algorithms."""

from __future__ import annotations

from typing import Any, Dict, Optional

from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier

CLASSIFICATION_ALGORITHMS = (
    "logistic_regression",
    "random_forest",
    "gradient_boosting",
    "decision_tree",
)


def get_classifier(
    algorithm: str = "random_forest",
    random_state: int = 42,
    hyperparams: Optional[Dict[str, Any]] = None,
):
    """Instantiate a Scikit-learn classifier for the given algorithm name."""
    params = dict(hyperparams or {})
    algo = algorithm.strip().lower()

    if algo == "logistic_regression":
        params.setdefault("max_iter", 1000)
        params.setdefault("random_state", random_state)
        return LogisticRegression(**params)
    if algo == "random_forest":
        params.setdefault("n_estimators", 100)
        params.setdefault("random_state", random_state)
        return RandomForestClassifier(**params)
    if algo == "gradient_boosting":
        params.setdefault("random_state", random_state)
        return GradientBoostingClassifier(**params)
    if algo == "decision_tree":
        params.setdefault("random_state", random_state)
        return DecisionTreeClassifier(**params)

    raise ValueError(
        f"Unsupported classification algorithm '{algorithm}'. "
        f"Supported: {list(CLASSIFICATION_ALGORITHMS)}"
    )
