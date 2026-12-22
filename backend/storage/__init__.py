"""Dataset storage abstraction factory and shared dataset path helper."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from backend.config.settings import Settings
from backend.database.metadata_store import get_metadata_store
from backend.storage.base import (
    DatasetStorageBackend,
    DatasetStorageError,
    StoredDatasetArtifact,
)
from backend.storage.local_storage import LocalDatasetStorage
from backend.storage.s3_storage import S3DatasetStorage


def get_dataset_storage(settings: Settings) -> DatasetStorageBackend:
    """Return configured dataset storage backend ('local' default or 's3')."""
    settings.validate_dataset_storage()
    if settings.dataset_storage_backend == "s3":
        return S3DatasetStorage(settings)
    return LocalDatasetStorage(settings)


def resolve_dataset_local_path(
    settings: Settings,
    dataset_id: str,
    store: Optional[object] = None,
) -> Path:
    """Resolve a dataset_id into a readable local filesystem Path (downloading S3 cache if needed)."""
    resolved_store = store or get_metadata_store(settings)
    record = resolved_store.get_dataset_record(dataset_id) if resolved_store else None
    storage = get_dataset_storage(settings)
    return storage.ensure_local_path(dataset_id, record=record)


__all__ = [
    "DatasetStorageBackend",
    "DatasetStorageError",
    "StoredDatasetArtifact",
    "LocalDatasetStorage",
    "S3DatasetStorage",
    "get_dataset_storage",
    "resolve_dataset_local_path",
]
