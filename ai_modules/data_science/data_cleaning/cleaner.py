"""Missing-value handling, deduplication, and data-type normalization."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import pandas as pd
from pandas.api.types import is_numeric_dtype

VALID_MISSING_STRATEGIES = {
    "auto",
    "drop_rows",
    "drop_columns",
    "mean",
    "median",
    "mode",
    "constant",
}

VALID_TARGET_DTYPES = {"int", "float", "str", "bool", "datetime", "category"}
VALID_OUTLIER_METHODS = {"cap", "remove"}


def detect_missing_values(df: pd.DataFrame) -> Dict[str, Any]:
    """Return a structured report of missing values across all columns."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")
    if df.empty:
        raise ValueError("Cannot inspect missing values on an empty DataFrame.")

    total_cells = int(df.shape[0] * df.shape[1])
    per_column: Dict[str, Dict[str, Any]] = {}
    columns_with_missing: List[str] = []
    total_missing = 0

    for col in df.columns:
        col_name = str(col)
        missing_count = int(df[col].isna().sum())
        total_missing += missing_count
        pct = round((missing_count / len(df)) * 100.0, 2) if len(df) > 0 else 0.0
        per_column[col_name] = {
            "missing_count": missing_count,
            "missing_percentage": pct,
            "dtype": str(df[col].dtype),
        }
        if missing_count > 0:
            columns_with_missing.append(col_name)

    return {
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "total_missing": total_missing,
        "overall_missing_percentage": round((total_missing / total_cells) * 100.0, 2) if total_cells else 0.0,
        "columns_with_missing": columns_with_missing,
        "per_column": per_column,
    }


def _impute_series(series: pd.Series, strategy: str, fill_value: Any = None) -> pd.Series:
    """Impute missing values for a single pandas Series using the specified strategy."""
    if strategy == "auto":
        effective_strategy = "median" if is_numeric_dtype(series) else "mode"
    else:
        effective_strategy = strategy

    if effective_strategy in {"mean", "median"}:
        if not is_numeric_dtype(series):
            raise ValueError(
                f"Strategy '{effective_strategy}' requires numeric dtype, got '{series.dtype}' for column '{series.name}'."
            )
        non_null = series.dropna()
        if non_null.empty:
            raise ValueError(f"Cannot compute {effective_strategy} for all-null column '{series.name}'.")
        value = non_null.mean() if effective_strategy == "mean" else non_null.median()
        return series.fillna(value)

    if effective_strategy == "mode":
        mode_vals = series.mode(dropna=True)
        if mode_vals.empty:
            raise ValueError(f"Cannot compute mode for all-null column '{series.name}'.")
        return series.fillna(mode_vals.iloc[0])

    if effective_strategy == "constant":
        if fill_value is None:
            raise ValueError("fill_value must be provided when using 'constant' strategy.")
        return series.fillna(fill_value)

    raise ValueError(f"Unsupported column imputation strategy: '{effective_strategy}'.")


def handle_missing_values(
    df: pd.DataFrame,
    strategy: str = "auto",
    column_strategies: Optional[Dict[str, str]] = None,
    fill_value: Any = None,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Handle missing values and return (cleaned_df, summary_report)."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")
    if df.empty:
        raise ValueError("Cannot handle missing values on an empty DataFrame.")
    if strategy not in VALID_MISSING_STRATEGIES:
        raise ValueError(
            f"Invalid strategy '{strategy}'. Supported: {sorted(VALID_MISSING_STRATEGIES)}"
        )

    cleaned = df.copy()
    before_missing = int(cleaned.isna().sum().sum())
    actions: List[str] = []

    if column_strategies:
        for col, col_strategy in column_strategies.items():
            if col not in cleaned.columns:
                raise ValueError(f"Column '{col}' specified in column_strategies does not exist.")
            if col_strategy not in VALID_MISSING_STRATEGIES:
                raise ValueError(f"Invalid strategy '{col_strategy}' for column '{col}'.")
            if col_strategy == "drop_rows":
                cleaned = cleaned.dropna(subset=[col])
            elif col_strategy == "drop_columns":
                cleaned = cleaned.drop(columns=[col])
            else:
                cleaned[col] = _impute_series(cleaned[col], col_strategy, fill_value=fill_value)
            actions.append(f"{col}:{col_strategy}")

    remaining_cols = [c for c in cleaned.columns if not column_strategies or c not in column_strategies]
    if strategy == "drop_rows":
        cleaned = cleaned.dropna(subset=remaining_cols)
        actions.append("global:drop_rows")
    elif strategy == "drop_columns":
        cols_to_drop = [c for c in remaining_cols if cleaned[c].isna().any()]
        cleaned = cleaned.drop(columns=cols_to_drop)
        actions.append(f"global:drop_columns({len(cols_to_drop)})")
    else:
        for col in remaining_cols:
            if cleaned[col].isna().any():
                if cleaned[col].isna().all() and strategy == "auto":
                    cleaned = cleaned.drop(columns=[col])
                    actions.append(f"{col}:dropped_all_null")
                else:
                    cleaned[col] = _impute_series(cleaned[col], strategy, fill_value=fill_value)
                    actions.append(f"{col}:{strategy}")

    after_missing = int(cleaned.isna().sum().sum())
    report = {
        "strategy": strategy,
        "missing_before": before_missing,
        "missing_after": after_missing,
        "rows_before": int(df.shape[0]),
        "rows_after": int(cleaned.shape[0]),
        "columns_before": int(df.shape[1]),
        "columns_after": int(cleaned.shape[1]),
        "actions": actions,
    }
    return cleaned.reset_index(drop=True), report


