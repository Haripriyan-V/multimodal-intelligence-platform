"""Authentication status and optional JWT token issuance routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from backend.api.middleware.auth import create_jwt_token, verify_admin_passkey
from backend.config.settings import Settings, get_settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


class TokenRequest(BaseModel):
    subject: str = Field(default="platform-user", min_length=1, max_length=64)
    api_secret: str = Field(..., min_length=1)


@router.get("/status")
def auth_status(settings: Settings = Depends(get_settings)):
    return {
        "auth_enabled": settings.enable_auth,
        "storage_backend": settings.storage_backend,
    }


@router.post("/token")
def issue_token(
    payload: TokenRequest,
    settings: Settings = Depends(get_settings),
):
    if not verify_admin_passkey(payload.api_secret, settings):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials or default SECRET_KEY is still active.",
        )
    token = create_jwt_token(subject=payload.subject, secret_key=settings.secret_key)
    return {"access_token": token, "token_type": "bearer"}
