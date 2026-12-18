"""Feature type inference, datetime expansion, and Scikit-learn preprocessing."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_datetime64_any_dtype, is_numeric_dtype
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, OrdinalEncoder, StandardScaler

from ai_modules.data_science.data_collection.loader import validate_dataframe


def infer_feature_types(
    df: pd.DataFrame,
    target_column: Optional[str] = None,
) -> Dict[str, List[str]]:
    """Classify DataFrame feature columns into numeric, categorical, datetime, and ignored."""
    validate_dataframe(df)
    numeric: List[str] = []
    categorical: List[str] = []
    datetime_cols: List[str] = []
    high_cardinality_text: List[str] = []

    for col in df.columns:
        col_name = str(col)
        if target_column and col_name == target_column:
            continue
        series = df[col]
        if is_datetime64_any_dtype(series):
            datetime_cols.append(col_name)
        elif is_numeric_dtype(series) and not is_bool_dtype(series):
            numeric.append(col_name)
        else:
            nunique = int(series.nunique(dropna=True))
            non_null_len = max(int(series.notna().sum()), 1)
            # Treat high-cardinality identifiers / free-text columns separately so IDs do not leak into features
            if (non_null_len >= 15 and nunique / non_null_len >= 0.9) or (
                nunique > 50 and non_null_len > 60 and nunique / non_null_len > 0.75
            ):
                high_cardinality_text.append(col_name)
            else:
                categorical.append(col_name)

    return {
        "numeric": numeric,
        "categorical": categorical,
        "datetime": datetime_cols,
        "high_cardinality": high_cardinality_text,
    }


def extract_datetime_features(
    df: pd.DataFrame,
    columns: Optional[Sequence[str]] = None,
    drop_original: bool = True,
) -> Tuple[pd.DataFrame, List[str]]:
    """Extract year, month, day, and day-of-week features from datetime columns."""
    working = df.copy()
    target_cols = list(columns) if columns is not None else [
        str(c) for c in working.columns if is_datetime64_any_dtype(working[c])
    ]
    created_cols: List[str] = []

    for col in target_cols:
        if col not in working.columns:
            raise ValueError(f"Datetime column '{col}' not found.")
        dt_series = pd.to_datetime(working[col], errors="coerce")
        if dt_series.notna().sum() == 0:
            continue
        for suffix, values in (
            ("year", dt_series.dt.year),
            ("month", dt_series.dt.month),
            ("day", dt_series.dt.day),
            ("dayofweek", dt_series.dt.dayofweek),
        ):
            new_col = f"{col}_{suffix}"
            working[new_col] = values.fillna(0).astype(int)
            created_cols.append(new_col)
        if drop_original:
            working = working.drop(columns=[col])

    return working, created_cols


def build_preprocessing_pipeline(
    numeric_features: Sequence[str],
    categorical_features: Sequence[str],
    scaling: str = "standard",
    encoding: str = "onehot",
    impute: bool = True,
) -> ColumnTransformer:
    """Build an unfitted Scikit-learn ColumnTransformer for leakage-free ML pipelines."""
    if not numeric_features and not categorical_features:
        raise ValueError("At least one numeric or categorical feature is required.")

    if scaling not in {"standard", "minmax", "none"}:
        raise ValueError("scaling must be 'standard', 'minmax', or 'none'.")
    if encoding not in {"onehot", "ordinal"}:
        raise ValueError("encoding must be 'onehot' or 'ordinal'.")

    transformers = []

    if numeric_features:
        num_steps = []
        if impute:
            num_steps.append(("imputer", SimpleImputer(strategy="median")))
        if scaling == "standard":
            num_steps.append(("scaler", StandardScaler()))
        elif scaling == "minmax":
            num_steps.append(("scaler", MinMaxScaler()))
        if not num_steps:
            num_steps.append(("imputer", SimpleImputer(strategy="median")))
        transformers.append(("num", Pipeline(steps=num_steps), list(numeric_features)))

    if categorical_features:
        cat_steps = []
        if impute:
            cat_steps.append(("imputer", SimpleImputer(strategy="most_frequent")))
        if encoding == "onehot":
            cat_steps.append(
                ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False))
            )
        else:
            cat_steps.append(
                (
                    "encoder",
                    OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1),
                )
            )
        transformers.append(("cat", Pipeline(steps=cat_steps), list(categorical_features)))

    return ColumnTransformer(transformers=transformers, remainder="drop")


def engineer_features(
    df: pd.DataFrame,
    target_column: Optional[str] = None,
    scaling: str = "standard",
    encoding: str = "onehot",
    extract_dates: bool = True,
) -> Tuple[pd.DataFrame, List[str], ColumnTransformer, Dict[str, Any]]:
    """Apply feature engineering transformations and return transformed DataFrame + metadata."""
    validate_dataframe(df)
    working = df.copy()
    created_date_features: List[str] = []

    if extract_dates:
        working, created_date_features = extract_datetime_features(working, drop_original=True)

    feature_types = infer_feature_types(working, target_column=target_column)
    num_cols = feature_types["numeric"]
    cat_cols = feature_types["categorical"]

    preprocessor = build_preprocessing_pipeline(
        numeric_features=num_cols,
        categorical_features=cat_cols,
        scaling=scaling,
        encoding=encoding,
    )

    feature_df = working[num_cols + cat_cols]
    transformed_array = preprocessor.fit_transform(feature_df)

    try:
        feature_names = [str(n) for n in preprocessor.get_feature_names_out()]
    except Exception:
        feature_names = [f"feature_{i}" for i in range(transformed_array.shape[1])]

    transformed_df = pd.DataFrame(transformed_array, columns=feature_names, index=working.index)
    if target_column and target_column in working.columns:
        transformed_df[target_column] = working[target_column].values

    summary = {
        "input_rows": int(df.shape[0]),
        "input_columns": int(df.shape[1]),
        "numeric_features": num_cols,
        "categorical_features": cat_cols,
        "ignored_high_cardinality": feature_types["high_cardinality"],
        "created_date_features": created_date_features,
        "engineered_feature_count": len(feature_names),
        "scaling": scaling,
        "encoding": encoding,
    }
    return transformed_df, feature_names, preprocessor, summary


def transform_numeric_columns(
    df: pd.DataFrame,
    columns: Sequence[str],
    method: str = "log1p",
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Apply deterministic numeric data transformations (log1p, sqrt, square, bin_quantile)."""
    validate_dataframe(df)
    valid_methods = {"log1p", "sqrt", "square", "bin_quantile"}
    if method not in valid_methods:
        raise ValueError(f"Unsupported transform method '{method}'. Supported: {sorted(valid_methods)}")

    working = df.copy()
    transformed_cols: List[str] = []

    for col in columns:
        if col not in working.columns:
            raise ValueError(f"Column '{col}' not found in DataFrame.")
        series = pd.to_numeric(working[col], errors="raise").astype(float)
        if method == "log1p":
            if (series < -1.0).any():
                raise ValueError(f"Column '{col}' has values < -1; cannot apply log1p.")
            out_col = f"{col}_log1p"
            working[out_col] = np.log1p(series)
        elif method == "sqrt":
            if (series < 0.0).any():
                raise ValueError(f"Column '{col}' has negative values; cannot apply sqrt.")
            out_col = f"{col}_sqrt"
            working[out_col] = np.sqrt(series)
        elif method == "square":
            out_col = f"{col}_sq"
            working[out_col] = np.square(series)
        else:
            out_col = f"{col}_qbin"
            working[out_col] = pd.qcut(series, q=min(4, max(2, series.nunique())), labels=False, duplicates="drop")
        transformed_cols.append(out_col)

    return working, {"method": method, "created_columns": transformed_cols}
