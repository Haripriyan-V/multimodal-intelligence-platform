"""Statistical summaries, correlation analysis, and outlier profiling."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype

from ai_modules.data_science.data_cleaning.cleaner import detect_missing_values
from ai_modules.data_science.data_collection.loader import dataframe_to_records, validate_dataframe


def _safe_float(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    val = float(value)
    if np.isnan(val) or np.isinf(val):
        return None
    return round(val, 6)


def compute_statistical_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute numeric and categorical statistical summaries for a DataFrame."""
    validate_dataframe(df)
    numeric_summary: Dict[str, Dict[str, Any]] = {}
    categorical_summary: Dict[str, Dict[str, Any]] = {}

    for col in df.columns:
        col_name = str(col)
        series = df[col]
        missing_count = int(series.isna().sum())

        if is_numeric_dtype(series) and not is_bool_dtype(series):
            clean = series.dropna().astype(float)
            if clean.empty:
                numeric_summary[col_name] = {
                    "count": 0,
                    "missing_count": missing_count,
                    "mean": None,
                    "std": None,
                    "min": None,
                    "q25": None,
                    "median": None,
                    "q75": None,
                    "max": None,
                    "skewness": None,
                }
            else:
                numeric_summary[col_name] = {
                    "count": int(clean.count()),
                    "missing_count": missing_count,
                    "mean": _safe_float(clean.mean()),
                    "std": _safe_float(clean.std(ddof=1)) if len(clean) > 1 else 0.0,
                    "min": _safe_float(clean.min()),
                    "q25": _safe_float(clean.quantile(0.25)),
                    "median": _safe_float(clean.median()),
                    "q75": _safe_float(clean.quantile(0.75)),
                    "max": _safe_float(clean.max()),
                    "skewness": _safe_float(clean.skew()) if len(clean) > 2 else 0.0,
                }
        else:
            clean = series.dropna().astype(str)
            value_counts = clean.value_counts().head(10)
            top_value = str(value_counts.index[0]) if not value_counts.empty else None
            top_freq = int(value_counts.iloc[0]) if not value_counts.empty else 0
            categorical_summary[col_name] = {
                "count": int(clean.count()),
                "missing_count": missing_count,
                "unique": int(clean.nunique()),
                "top": top_value,
                "top_frequency": top_freq,
                "top_values": [
                    {"value": str(k), "count": int(v)} for k, v in value_counts.items()
                ],
            }

    return {
        "numeric": numeric_summary,
        "categorical": categorical_summary,
    }


def compute_correlation_analysis(
    df: pd.DataFrame,
    method: str = "pearson",
    threshold: float = 0.5,
) -> Dict[str, Any]:
    """Compute correlation matrix and highlight strong feature pairs."""
    validate_dataframe(df)
    if method not in {"pearson", "spearman", "kendall"}:
        raise ValueError("Correlation method must be 'pearson', 'spearman', or 'kendall'.")
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be between 0.0 and 1.0.")

    numeric_cols = [
        col for col in df.columns if is_numeric_dtype(df[col]) and not is_bool_dtype(df[col])
    ]
    if len(numeric_cols) < 2:
        return {
            "method": method,
            "columns": [str(c) for c in numeric_cols],
            "matrix": {},
            "strong_correlations": [],
        }

    corr_df = df[numeric_cols].corr(method=method)
    matrix: Dict[str, Dict[str, float | None]] = {}
    strong_correlations: List[Dict[str, Any]] = []

    for i, col_a in enumerate(numeric_cols):
        col_a_str = str(col_a)
        matrix[col_a_str] = {}
        for j, col_b in enumerate(numeric_cols):
            col_b_str = str(col_b)
            val = _safe_float(corr_df.loc[col_a, col_b])
            matrix[col_a_str][col_b_str] = val
            if j > i and val is not None and abs(val) >= threshold:
                strength = "very_strong" if abs(val) >= 0.8 else "strong"
                strong_correlations.append(
                    {
                        "feature_a": col_a_str,
                        "feature_b": col_b_str,
                        "correlation": round(val, 4),
                        "direction": "positive" if val >= 0 else "negative",
                        "strength": strength,
                    }
                )

    strong_correlations.sort(key=lambda item: abs(item["correlation"]), reverse=True)
    return {
        "method": method,
        "columns": [str(c) for c in numeric_cols],
        "matrix": matrix,
        "strong_correlations": strong_correlations,
    }


