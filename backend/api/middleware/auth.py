"""Lightweight HS256 JWT authentication helpers (opt-in via ENABLE_AUTH=true)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any, Dict, Optional

from fastapi import Depends, HTTPException, Request, status

from backend.config.settings import Settings, get_settings


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def create_jwt_token(
    subject: str,
    secret_key: str,
    expires_in_seconds: int = 3600 * 12,
    extra_claims: Optional[Dict[str, Any]] = None,
) -> str:
    """Issue a signed HS256 JWT token without external JWT dependencies."""
    if not secret_key or secret_key == "change-me-to-a-secure-random-key":
        raise ValueError("A strong non-default SECRET_KEY is required to issue JWT tokens.")

    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload: Dict[str, Any] = {
        "sub": subject,
        "iat": now,
        "exp": now + expires_in_seconds,
    }
    if extra_claims:
        payload.update(extra_claims)

    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def verify_jwt_token(token: str, secret_key: str) -> Dict[str, Any]:
    """Verify an HS256 JWT token signature and expiration."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed JWT token.")

    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid JWT signature.")

    payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    if int(payload.get("exp", 0)) < int(time.time()):
        raise ValueError("JWT token has expired.")
    return payload


def require_auth_if_enabled(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> Optional[Dict[str, Any]]:
    """Enforce Bearer JWT authentication only when ENABLE_AUTH=true."""
    if not settings.enable_auth:
        return None

    # Allow health and auth endpoints without token
    path = request.url.path
    if path.endswith("/health") or "/auth/" in path:
        return None

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = auth_header.split(" ", 1)[1].strip()
    try:
        return verify_jwt_token(token, settings.secret_key)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication failed: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def verify_admin_passkey(passkey: str, settings: Settings) -> bool:
    """Verify configured ADMIN_API_TOKEN or strong SECRET_KEY for token issuance."""
    expected = os.getenv("ADMIN_API_TOKEN", "").strip() or settings.secret_key
    if not expected or expected == "change-me-to-a-secure-random-key":
        return False
    return hmac.compare_digest(passkey.strip(), expected)
