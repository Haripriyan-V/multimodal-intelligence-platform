"""FastAPI application entry point for the Multimodal Intelligence Platform."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from backend.api.middleware.cors import configure_cors
from backend.api.middleware.error_handler import register_exception_handlers
from backend.api.routes.health import router as root_health_router
from backend.api.routes.router import api_router
from backend.config.logging_config import configure_logging
from backend.config.settings import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()
    resolved_settings.ensure_directories()
    configure_logging(resolved_settings.log_level)

    logger = logging.getLogger(__name__)
    if resolved_settings.app_env.strip().lower() == "production":
        if resolved_settings.secret_key == "change-me-to-a-secure-random-key":
            logger.warning("Production SECRET_KEY is still using the default placeholder value.")
        if resolved_settings.debug:
            logger.warning("DEBUG is enabled in production mode; set DEBUG=false.")
        if "*" in resolved_settings.allowed_origins:
            logger.warning("Wildcard '*' in ALLOWED_ORIGINS is insecure for production.")

    app = FastAPI(
        title="Multimodal Intelligence & Decision Support Platform",
        version="0.5.0",
        description="Integrated AI platform backend for Data Science, ML, Decision Support, and extensible AI modules.",
        debug=resolved_settings.debug,
    )

    configure_cors(app, resolved_settings)
    register_exception_handlers(app)

    app.include_router(root_health_router)
    app.include_router(api_router, prefix=resolved_settings.api_v1_prefix)

    @app.get("/", tags=["Root"])
    def root_info():
        return {
            "status": "ok",
            "app_name": resolved_settings.app_name,
            "version": "0.5.0",
            "api_v1_prefix": resolved_settings.api_v1_prefix,
            "health_url": f"{resolved_settings.api_v1_prefix}/health",
            "docs_url": "/docs",
        }

    return app


app = create_app()
