"""Base interfaces, dataclasses, exceptions, and key validation for dataset storage."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.utils.file_manager import sanitize_filename

WRITABLE_CATEGORIES = ("raw", "processed")


class DatasetStorageError(RuntimeError):
    """Raised when cloud or local dataset storage operations fail."""


@dataclass(frozen=True)
class StoredDatasetArtifact:
    """Metadata returned after persisting a dataset artifact."""

    dataset_id: str
    filename: str
    category: str
    size_bytes: int
    extension: str
    storage_backend: str
    local_path: Path
    s3_key: Optional[str] = None
    etag: Optional[str] = None


def validate_writable_category(category: str) -> str:
    """Ensure uploaded/generated datasets target only raw or processed categories."""
    norm = (category or "").strip().lower()
    if norm not in WRITABLE_CATEGORIES:
        raise ValueError(
            f"Invalid target dataset category '{category}'. Allowed: {', '.join(WRITABLE_CATEGORIES)}."
        )
    return norm


def build_dataset_s3_key(category: str, filename: str) -> str:
    """Construct a safe, deterministic S3 object key inside datasets/ prefix."""
    valid_category = validate_writable_category(category)
    safe_name = sanitize_filename(filename)
    if safe_name != filename:
        raise ValueError(f"Unsafe dataset filename '{filename}' for S3 key.")
    return f"datasets/{valid_category}/{safe_name}"


def validate_trusted_s3_key(s3_key: str, expected_category: str, expected_filename: str) -> str:
    """Validate an S3 key read from metadata before issuing S3 requests."""
    expected_key = build_dataset_s3_key(expected_category, expected_filename)
    if not s3_key or s3_key != expected_key or ".." in s3_key or "\\" in s3_key:
        raise ValueError("Invalid or untrusted S3 object key reference.")
    return s3_key


class DatasetStorageBackend(ABC):
    """Abstract dataset storage interface supporting local disk and AWS S3."""

    backend_name: str = "base"

    @abstractmethod
    def save_bytes(self, category: str, filename: str, content: bytes) -> StoredDatasetArtifact:
        """Persist raw bytes for a dataset and return stored artifact metadata + local path."""

    @abstractmethod
    def ensure_local_path(
        self, dataset_id: str, record: Optional[Dict[str, Any]] = None
    ) -> Path:
        """Return a readable local Path for the dataset, downloading from S3 cache if needed."""

    @abstractmethod
    def exists(self, dataset_id: str, record: Optional[Dict[str, Any]] = None) -> bool:
        """Check whether the dataset exists in the backing store."""

    @abstractmethod
    def delete(self, dataset_id: str, record: Optional[Dict[str, Any]] = None) -> None:
        """Delete a stored dataset (blocking built-in sample datasets)."""

    @abstractmethod
    def list_datasets(self, store: Any) -> List[Dict[str, Any]]:
        """List available datasets combining built-in samples and stored metadata/artifacts."""
