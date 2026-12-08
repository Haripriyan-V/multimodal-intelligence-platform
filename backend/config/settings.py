"""Application settings loaded from environment variables and .env files."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env", override=False)


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(raw: str | None) -> List[str]:
    if not raw:
        return ["http://localhost:3000", "http://localhost:5173"]
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


@dataclass
class Settings:
    """Central configuration for the FastAPI backend."""

    app_name: str = field(
        default_factory=lambda: os.getenv("APP_NAME", "multimodal-intelligence-platform")
    )
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    debug: bool = field(default_factory=lambda: _parse_bool(os.getenv("DEBUG"), True))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    backend_host: str = field(default_factory=lambda: os.getenv("BACKEND_HOST", "0.0.0.0"))
    backend_port: int = field(default_factory=lambda: int(os.getenv("BACKEND_PORT", "8000")))
    api_v1_prefix: str = field(default_factory=lambda: os.getenv("API_V1_PREFIX", "/api/v1"))
    allowed_origins: List[str] = field(
        default_factory=lambda: _parse_origins(os.getenv("ALLOWED_ORIGINS"))
    )

    datasets_dir: Path = field(
        default_factory=lambda: Path(os.getenv("DATASETS_DIR", str(BASE_DIR / "datasets")))
    )
    models_dir: Path = field(
        default_factory=lambda: Path(os.getenv("MODELS_DIR", str(BASE_DIR / "models")))
    )

    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    huggingface_api_token: str = field(
        default_factory=lambda: os.getenv("HUGGINGFACE_API_TOKEN", "")
    )
    llm_model_name: str = field(default_factory=lambda: os.getenv("LLM_MODEL_NAME", "gpt-4o-mini"))

    aws_region: str = field(default_factory=lambda: os.getenv("AWS_REGION", "us-east-1"))
    aws_s3_bucket_name: str = field(
        default_factory=lambda: os.getenv(
            "AWS_S3_BUCKET_NAME", "multimodal-intelligence-platform-data"
        )
    )
    aws_cloudwatch_log_group: str = field(
        default_factory=lambda: os.getenv(
            "AWS_CLOUDWATCH_LOG_GROUP", "/multimodal-intelligence-platform/app"
        )
    )

    def ensure_directories(self) -> None:
        """Ensure expected local dataset and model directories exist."""
        for sub in ("raw", "processed", "sample", "external"):
            (self.datasets_dir / sub).mkdir(parents=True, exist_ok=True)
        for sub in ("trained", "model_configs", "checkpoints", "pretrained"):
            (self.models_dir / sub).mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application Settings instance."""
    settings = Settings()
    settings.ensure_directories()
    return settings
