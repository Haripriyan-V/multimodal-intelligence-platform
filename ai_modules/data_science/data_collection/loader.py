"""CSV and Excel dataset loading and structural validation utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
import pandas as pd

SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def _to_json_safe(value: Any) -> Any:
    """Convert NumPy/Pandas scalar values into JSON-serializable Python types."""
    if value is None:
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        if np.isnan(value) or np.isinf(value):
            return None
        return float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()
    if pd.isna(value):
        return None
    return value


def dataframe_to_records(df: pd.DataFrame, max_rows: int = 20) -> List[Dict[str, Any]]:
    """Return a JSON-safe list of row dictionaries for previewing a DataFrame."""
    if max_rows <= 0:
        raise ValueError("max_rows must be a positive integer.")
    subset = df.head(max_rows)
    records: List[Dict[str, Any]] = []
    for _, row in subset.iterrows():
        records.append({str(col): _to_json_safe(row[col]) for col in subset.columns})
    return records


def validate_file_path(file_path: Union[str, Path]) -> Path:
    """Validate that a dataset file exists and uses a supported extension."""
    if not file_path:
        raise ValueError("file_path must be a non-empty string or Path.")

    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    if path.stat().st_size == 0:
        raise ValueError(f"Dataset file is empty: {path}")

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format '{suffix}'. Supported formats: {sorted(SUPPORTED_EXTENSIONS)}"
        )
    return path


def validate_dataframe(
    df: pd.DataFrame,
    required_columns: Optional[Sequence[str]] = None,
    min_rows: int = 1,
) -> Dict[str, Any]:
    """Validate DataFrame dimensions, column names, and required fields."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")
    if df.shape[1] == 0:
        raise ValueError("Dataset contains no columns.")
    if df.shape[0] < min_rows:
        raise ValueError(
            f"Dataset contains {df.shape[0]} rows, but at least {min_rows} row(s) are required."
        )

    if required_columns:
        missing_cols = [col for col in required_columns if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")

    duplicate_columns = [str(c) for c in df.columns[df.columns.duplicated()].tolist()]
    if duplicate_columns:
        raise ValueError(f"Dataset contains duplicate column names: {duplicate_columns}")

    return {
        "valid": True,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": [str(col) for col in df.columns],
    }


def load_dataset(
    file_path: Union[str, Path],
    sheet_name: Optional[Union[str, int]] = 0,
    max_rows: Optional[int] = None,
) -> pd.DataFrame:
    """Load a CSV or Excel dataset into a validated pandas DataFrame."""
    path = validate_file_path(file_path)
    suffix = path.suffix.lower()

    if max_rows is not None and max_rows <= 0:
        raise ValueError("max_rows must be positive when provided.")

    if suffix == ".csv":
        last_error: Optional[Exception] = None
        df: Optional[pd.DataFrame] = None
        for encoding in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                df = pd.read_csv(path, encoding=encoding, nrows=max_rows)
                break
            except UnicodeDecodeError as exc:
                last_error = exc
            except Exception as exc:
                raise ValueError(f"Failed to parse CSV file '{path.name}': {exc}") from exc
        if df is None:
            raise ValueError(f"Unable to decode CSV file '{path.name}': {last_error}")
    else:
        try:
            df = pd.read_excel(path, sheet_name=sheet_name, nrows=max_rows)
        except Exception as exc:
            raise ValueError(f"Failed to parse Excel file '{path.name}': {exc}") from exc

    # Normalize column names to stripped strings while preserving uniqueness
    df.columns = [str(col).strip() for col in df.columns]
    validate_dataframe(df)
    return df


def get_dataset_metadata(
    df: pd.DataFrame,
    source_name: str = "",
    preview_rows: int = 10,
) -> Dict[str, Any]:
    """Extract structural metadata and a JSON-safe preview from a DataFrame."""
    validate_dataframe(df)
    dtypes = {str(col): str(dtype) for col, dtype in df.dtypes.items()}
    missing_counts = {str(col): int(df[col].isna().sum()) for col in df.columns}
    return {
        "source_name": source_name,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": [str(col) for col in df.columns],
        "dtypes": dtypes,
        "missing_counts": missing_counts,
        "duplicate_rows": int(df.duplicated().sum()),
        "memory_usage_bytes": int(df.memory_usage(deep=True).sum()),
        "preview": dataframe_to_records(df, max_rows=preview_rows),
    }


def load_dataset_with_metadata(
    file_path: Union[str, Path],
    sheet_name: Optional[Union[str, int]] = 0,
    preview_rows: int = 10,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Load a dataset and return both the DataFrame and its metadata summary."""
    path = Path(file_path)
    df = load_dataset(path, sheet_name=sheet_name)
    metadata = get_dataset_metadata(df, source_name=path.name, preview_rows=preview_rows)
    return df, metadata