def remove_duplicates(
    df: pd.DataFrame,
    subset: Optional[Sequence[str]] = None,
    keep: str = "first",
) -> Tuple[pd.DataFrame, int]:
    """Remove duplicate rows from a DataFrame and return (deduped_df, removed_count)."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")
    if keep not in {"first", "last"}:
        raise ValueError("keep must be 'first' or 'last'.")
    if subset is not None:
        missing = [c for c in subset if c not in df.columns]
        if missing:
            raise ValueError(f"Subset columns not found: {missing}")

    before = len(df)
    deduped = df.drop_duplicates(subset=list(subset) if subset else None, keep=keep).reset_index(drop=True)
    removed = before - len(deduped)
    return deduped, int(removed)


def convert_dtypes(
    df: pd.DataFrame,
    type_map: Dict[str, str],
) -> Tuple[pd.DataFrame, Dict[str, str]]:
    """Convert specified DataFrame columns to target dtypes safely."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")
    if not type_map:
        return df.copy(), {}

    converted = df.copy()
    applied: Dict[str, str] = {}

    for col, target_type in type_map.items():
        if col not in converted.columns:
            raise ValueError(f"Column '{col}' not found in DataFrame.")
        normalized = target_type.strip().lower()
        if normalized not in VALID_TARGET_DTYPES:
            raise ValueError(
                f"Unsupported target dtype '{target_type}' for column '{col}'. "
                f"Supported: {sorted(VALID_TARGET_DTYPES)}"
            )

        if normalized == "int":
            numeric = pd.to_numeric(converted[col], errors="raise")
            if numeric.isna().any():
                raise ValueError(f"Cannot cast column '{col}' with missing values to int.")
            converted[col] = numeric.astype(int)
        elif normalized == "float":
            converted[col] = pd.to_numeric(converted[col], errors="raise").astype(float)
        elif normalized == "str":
            converted[col] = converted[col].astype(str)
        elif normalized == "bool":
            truthy = {"true", "1", "yes", "y", "t"}
            falsy = {"false", "0", "no", "n", "f"}

            def _parse_bool(val: Any) -> bool:
                if isinstance(val, bool):
                    return val
                if isinstance(val, (int, float)) and val in (0, 1):
                    return bool(val)
                s = str(val).strip().lower()
                if s in truthy:
                    return True
                if s in falsy:
                    return False
                raise ValueError(f"Cannot parse '{val}' as boolean in column '{col}'.")

            converted[col] = converted[col].map(_parse_bool).astype(bool)
        elif normalized == "datetime":
            converted[col] = pd.to_datetime(converted[col], errors="raise")
        elif normalized == "category":
            converted[col] = converted[col].astype("category")

        applied[col] = str(converted[col].dtype)

    return converted, applied


def handle_outliers_iqr(
    df: pd.DataFrame,
    columns: Optional[Sequence[str]] = None,
    method: str = "cap",
    factor: float = 1.5,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Cap (winsorize) or remove numeric IQR outliers and return (df, report)."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")
    if df.empty:
        raise ValueError("Cannot handle outliers on an empty DataFrame.")
    if method not in VALID_OUTLIER_METHODS:
        raise ValueError(f"Unsupported outlier method '{method}'. Supported: {sorted(VALID_OUTLIER_METHODS)}")
    if factor <= 0:
        raise ValueError("IQR factor must be positive.")

    working = df.copy()
    target_cols = (
        [c for c in columns if c in working.columns]
        if columns is not None
        else [str(c) for c in working.columns if is_numeric_dtype(working[c]) and working[c].dtype != bool]
    )

    affected: Dict[str, int] = {}
    keep_mask = pd.Series(True, index=working.index)

    for col in target_cols:
        series = working[col]
        if not is_numeric_dtype(series) or series.dtype == bool:
            continue
        clean = series.dropna().astype(float)
        if len(clean) < 4:
            continue
        q1 = float(clean.quantile(0.25))
        q3 = float(clean.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - factor * iqr
        upper = q3 + factor * iqr
        outlier_mask = (series < lower) | (series > upper)
        count = int(outlier_mask.sum())
        if count > 0:
            affected[col] = count
            if method == "cap":
                working[col] = series.clip(lower=lower, upper=upper)
            else:
                keep_mask &= ~outlier_mask.fillna(False)

    if method == "remove":
        working = working.loc[keep_mask].reset_index(drop=True)

    return working, {
        "method": method,
        "factor": factor,
        "affected_columns": affected,
        "rows_before": int(df.shape[0]),
        "rows_after": int(working.shape[0]),
    }


def clean_dataset(
    df: pd.DataFrame,
    drop_duplicates: bool = True,
    missing_strategy: str = "auto",
    type_map: Optional[Dict[str, str]] = None,
    outlier_strategy: Optional[str] = None,
    fill_value: Any = None,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Run an end-to-end cleaning pipeline (type conversion, deduplication, imputation, optional outliers)."""
    working = df.copy()
    conversion_report: Dict[str, str] = {}
    if type_map:
        working, conversion_report = convert_dtypes(working, type_map)

    duplicates_removed = 0
    if drop_duplicates:
        working, duplicates_removed = remove_duplicates(working)

    working, missing_report = handle_missing_values(
        working, strategy=missing_strategy, fill_value=fill_value
    )

    outlier_report: Optional[Dict[str, Any]] = None
    if outlier_strategy:
        working, outlier_report = handle_outliers_iqr(working, method=outlier_strategy)

    report = {
        "rows_before": int(df.shape[0]),
        "rows_after": int(working.shape[0]),
        "columns_before": int(df.shape[1]),
        "columns_after": int(working.shape[1]),
        "duplicates_removed": duplicates_removed,
        "type_conversions": conversion_report,
        "missing_handling": missing_report,
        "outlier_handling": outlier_report,
    }
    return working, report
