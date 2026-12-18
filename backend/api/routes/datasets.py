"""Dataset management API routes."""

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import FileResponse

from backend.api.controllers.dataset_controller import (
    delete_dataset_controller,
    download_dataset_controller,
    list_datasets_controller,
    preview_dataset_controller,
    upload_dataset_controller,
)
from backend.api.schemas.common import MessageResponse
from backend.api.schemas.dataset import (
    DatasetListResponse,
    DatasetPreviewResponse,
    DatasetUploadResponse,
)
from backend.config.settings import Settings, get_settings

router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.post("/upload", response_model=DatasetUploadResponse)
async def upload_dataset(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
):
    return await upload_dataset_controller(file=file, settings=settings)


@router.get("", response_model=DatasetListResponse)
def list_datasets(settings: Settings = Depends(get_settings)):
    return list_datasets_controller(settings=settings)


@router.get("/{dataset_id}/preview", response_model=DatasetPreviewResponse)
def preview_dataset(
    dataset_id: str,
    max_rows: int = Query(default=20, ge=1, le=200),
    settings: Settings = Depends(get_settings),
):
    return preview_dataset_controller(dataset_id=dataset_id, max_rows=max_rows, settings=settings)


@router.get("/{dataset_id}/download")
def download_dataset(dataset_id: str, settings: Settings = Depends(get_settings)):
    file_path = download_dataset_controller(dataset_id=dataset_id, settings=settings)
    return FileResponse(path=str(file_path), filename=file_path.name)


@router.delete("/{dataset_id}", response_model=MessageResponse)
def delete_dataset(dataset_id: str, settings: Settings = Depends(get_settings)):
    result = delete_dataset_controller(dataset_id=dataset_id, settings=settings)
    return MessageResponse(message="Dataset deleted successfully.", details=result)
