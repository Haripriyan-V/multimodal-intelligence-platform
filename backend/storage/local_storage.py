"""Local filesystem dataset storage backend preserving existing dev workflow."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import tempfile
from typing import Any, Dict, List, Optional

from ai_modules.data_science.data_collection.loader import SUPPORTED_EXTENSIONS
from backend.config.settings import Settings
from backend.storage.base import (
    DatasetStorageBackend,
    DatasetStorageError,
    StoredDatasetArtifact,
    validate_writable_category,
)
from backend.utils.file_manager import (
    list_available_datasets,
    parse_dataset_id,
    resolve_dataset_path,
    sanitize_filename,
)

logger = logging.getLogger("multimodal_platform.storage.local")


class LocalDatasetStorage(DatasetStorageBackend):
    """Store and serve datasets directly from local datasets/{raw,processed,sample}."""

    backend_name = "local"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.ensure_directories()

    def save_bytes(self, category: str, filename: str, content: bytes) -> StoredDatasetArtifact:
        if not content:
            raise ValueError("Dataset content cannot be empty.")
        valid_category = validate_writable_category(category)
        safe_name = sanitize_filename(filename)
        if safe_name != filename:
            raise ValueError(f"Unsafe dataset filename '{filename}'.")

        target_dir = (self.settings.datasets_dir / valid_category).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = (target_dir / safe_name).resolve()
        if target_dir not in target_path.parents:
            raise ValueError("Invalid target dataset path.")

        tmp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=target_dir, prefix=".tmp_", suffix=target_path.suffix, delete=False
            ) as tmp:
                tmp.write(content)
                tmp.flush()
                tmp_path = Path(tmp.name)
            os.replace(tmp_path, target_path)
            tmp_path = None
        except OSError as exc:
            logger.error("Failed to write local dataset '%s:%s': %s", valid_category, safe_name, exc)
            raise DatasetStorageError("Failed to save dataset to local storage.") from exc
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

        return StoredDatasetArtifact(
            dataset_id=f"{valid_category}:{safe_name}",
            filename=safe_name,
            category=valid_category,
            size_bytes=len(content),
            extension=target_path.suffix.lower(),
            storage_backend=self.backend_name,
            local_path=target_path,
        )

    def ensure_local_path(
        self, dataset_id: str, record: Optional[Dict[str, Any]] = None
    ) -> Path:
        return resolve_dataset_path(self.settings.datasets_dir, dataset_id)

    def exists(self, dataset_id: str, record: Optional[Dict[str, Any]] = None) -> bool:
        try:
            self.ensure_local_path(dataset_id, record=record)
            return True
        except FileNotFoundError:
            return False

    def delete(self, dataset_id: str, record: Optional[Dict[str, Any]] = None) -> None:
        folder, _ = parse_dataset_id(dataset_id)
        if folder == "sample":
            raise ValueError("Built-in sample datasets cannot be deleted.")
        path = resolve_dataset_path(self.settings.datasets_dir, dataset_id)
        if path.parent.name == "sample":
            raise ValueError("Built-in sample datasets cannot be deleted.")
        try:
            path.unlink()
        except OSError as exc:
            logger.error("Failed to delete local dataset '%s': %s", dataset_id, exc)
            raise DatasetStorageError("Failed to delete dataset from local storage.") from exc

    def list_datasets(self, store: Any) -> List[Dict[str, Any]]:
        disk_items = list_available_datasets(self.settings.datasets_dir)
        by_id: Dict[str, Dict[str, Any]] = {item["dataset_id"]: item for item in disk_items}

        # Enrich or order using existing metadata records when present without hiding disk files
        if store is not None and hasattr(store, "list_dataset_records"):
            for rec in store.list_dataset_records():
                ds_id = rec.get("dataset_id")
                if not ds_id or ds_id in by_id:
                    continue
                try:
                    resolved = resolve_dataset_path(self.settings.datasets_dir, ds_id)
                except (FileNotFoundError, ValueError):
                    continue
                if resolved.suffix.lower() in SUPPORTED_EXTENSIONS:
                    stat = resolved.stat()
                    by_id[ds_id] = {
                        "dataset_id": ds_id,
                        "filename": resolved.name,
                        "category": rec.get("category", resolved.parent.name),
                        "size_bytes": int(stat.st_size),
                        "extension": resolved.suffix.lower(),
                    }

        return list(by_id.values())
