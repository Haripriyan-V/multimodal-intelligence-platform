"""Dataset ingestion, listing, preview, and deletion service."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from fastapi import HTTPException, UploadFile

from ai_modules.data_science.data_collection.loader import (
    SUPPORTED_EXTENSIONS,
    get_dataset_metadata,
    load_dataset,
    load_dataset_with_metadata,
)
from backend.config.settings import Settings
from backend.database.metadata_store import get_metadata_store
from backend.utils.file_manager import (
    list_available_datasets,
    resolve_dataset_path,
    sanitize_filename,
)


class DatasetService:
    """Manage dataset uploads, previews, and local storage."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.ensure_directories()
        self.store = get_metadata_store(self.settings)

    async def save_upload(self, file: UploadFile) -> Dict[str, Any]:
        if not file.filename:
            raise ValueError("Uploaded file must include a filename.")

        safe_name = sanitize_filename(file.filename)
        suffix = Path(safe_name).suffix.lower()
        if suffix not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format '{suffix}'. Allowed formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            )

        content = await file.read()
        if not content:
            raise ValueError("Uploaded file is empty.")

        max_bytes = self.settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds upload size limit of {self.settings.max_upload_size_mb} MB.",
            )

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        target_name = f"{Path(safe_name).stem}_{timestamp}{suffix}"
        target_path = self.settings.datasets_dir / "raw" / target_name
        target_path.write_bytes(content)

        try:
            _, metadata = load_dataset_with_metadata(target_path, preview_rows=10)
        except Exception:
            target_path.unlink(missing_ok=True)
            raise

        dataset_id = f"raw:{target_name}"
        record = {
            "dataset_id": dataset_id,
            "filename": target_name,
            "original_filename": safe_name,
            "category": "raw",
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "rows": metadata["rows"],
            "columns": metadata["columns"],
        }
        self.store.save_dataset_record(dataset_id, record)

        return {
            "dataset_id": dataset_id,
            "filename": target_name,
            "category": "raw",
            **metadata,
        }

    def list_datasets(self) -> Dict[str, Any]:
        datasets = list_available_datasets(self.settings.datasets_dir)
        return {"count": len(datasets), "datasets": datasets}

    def preview_dataset(self, dataset_id: str, max_rows: int = 20) -> Dict[str, Any]:
        path = resolve_dataset_path(self.settings.datasets_dir, dataset_id)
        df = load_dataset(path)
        meta = get_dataset_metadata(df, source_name=path.name, preview_rows=max_rows)
        return {"dataset_id": dataset_id, **meta}

    def get_dataset_file_path(self, dataset_id: str) -> Path:
        return resolve_dataset_path(self.settings.datasets_dir, dataset_id)

    def delete_dataset(self, dataset_id: str) -> Dict[str, Any]:
        if dataset_id.startswith("sample:"):
            raise ValueError("Built-in sample datasets cannot be deleted.")
        path = resolve_dataset_path(self.settings.datasets_dir, dataset_id)
        if path.parent.name == "sample":
            raise ValueError("Built-in sample datasets cannot be deleted.")
        path.unlink()
        self.store.delete_dataset_record(dataset_id)
        return {"deleted": True, "dataset_id": dataset_id}
