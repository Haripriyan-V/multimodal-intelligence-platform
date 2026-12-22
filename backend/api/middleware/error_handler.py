"""Global FastAPI exception handlers returning consistent JSON errors."""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.storage.base import DatasetStorageError

logger = logging.getLogger("multimodal_platform.errors")


def register_exception_handlers(app: FastAPI) -> None:
    """Register structured handlers for domain, validation, and server exceptions."""

    @app.exception_handler(FileNotFoundError)
    async def file_not_found_handler(_: Request, exc: FileNotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"error": "NotFound", "detail": str(exc)},
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(_: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={"error": "BadRequest", "detail": str(exc)},
        )

    @app.exception_handler(TypeError)
    async def type_error_handler(_: Request, exc: TypeError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={"error": "BadRequest", "detail": str(exc)},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"error": "ValidationError", "detail": exc.errors()},
        )

    @app.exception_handler(DatasetStorageError)
    async def dataset_storage_error_handler(_: Request, exc: DatasetStorageError) -> JSONResponse:
        logger.error("Dataset storage error: %s", exc)
        return JSONResponse(
            status_code=503,
            content={"error": "StorageServiceError", "detail": str(exc)},
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": "HTTPException", "detail": exc.detail},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled backend exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": "InternalServerError",
                "detail": "An unexpected internal error occurred.",
            },
        )
