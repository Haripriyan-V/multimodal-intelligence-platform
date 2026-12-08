"""Supported Scikit-learn regression algorithms."""

from __future__ import annotations

from typing import Any, Dict, Optional

from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge

REGRESSION_ALGORITHMS = (
    "linear_regression",
    "ridge",
    "random_forest",
    "gradient_boosting",
)


def get_regressor(
    algorithm: str = "random_forest",
    random_state: int = 42,
    hyperparams: Optional[Dict[str, Any]] = None,
):
    """Instantiate a Scikit-learn regressor for the given algorithm name."""
    params = dict(hyperparams or {})
    algo = algorithm.strip().lower()

    if algo == "linear_regression":
        return LinearRegression(**params)
    if algo == "ridge":
        params.setdefault("alpha", 1.0)
        params.setdefault("random_state", random_state)
        return Ridge(**params)
    if algo == "random_forest":
        params.setdefault("n_estimators", 100)
        params.setdefault("random_state", random_state)
        return RandomForestRegressor(**params)
    if algo == "gradient_boosting":
        params.setdefault("random_state", random_state)
        return GradientBoostingRegressor(**params)

    raise ValueError(
        f"Unsupported regression algorithm '{algorithm}'. "
        f"Supported: {list(REGRESSION_ALGORITHMS)}"
    )
