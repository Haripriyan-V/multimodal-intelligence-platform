"""Common API schemas."""

from typing import Any, Dict, List
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    api_version: str = "v1"


class ErrorResponse(BaseModel):
    error: str
    detail: Any


class MessageResponse(BaseModel):
    message: str
    details: Dict[str, Any] = {}
