# Backend (`backend/`)

## Responsibility

The `backend/` module provides the Python/FastAPI REST API layer that orchestrates requests between the React frontend, PostgreSQL database, AWS cloud services, and the independent AI/ML pipelines under `ai_modules/`. It handles authentication, request validation, file ingestion, job coordination, and structured API responses.

## Directory Layout

- `api/routes/` — FastAPI router definitions grouped by platform capability and API version.
- `api/controllers/` — Request-handling logic coordinating validation, service invocation, and HTTP responses.
- `api/middleware/` — Cross-cutting request/response middleware (CORS, logging, error handling, auth checks).
- `api/schemas/` — Pydantic request and response models enforcing strict API contracts.
- `config/` — Application settings, environment variable loading, and logging configuration.
- `database/` — Database connection management, ORM models, session handling, and migrations.
- `services/` — Business logic and orchestration adapters bridging API endpoints with `ai_modules/` and cloud storage.
- `utils/` — Shared backend helpers (file handling, formatting, security utilities).

## Intended Future Implementation

- Build a modular FastAPI application exposing versioned REST endpoints (`/api/v1/...`) for each modality.
- Connect PostgreSQL via SQLAlchemy for persisting metadata, analysis runs, and decision reports.
- Integrate asynchronous task execution, S3 dataset/artifact storage, and CloudWatch-compatible structured logging.
