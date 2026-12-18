"""Dataset controller."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import UploadFile

from backend.config.settings import Settings
from backend.services.dataset_service import DatasetService


async def upload_dataset_controller(file: UploadFile, settings: Settings) -> Dict[str, Any]:
    service = DatasetService(settings)
    return await service.save_upload(file)


def list_datasets_controller(settings: Settings) -> Dict[str, Any]:
    service = DatasetService(settings)
    return service.list_datasets()


def preview_dataset_controller(
    dataset_id: str, max_rows: int, settings: Settings
) -> Dict[str, Any]:
    service = DatasetService(settings)
    return service.preview_dataset(dataset_id=dataset_id, max_rows=max_rows)


def delete_dataset_controller(dataset_id: str, settings: Settings) -> Dict[str, Any]:
    service = DatasetService(settings)
    return service.delete_dataset(dataset_id=dataset_id)


def download_dataset_controller(dataset_id: str, settings: Settings):
    service = DatasetService(settings)
    return service.get_dataset_file_path(dataset_id=dataset_id)
