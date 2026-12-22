"""Dataset ingestion, listing, preview, and deletion service."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from pathlib import Path
import tempfile
from typing import Any, Dict, Optional

from fastapi import HTTPException, UploadFile

from ai_modules.data_science.data_collection.loader import (
    SUPPORTED_EXTENSIONS,
    get_dataset_metadata,
    load_dataset,
    load_dataset_with_metadata,
)
from backend.config.settings import Settings
from backend.database.metadata_store import get_metadata_store
from backend.storage import get_dataset_storage
from backend.utils.file_manager import parse_dataset_id, sanitize_filename

logger = logging.getLogger("multimodal_platform.services.datasets")


class DatasetService:
    """Manage dataset uploads, previews, downloads, and deletions across local or S3 storage."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.ensure_directories()
        self.store = get_metadata_store(self.settings)
        self.storage = get_dataset_storage(self.settings)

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

        # Validate uploaded tabular payload before persisting to local disk or S3
        tmp_path: Optional[Path] = None
        stage_dir = self.settings.datasets_dir / "raw"
        stage_dir.mkdir(parents=True, exist_ok=True)
        try:
            with tempfile.NamedTemporaryFile(
                dir=stage_dir, prefix=".validate_", suffix=suffix, delete=False
            ) as tmp:
                tmp.write(content)
                tmp.flush()
                tmp_path = Path(tmp.name)
            _, metadata = load_dataset_with_metadata(tmp_path, preview_rows=10)
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

        artifact = self.storage.save_bytes("raw", target_name, content)
        dataset_id = artifact.dataset_id
        record: Dict[str, Any] = {
            "dataset_id": dataset_id,
            "filename": artifact.filename,
            "original_filename": safe_name,
            "category": artifact.category,
            "size_bytes": artifact.size_bytes,
            "extension": artifact.extension,
            "storage_backend": artifact.storage_backend,
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "rows": metadata["rows"],
            "columns": metadata["columns"],
        }
        if artifact.s3_key:
            record["s3_key"] = artifact.s3_key
        if artifact.etag:
            record["etag"] = artifact.etag

        try:
            self.store.save_dataset_record(dataset_id, record)
        except Exception:
            try:
                self.storage.delete(dataset_id, record=record)
            except Exception as cleanup_exc:
                logger.warning("Cleanup after metadata failure failed for '%s': %s", dataset_id, cleanup_exc)
            raise

        return {
            "dataset_id": dataset_id,
            "filename": artifact.filename,
            "category": artifact.category,
            **metadata,
        }

    def list_datasets(self) -> Dict[str, Any]:
        datasets = self.storage.list_datasets(self.store)
        return {"count": len(datasets), "datasets": datasets}

    def preview_dataset(self, dataset_id: str, max_rows: int = 20) -> Dict[str, Any]:
        record = self.store.get_dataset_record(dataset_id)
        path = self.storage.ensure_local_path(dataset_id, record=record)
        df = load_dataset(path)
        meta = get_dataset_metadata(df, source_name=path.name, preview_rows=max_rows)
        return {"dataset_id": dataset_id, **meta}

    def get_dataset_file_path(self, dataset_id: str) -> Path:
        record = self.store.get_dataset_record(dataset_id)
        return self.storage.ensure_local_path(dataset_id, record=record)

    def delete_dataset(self, dataset_id: str) -> Dict[str, Any]:
        folder, _ = parse_dataset_id(dataset_id)
        if folder == "sample":
            raise ValueError("Built-in sample datasets cannot be deleted.")
        record = self.store.get_dataset_record(dataset_id)
        self.storage.delete(dataset_id, record=record)
        self.store.delete_dataset_record(dataset_id)
        return {"deleted": True, "dataset_id": dataset_id}