def detect_outliers_iqr(df: pd.DataFrame, factor: float = 1.5) -> Dict[str, Dict[str, Any]]:
    """Detect numeric outliers per column using the Interquartile Range (IQR) rule."""
    validate_dataframe(df)
    if factor <= 0:
        raise ValueError("IQR factor must be positive.")

    results: Dict[str, Dict[str, Any]] = {}
    for col in df.columns:
        series = df[col]
        if not (is_numeric_dtype(series) and not is_bool_dtype(series)):
            continue
        clean = series.dropna().astype(float)
        if len(clean) < 4:
            continue
        q1 = float(clean.quantile(0.25))
        q3 = float(clean.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - factor * iqr
        upper = q3 + factor * iqr
        outlier_count = int(((clean < lower) | (clean > upper)).sum())
        results[str(col)] = {
            "q1": round(q1, 4),
            "q3": round(q3, 4),
            "iqr": round(iqr, 4),
            "lower_bound": round(lower, 4),
            "upper_bound": round(upper, 4),
            "outlier_count": outlier_count,
            "outlier_percentage": round((outlier_count / len(clean)) * 100.0, 2),
        }
    return results


def generate_analytical_summary(eda_report: Dict[str, Any]) -> Dict[str, Any]:
    """Generate factual, data-driven narrative summaries from an EDA report."""
    overview = eda_report.get("overview", {})
    missing = eda_report.get("missing_values", {})
    stats = eda_report.get("statistical_summary", {})
    corrs = eda_report.get("correlations", {}).get("strong_correlations", [])
    outliers = eda_report.get("outliers", {})

    rows = overview.get("rows", 0)
    cols = overview.get("columns", 0)
    num_cols = overview.get("numeric_columns", [])
    cat_cols = overview.get("categorical_columns", [])
    dup_rows = overview.get("duplicate_rows", 0)
    missing_pct = missing.get("overall_missing_percentage", 0.0)
    cols_missing = missing.get("columns_with_missing", [])

    highlights: List[str] = [
        f"Dataset contains {rows} rows and {cols} columns ({len(num_cols)} numeric, {len(cat_cols)} categorical/text)."
    ]

    if missing_pct > 0:
        highlights.append(
            f"Missing data detected: {missing.get('total_missing', 0)} cells ({missing_pct}%) across {', '.join(cols_missing[:5])}."
        )
    else:
        highlights.append("No missing values were detected across any column.")

    if dup_rows > 0:
        highlights.append(f"Found {dup_rows} duplicate row(s) recommended for deduplication.")

    if corrs:
        top = corrs[0]
        highlights.append(
            f"Strongest correlation: '{top['feature_a']}' vs '{top['feature_b']}' (r = {top['correlation']}, {top['direction']})."
        )

    skewed = [
        (col, info["skewness"])
        for col, info in stats.get("numeric", {}).items()
        if info.get("skewness") is not None and abs(info["skewness"]) >= 1.0
    ]
    if skewed:
        skewed.sort(key=lambda x: abs(x[1]), reverse=True)
        col_s, val_s = skewed[0]
        highlights.append(f"Notable skewness in '{col_s}' (skewness = {val_s}).")

    outlier_cols = [
        (col, info["outlier_count"])
        for col, info in outliers.items()
        if info.get("outlier_count", 0) > 0
    ]
    if outlier_cols:
        outlier_cols.sort(key=lambda x: x[1], reverse=True)
        col_o, cnt_o = outlier_cols[0]
        highlights.append(f"Highest IQR outlier count in '{col_o}' ({cnt_o} outlier value(s)).")

    return {
        "headline": highlights[0],
        "key_findings": highlights,
    }


def run_eda(df: pd.DataFrame, correlation_method: str = "pearson") -> Dict[str, Any]:
    """Run full Exploratory Data Analysis on a validated DataFrame."""
    validate_dataframe(df)
    missing_report = detect_missing_values(df)
    stats = compute_statistical_summary(df)
    correlations = compute_correlation_analysis(df, method=correlation_method)
    outliers = detect_outliers_iqr(df)

    report = {
        "overview": {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            "column_names": [str(c) for c in df.columns],
            "dtypes": {str(c): str(dt) for c, dt in df.dtypes.items()},
            "duplicate_rows": int(df.duplicated().sum()),
            "numeric_columns": list(stats["numeric"].keys()),
            "categorical_columns": list(stats["categorical"].keys()),
        },
        "missing_values": missing_report,
        "statistical_summary": stats,
        "correlations": correlations,
        "outliers": outliers,
        "preview": dataframe_to_records(df, max_rows=10),
    }
    report["analytical_summary"] = generate_analytical_summary(report)
    return report
