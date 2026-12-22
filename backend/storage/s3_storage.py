"""AWS S3 dataset storage backend with atomic local file caching for Pandas services."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import tempfile
from typing import Any, Dict, List, Optional, Tuple

from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    NoCredentialsError,
    PartialCredentialsError,
)

from ai_modules.data_science.data_collection.loader import SUPPORTED_EXTENSIONS
from backend.config.settings import Settings
from backend.storage.base import (
    DatasetStorageBackend,
    DatasetStorageError,
    StoredDatasetArtifact,
    build_dataset_s3_key,
    validate_trusted_s3_key,
    validate_writable_category,
)
from backend.utils.file_manager import (
    parse_dataset_id,
    resolve_dataset_path,
    sanitize_filename,
)

logger = logging.getLogger("multimodal_platform.storage.s3")


class S3DatasetStorage(DatasetStorageBackend):
    """Persist raw/processed datasets in Amazon S3 and cache locally for Pandas pipelines."""

    backend_name = "s3"

    def __init__(self, settings: Settings, s3_client: Any = None):
        settings.validate_dataset_storage()
        self.settings = settings
        self.settings.ensure_directories()
        self.bucket_name = settings.aws_s3_bucket_name
        self.region = settings.aws_region
        self.cache_dir = Path(settings.dataset_cache_dir or (settings.datasets_dir / "cache"))
        self._client = s3_client

    def _get_client(self):
        if self._client is None:
            try:
                import boto3
            except ImportError as exc:
                raise DatasetStorageError(
                    "boto3 is required for S3 dataset storage."
                ) from exc
            self._client = boto3.client("s3", region_name=self.region)
        return self._client

    def _cache_path(self, category: str, filename: str) -> Path:
        valid_category = validate_writable_category(category)
        safe_name = sanitize_filename(filename)
        if safe_name != filename:
            raise ValueError(f"Unsafe dataset filename '{filename}'.")
        category_dir = (self.cache_dir / valid_category).resolve()
        category_dir.mkdir(parents=True, exist_ok=True)
        candidate = (category_dir / safe_name).resolve()
        if category_dir not in candidate.parents:
            raise ValueError("Invalid cache dataset path.")
        return candidate

    def _write_cache_atomically(self, category: str, filename: str, content: bytes) -> Path:
        cache_path = self._cache_path(category, filename)
        tmp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=cache_path.parent, prefix=".tmp_", suffix=cache_path.suffix, delete=False
            ) as tmp:
                tmp.write(content)
                tmp.flush()
                tmp_path = Path(tmp.name)
            os.replace(tmp_path, cache_path)
            tmp_path = None
            return cache_path
        except OSError as exc:
            logger.error("Failed to write local S3 cache for '%s:%s': %s", category, filename, exc)
            raise DatasetStorageError("Failed to cache dataset locally.") from exc
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

    @staticmethod
    def _translate_boto_error(exc: Exception, operation: str, dataset_id: str) -> None:
        if isinstance(exc, (NoCredentialsError, PartialCredentialsError)):
            logger.error("AWS credentials unavailable during %s for '%s'.", operation, dataset_id)
            raise DatasetStorageError(
                "AWS credentials are unavailable for S3 dataset storage."
            ) from exc

        if isinstance(exc, ClientError):
            error_info = exc.response.get("Error", {}) if hasattr(exc, "response") else {}
            code = str(error_info.get("Code", ""))
            http_status = (
                exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
                if hasattr(exc, "response")
                else None
            )
            if code in {"404", "NoSuchKey", "NotFound"} or http_status == 404:
                raise FileNotFoundError(f"Dataset '{dataset_id}' not found.") from exc
            if code in {"403", "AccessDenied"} or http_status == 403:
                logger.error("S3 access denied during %s for '%s' (code=%s).", operation, dataset_id, code)
                raise DatasetStorageError(
                    "Access denied while accessing S3 dataset storage."
                ) from exc
            logger.error("S3 client error during %s for '%s' (code=%s).", operation, dataset_id, code)
            raise DatasetStorageError(
                "S3 dataset storage request failed."
            ) from exc

        if isinstance(exc, BotoCoreError):
            logger.error("AWS S3 transport error during %s for '%s': %s", operation, dataset_id, exc)
            raise DatasetStorageError(
                "S3 dataset storage service is temporarily unreachable."
            ) from exc

    def _resolve_key_and_category(
        self, dataset_id: str, record: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, str, str]:
        folder, filename = parse_dataset_id(dataset_id)

        if folder == "sample":
            return "sample", filename, ""

        if record:
            rec_category = str(record.get("category") or folder or "").strip().lower()
            rec_filename = str(record.get("filename") or filename)
            if rec_filename != filename:
                raise ValueError(f"Metadata filename mismatch for dataset '{dataset_id}'.")
            if rec_category == "sample":
                return "sample", filename, ""
            if rec_category in {"raw", "processed"}:
                stored_key = record.get("s3_key")
                if stored_key:
                    validated_key = validate_trusted_s3_key(str(stored_key), rec_category, filename)
                    return rec_category, filename, validated_key
                return rec_category, filename, build_dataset_s3_key(rec_category, filename)

        if folder in {"raw", "processed"}:
            return folder, filename, build_dataset_s3_key(folder, filename)

        # Unprefixed dataset_id fallback: sample first, then probe raw -> processed
        sample_candidate = (self.settings.datasets_dir / "sample" / filename).resolve()
        if sample_candidate.exists() and sample_candidate.is_file():
            return "sample", filename, ""

        client = self._get_client()
        for candidate_cat in ("raw", "processed"):
            key = build_dataset_s3_key(candidate_cat, filename)
            try:
                client.head_object(Bucket=self.bucket_name, Key=key)
                return candidate_cat, filename, key
            except ClientError as exc:
                code = str(exc.response.get("Error", {}).get("Code", ""))
                status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
                if code in {"404", "NoSuchKey", "NotFound"} or status == 404:
                    continue
                self._translate_boto_error(exc, "head_object", dataset_id)
            except (BotoCoreError, NoCredentialsError, PartialCredentialsError) as exc:
                self._translate_boto_error(exc, "head_object", dataset_id)

        raise FileNotFoundError(f"Dataset '{dataset_id}' not found.")

    def save_bytes(self, category: str, filename: str, content: bytes) -> StoredDatasetArtifact:
        if not content:
            raise ValueError("Dataset content cannot be empty.")
        valid_category = validate_writable_category(category)
        safe_name = sanitize_filename(filename)
        if safe_name != filename:
            raise ValueError(f"Unsafe dataset filename '{filename}'.")

        s3_key = build_dataset_s3_key(valid_category, safe_name)
        dataset_id = f"{valid_category}:{safe_name}"
        client = self._get_client()

        etag: Optional[str] = None
        try:
            resp = client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=content,
                ServerSideEncryption="AES256",
            )
            if isinstance(resp, dict) and resp.get("ETag"):
                etag = str(resp["ETag"]).strip('"')
        except (ClientError, BotoCoreError, NoCredentialsError, PartialCredentialsError) as exc:
            self._translate_boto_error(exc, "put_object", dataset_id)

        cache_path = self._write_cache_atomically(valid_category, safe_name, content)
        logger.info("Uploaded dataset '%s' to S3 (%d bytes).", dataset_id, len(content))

        return StoredDatasetArtifact(
            dataset_id=dataset_id,
            filename=safe_name,
            category=valid_category,
            size_bytes=len(content),
            extension=cache_path.suffix.lower(),
            storage_backend=self.backend_name,
            local_path=cache_path,
            s3_key=s3_key,
            etag=etag,
        )

    def ensure_local_path(
        self, dataset_id: str, record: Optional[Dict[str, Any]] = None
    ) -> Path:
        category, filename, s3_key = self._resolve_key_and_category(dataset_id, record=record)
        if category == "sample":
            return resolve_dataset_path(self.settings.datasets_dir, f"sample:{filename}")

        cache_path = self._cache_path(category, filename)
        expected_size = (
            int(record["size_bytes"])
            if record and isinstance(record.get("size_bytes"), int)
            else None
        )
        if cache_path.exists() and cache_path.is_file():
            actual_size = cache_path.stat().st_size
            if actual_size > 0 and (expected_size is None or actual_size == expected_size):
                return cache_path

        client = self._get_client()
        tmp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=cache_path.parent, prefix=".tmp_", suffix=".part", delete=False
            ) as tmp:
                tmp_path = Path(tmp.name)

            client.download_file(self.bucket_name, s3_key, str(tmp_path))
            if not tmp_path.exists() or tmp_path.stat().st_size == 0:
                raise DatasetStorageError(f"Downloaded empty dataset for '{dataset_id}'.")
            os.replace(tmp_path, cache_path)
            tmp_path = None
            logger.info("Cached dataset '%s' from S3 to local cache.", dataset_id)
            return cache_path
        except (ClientError, BotoCoreError, NoCredentialsError, PartialCredentialsError) as exc:
            self._translate_boto_error(exc, "download_file", dataset_id)
            raise
        except OSError as exc:
            logger.error("Cache write error for '%s': %s", dataset_id, exc)
            raise DatasetStorageError("Failed to store downloaded dataset in local cache.") from exc
        finally:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

    def exists(self, dataset_id: str, record: Optional[Dict[str, Any]] = None) -> bool:
        try:
            category, filename, s3_key = self._resolve_key_and_category(dataset_id, record=record)
        except FileNotFoundError:
            return False

        if category == "sample":
            return (self.settings.datasets_dir / "sample" / filename).is_file()

        client = self._get_client()
        try:
            client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError as exc:
            code = str(exc.response.get("Error", {}).get("Code", ""))
            status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if code in {"404", "NoSuchKey", "NotFound"} or status == 404:
                return False
            self._translate_boto_error(exc, "head_object", dataset_id)
            return False
        except (BotoCoreError, NoCredentialsError, PartialCredentialsError) as exc:
            self._translate_boto_error(exc, "head_object", dataset_id)
            return False

    def delete(self, dataset_id: str, record: Optional[Dict[str, Any]] = None) -> None:
        folder, _ = parse_dataset_id(dataset_id)
        if folder == "sample":
            raise ValueError("Built-in sample datasets cannot be deleted.")

        category, filename, s3_key = self._resolve_key_and_category(dataset_id, record=record)
        if category == "sample":
            raise ValueError("Built-in sample datasets cannot be deleted.")

        client = self._get_client()
        try:
            client.head_object(Bucket=self.bucket_name, Key=s3_key)
            client.delete_object(Bucket=self.bucket_name, Key=s3_key)
        except (ClientError, BotoCoreError, NoCredentialsError, PartialCredentialsError) as exc:
            self._translate_boto_error(exc, "delete_object", dataset_id)

        try:
            self._cache_path(category, filename).unlink(missing_ok=True)
            (self.settings.datasets_dir / category / filename).unlink(missing_ok=True)
        except OSError as exc:
            logger.warning("Failed removing local cache during delete for '%s': %s", dataset_id, exc)
        logger.info("Deleted dataset '%s' from S3 and local cache.", dataset_id)

    def list_datasets(self, store: Any) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        seen_ids: set[str] = set()

        if store is not None and hasattr(store, "list_dataset_records"):
            for rec in store.list_dataset_records():
                ds_id = rec.get("dataset_id")
                category = rec.get("category")
                filename = rec.get("filename")
                if not ds_id or category not in {"raw", "processed"} or not filename:
                    continue
                ext = str(rec.get("extension") or Path(filename).suffix.lower())
                if ext not in SUPPORTED_EXTENSIONS:
                    continue
                size_bytes = rec.get("size_bytes")
                if size_bytes is None:
                    try:
                        cache_file = self._cache_path(category, filename)
                        size_bytes = int(cache_file.stat().st_size) if cache_file.exists() else 0
                    except Exception:
                        size_bytes = 0
                items.append(
                    {
                        "dataset_id": ds_id,
                        "filename": filename,
                        "category": category,
                        "size_bytes": int(size_bytes),
                        "extension": ext,
                    }
                )
                seen_ids.add(ds_id)

        # Always include built-in sample datasets from local datasets/sample/
        sample_dir = self.settings.datasets_dir / "sample"
        if sample_dir.exists():
            for file_path in sorted(
                sample_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True
            ):
                if not file_path.is_file() or file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    continue
                ds_id = f"sample:{file_path.name}"
                if ds_id in seen_ids:
                    continue
                stat = file_path.stat()
                items.append(
                    {
                        "dataset_id": ds_id,
                        "filename": file_path.name,
                        "category": "sample",
                        "size_bytes": int(stat.st_size),
                        "extension": file_path.suffix.lower(),
                    }
                )
                seen_ids.add(ds_id)

        return items
