"""Structured chart payloads for the UI and Matplotlib image rendering."""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from pandas.api.types import is_bool_dtype, is_numeric_dtype  # noqa: E402

from ai_modules.data_science.exploratory_data_analysis.eda import compute_correlation_analysis


def build_histogram_data(df: pd.DataFrame, column: str, bins: int = 12) -> Dict[str, Any]:
    """Compute binned histogram counts for a numeric column."""
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found.")
    series = df[column].dropna()
    if series.empty or not (is_numeric_dtype(series) and not is_bool_dtype(series)):
        raise ValueError(f"Column '{column}' must be non-empty numeric for histogram generation.")

    counts, edges = np.histogram(series.astype(float).to_numpy(), bins=max(2, min(bins, 30)))
    items = []
    for idx, count in enumerate(counts):
        low = round(float(edges[idx]), 2)
        high = round(float(edges[idx + 1]), 2)
        items.append({"range": f"{low} - {high}", "low": low, "high": high, "count": int(count)})

    return {
        "column": column,
        "chart_type": "histogram",
        "bins": items,
    }


def build_categorical_bar_data(df: pd.DataFrame, column: str, top_n: int = 10) -> Dict[str, Any]:
    """Compute top-N value counts for a categorical or discrete column."""
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found.")
    vc = df[column].dropna().astype(str).value_counts().head(top_n)
    return {
        "column": column,
        "chart_type": "bar",
        "categories": [{"label": str(k), "count": int(v)} for k, v in vc.items()],
    }


def build_scatter_data(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: Optional[str] = None,
    max_points: int = 300,
) -> Dict[str, Any]:
    """Return sampled scatter points for two numeric columns."""
    for col in (x_col, y_col):
        if col not in df.columns:
            raise ValueError(f"Column '{col}' not found.")
        if not (is_numeric_dtype(df[col]) and not is_bool_dtype(df[col])):
            raise ValueError(f"Column '{col}' must be numeric for scatter plots.")

    cols = [x_col, y_col] + ([color_col] if color_col and color_col in df.columns else [])
    subset = df[cols].dropna()
    if len(subset) > max_points:
        subset = subset.sample(n=max_points, random_state=42)

    points: List[Dict[str, Any]] = []
    for _, row in subset.iterrows():
        pt: Dict[str, Any] = {"x": float(row[x_col]), "y": float(row[y_col])}
        if color_col and color_col in subset.columns:
            pt["group"] = str(row[color_col])
        points.append(pt)

    return {
        "x_column": x_col,
        "y_column": y_col,
        "color_column": color_col,
        "chart_type": "scatter",
        "points": points,
    }


def build_eda_chart_bundle(
    df: pd.DataFrame,
    max_numeric: int = 4,
    max_categorical: int = 3,
) -> Dict[str, Any]:
    """Build structured chart payloads automatically from dataset columns."""
    numeric_cols = [
        str(c) for c in df.columns if is_numeric_dtype(df[c]) and not is_bool_dtype(df[c])
    ]
    categorical_cols = [
        str(c) for c in df.columns if c not in numeric_cols and df[c].nunique(dropna=True) <= 25
    ]

    histograms = []
    for col in numeric_cols[:max_numeric]:
        if df[col].dropna().nunique() > 1:
            histograms.append(build_histogram_data(df, col))

    bar_charts = []
    for col in categorical_cols[:max_categorical]:
        bar_charts.append(build_categorical_bar_data(df, col))

    correlation_heatmap = compute_correlation_analysis(df)

    scatter = None
    if len(numeric_cols) >= 2:
        color_col = categorical_cols[0] if categorical_cols else None
        scatter = build_scatter_data(df, numeric_cols[0], numeric_cols[1], color_col=color_col)

    return {
        "histograms": histograms,
        "bar_charts": bar_charts,
        "correlation_heatmap": correlation_heatmap,
        "scatter_sample": scatter,
    }


def render_matplotlib_chart(
    df: pd.DataFrame,
    chart_type: str,
    column: Optional[str] = None,
    y_column: Optional[str] = None,
    output_path: Optional[Union[str, Path]] = None,
) -> str:
    """Render a Matplotlib chart to base64 PNG (and optionally save to disk)."""
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=110)
    try:
        if chart_type == "histogram":
            if not column or column not in df.columns:
                raise ValueError("A valid numeric 'column' is required for histogram.")
            data = df[column].dropna().astype(float)
            ax.hist(data, bins=15, color="#2563eb", edgecolor="white", alpha=0.85)
            ax.set_title(f"Distribution of {column}")
            ax.set_xlabel(column)
            ax.set_ylabel("Frequency")
        elif chart_type == "bar":
            if not column or column not in df.columns:
                raise ValueError("A valid 'column' is required for bar chart.")
            counts = df[column].dropna().astype(str).value_counts().head(10)
            ax.bar(counts.index.tolist(), counts.values.tolist(), color="#0ea5e9")
            ax.set_title(f"Top Categories in {column}")
            ax.set_ylabel("Count")
            ax.tick_params(axis="x", rotation=25)
        elif chart_type == "scatter":
            if not column or not y_column or column not in df.columns or y_column not in df.columns:
                raise ValueError("Valid 'column' and 'y_column' are required for scatter plot.")
            clean = df[[column, y_column]].dropna()
            ax.scatter(clean[column], clean[y_column], alpha=0.7, color="#10b981", edgecolors="none")
            ax.set_title(f"{column} vs {y_column}")
            ax.set_xlabel(column)
            ax.set_ylabel(y_column)
        elif chart_type == "correlation_heatmap":
            numeric_df = df.select_dtypes(include=[np.number])
            if numeric_df.shape[1] < 2:
                raise ValueError("At least two numeric columns are required for a correlation heatmap.")
            corr = numeric_df.corr()
            cax = ax.imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
            fig.colorbar(cax, ax=ax)
            labels = [str(c) for c in corr.columns]
            ax.set_xticks(range(len(labels)))
            ax.set_yticks(range(len(labels)))
            ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=8)
            ax.set_yticklabels(labels, fontsize=8)
            ax.set_title("Correlation Matrix")
        else:
            raise ValueError(f"Unsupported chart_type '{chart_type}'.")

        fig.tight_layout()
        if output_path is not None:
            out = Path(output_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(out, format="png")

        buf = io.BytesIO()
        fig.savefig(buf, format="png")
        buf.seek(0)
        return base64.b64encode(buf.read()).decode("utf-8")
    finally:
        plt.close(fig)
