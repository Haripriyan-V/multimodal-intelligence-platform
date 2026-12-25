"""Application settings loaded from environment variables and .env files."""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env", override=False)


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(raw: str | None) -> List[str]:
    if not raw:
        return [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://localhost:5174",
            "http://localhost:5175",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:5174",
            "http://127.0.0.1:5175",
        ]
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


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
    secret_key: str = field(
        default_factory=lambda: os.getenv("SECRET_KEY", "change-me-to-a-secure-random-key")
    )
    enable_auth: bool = field(default_factory=lambda: _parse_bool(os.getenv("ENABLE_AUTH"), False))
    allowed_origins: List[str] = field(
        default_factory=lambda: _parse_origins(os.getenv("ALLOWED_ORIGINS"))
    )
    max_upload_size_mb: int = field(
        default_factory=lambda: int(os.getenv("MAX_UPLOAD_SIZE_MB", "25"))
    )

    storage_backend: str = field(
        default_factory=lambda: os.getenv("STORAGE_BACKEND", "json").strip().lower()
    )
    dataset_storage_backend: str = field(
        default_factory=lambda: os.getenv("DATASET_STORAGE_BACKEND", "local").strip().lower() or "local"
    )
    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", "")
    )

    datasets_dir: Path = field(
        default_factory=lambda: Path(os.getenv("DATASETS_DIR", str(BASE_DIR / "datasets")))
    )
    dataset_cache_dir: Optional[Path] = field(
        default_factory=lambda: (
            Path(os.getenv("DATASET_CACHE_DIR"))
            if os.getenv("DATASET_CACHE_DIR", "").strip()
            else None
        )
    )
    models_dir: Path = field(
        default_factory=lambda: Path(os.getenv("MODELS_DIR", str(BASE_DIR / "models")))
    )

    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    huggingface_api_token: str = field(
        default_factory=lambda: os.getenv("HUGGINGFACE_API_TOKEN", "")
    )
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    gemini_model_name: str = field(
        default_factory=lambda: os.getenv("GEMINI_MODEL_NAME", "gemini-3.5-flash-lite")
    )
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    groq_model_name: str = field(
        default_factory=lambda: os.getenv("GROQ_MODEL_NAME", "llama-3.3-70b-versatile")
    )
    openrouter_api_key: str = field(
        default_factory=lambda: os.getenv("OPENROUTER_API_KEY", "")
    )
    openrouter_model_name: str = field(
        default_factory=lambda: os.getenv(
            "OPENROUTER_MODEL_NAME", "meta-llama/llama-3.3-70b-instruct:free"
        )
    )
    ollama_base_url: str = field(default_factory=lambda: os.getenv("OLLAMA_BASE_URL", ""))
    ollama_model_name: str = field(
        default_factory=lambda: os.getenv("OLLAMA_MODEL_NAME", "llama3.2")
    )
    llm_model_name: str = field(default_factory=lambda: os.getenv("LLM_MODEL_NAME", "gpt-4o-mini"))
    embedding_model_name: str = field(
        default_factory=lambda: os.getenv(
            "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
        )
    )

    def resolve_llm_credentials(self, provider: str) -> tuple[str, Optional[str]]:
        """Return (api_key_or_url, model_name) for a supported Generative AI provider."""
        norm = provider.strip().lower()
        mapping = {
            "openai": (self.openai_api_key, self.llm_model_name),
            "huggingface": (self.huggingface_api_token, None),
            "gemini": (self.gemini_api_key, self.gemini_model_name),
            "groq": (self.groq_api_key, self.groq_model_name),
            "openrouter": (self.openrouter_api_key, self.openrouter_model_name),
            "ollama": (self.ollama_base_url, self.ollama_model_name),
        }
        return mapping.get(norm, ("", None))

    def resolve_fallback_providers(self, primary: str = "openai") -> list[tuple[str, str, Optional[str]]]:
        """Return ordered candidate (provider, credential, model_name) pairs for provider fallback."""
        order = ["gemini", "groq", "openrouter", "openai", "huggingface", "ollama"]
        norm = primary.strip().lower()
        ordered = [p for p in order if p != norm]
        return [(p, *self.resolve_llm_credentials(p)) for p in ordered]

    aws_region: str = field(default_factory=lambda: os.getenv("AWS_REGION", "ap-south-1").strip())
    aws_s3_bucket_name: str = field(
        default_factory=lambda: os.getenv("AWS_S3_BUCKET_NAME", "").strip()
    )
    aws_cloudwatch_log_group: str = field(
        default_factory=lambda: os.getenv(
            "AWS_CLOUDWATCH_LOG_GROUP", "/multimodal-intelligence-platform/dev/app"
        )
    )

    def __post_init__(self) -> None:
        self.allowed_origins = [
            origin.strip().rstrip("/") for origin in self.allowed_origins if origin and origin.strip()
        ]
        self.datasets_dir = Path(self.datasets_dir)
        self.models_dir = Path(self.models_dir)
        if self.dataset_cache_dir is None:
            self.dataset_cache_dir = self.datasets_dir / "cache"
        else:
            self.dataset_cache_dir = Path(self.dataset_cache_dir)
        self.dataset_storage_backend = (self.dataset_storage_backend or "local").strip().lower()
        self.aws_region = (self.aws_region or "").strip()
        self.aws_s3_bucket_name = (self.aws_s3_bucket_name or "").strip()
        self.validate_dataset_storage()

    def validate_dataset_storage(self) -> None:
        """Validate dataset storage mode and required AWS S3 configuration."""
        if self.dataset_storage_backend not in {"local", "s3"}:
            raise ValueError(
                f"Invalid DATASET_STORAGE_BACKEND '{self.dataset_storage_backend}'. Allowed values: 'local', 's3'."
            )
        if self.dataset_storage_backend == "s3":
            if not self.aws_s3_bucket_name or self.aws_s3_bucket_name == "your-s3-bucket-name":
                raise ValueError(
                    "AWS_S3_BUCKET_NAME must be configured when DATASET_STORAGE_BACKEND='s3'."
                )
            if not self.aws_region:
                raise ValueError(
                    "AWS_REGION must be configured when DATASET_STORAGE_BACKEND='s3'."
                )

    def ensure_directories(self) -> None:
        """Ensure expected local dataset, cache, and model directories exist."""
        for sub in ("raw", "processed", "sample", "external"):
            (self.datasets_dir / sub).mkdir(parents=True, exist_ok=True)
        cache_root = self.dataset_cache_dir or (self.datasets_dir / "cache")
        for sub in ("raw", "processed"):
            (cache_root / sub).mkdir(parents=True, exist_ok=True)
        for sub in ("trained", "model_configs", "checkpoints", "pretrained"):
            (self.models_dir / sub).mkdir(parents=True, exist_ok=True)


_SETTINGS_CACHE: Optional[tuple[Optional[float], Settings]] = None


def _env_mtime() -> Optional[float]:
    env_file = BASE_DIR / ".env"
    return env_file.stat().st_mtime if env_file.exists() else None


def get_settings() -> Settings:
    """Return cached Settings instance, automatically refreshing when .env changes."""
    global _SETTINGS_CACHE
    mtime = _env_mtime()
    if _SETTINGS_CACHE is None or _SETTINGS_CACHE[0] != mtime:
        load_dotenv(BASE_DIR / ".env", override=True)
        settings = Settings()
        settings.ensure_directories()
        _SETTINGS_CACHE = (mtime, settings)
    return _SETTINGS_CACHE[1]


get_settings.cache_clear = lambda: globals().__setitem__("_SETTINGS_CACHE", None)
