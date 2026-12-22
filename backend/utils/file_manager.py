"""Safe dataset file resolution, listing, and filename sanitization."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

from ai_modules.data_science.data_collection.loader import SUPPORTED_EXTENSIONS

SAFE_NAME_PATTERN = re.compile(r"[^A-Za-z0-9._-]+")
ALLOWED_DATASET_CATEGORIES = ("raw", "processed", "sample")


def sanitize_filename(filename: str) -> str:
    """Sanitize an uploaded filename to prevent path traversal or invalid characters."""
    if not filename or "\x00" in filename:
        raise ValueError("Uploaded filename cannot be empty.")
    base = Path(filename).name.strip()
    if not base or base in {".", ".."}:
        raise ValueError("Uploaded filename cannot be empty.")
    cleaned = SAFE_NAME_PATTERN.sub("_", base)
    if not cleaned or cleaned in {".", ".."} or not cleaned.strip("."):
        raise ValueError("Uploaded filename is invalid after sanitization.")
    return cleaned


def parse_dataset_id(dataset_id: str) -> Tuple[Optional[str], str]:
    """Validate and parse a dataset_id into (optional_category, safe_filename)."""
    if (
        not dataset_id
        or "\x00" in dataset_id
        or "/" in dataset_id
        or "\\" in dataset_id
        or ".." in dataset_id
    ):
        raise ValueError(f"Invalid dataset_id '{dataset_id}'.")

    if ":" in dataset_id:
        folder, raw_name = dataset_id.split(":", 1)
        if folder not in ALLOWED_DATASET_CATEGORIES or ":" in raw_name:
            raise ValueError(f"Invalid dataset category '{folder}'.")
        safe_name = sanitize_filename(raw_name)
        if safe_name != raw_name:
            raise ValueError(f"Invalid dataset filename in dataset_id '{dataset_id}'.")
        return folder, safe_name

    safe_name = sanitize_filename(dataset_id)
    if safe_name != dataset_id:
        raise ValueError(f"Invalid dataset_id '{dataset_id}'.")
    return None, safe_name


def resolve_dataset_path(datasets_dir: Path, dataset_id: str) -> Path:
    """Resolve a dataset_id across raw, processed, and sample directories safely."""
    folder, filename = parse_dataset_id(dataset_id)

    # Supports prefixed IDs like 'sample:customer_churn_sample.csv' or direct filenames
    if folder is not None:
        candidate = (datasets_dir / folder / filename).resolve()
        expected_root = (datasets_dir / folder).resolve()
        if expected_root not in candidate.parents:
            raise ValueError("Invalid dataset path.")
        if candidate.exists() and candidate.is_file():
            return candidate
        raise FileNotFoundError(f"Dataset '{dataset_id}' not found.")

    for candidate_folder in ALLOWED_DATASET_CATEGORIES:
        candidate = (datasets_dir / candidate_folder / filename).resolve()
        if candidate.exists() and candidate.is_file():
            return candidate

    raise FileNotFoundError(f"Dataset '{dataset_id}' not found.")


def list_available_datasets(datasets_dir: Path) -> List[Dict[str, Any]]:
    """List all supported CSV/Excel datasets across sample, raw, and processed directories."""
    items: List[Dict[str, Any]] = []
    for folder in ("raw", "processed", "sample"):
        target_dir = datasets_dir / folder
        if not target_dir.exists():
            continue
        for file_path in sorted(target_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not file_path.is_file():
                continue
            if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            stat = file_path.stat()
            items.append(
                {
                    "dataset_id": f"{folder}:{file_path.name}",
                    "filename": file_path.name,
                    "category": folder,
                    "size_bytes": int(stat.st_size),
                    "extension": file_path.suffix.lower(),
                }
            )
    return items
