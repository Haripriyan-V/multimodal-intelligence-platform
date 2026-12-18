#!/usr/bin/env bash
set -euo pipefail

# Backend startup script for Amazon EC2 (Docker or local virtualenv)
APP_DIR="${APP_DIR:-/opt/multimodal-intelligence-platform}"
ENV_FILE="${ENV_FILE:-$APP_DIR/.env}"

cd "$APP_DIR"

if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: Missing $ENV_FILE. Copy .env.example and set production values (never commit .env)." >&2
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

export APP_ENV="${APP_ENV:-production}"
export DEBUG="${DEBUG:-false}"
export BACKEND_HOST="${BACKEND_HOST:-0.0.0.0}"
export BACKEND_PORT="${BACKEND_PORT:-8000}"
export DOCKER_BIND_HOST="${DOCKER_BIND_HOST:-127.0.0.1}"

if command -v docker >/dev/null 2>&1 && [ "${USE_DOCKER:-true}" = "true" ]; then
  docker build -t multimodal-backend:latest .
  docker rm -f multimodal-backend >/dev/null 2>&1 || true
  docker run -d \
    --name multimodal-backend \
    --restart unless-stopped \
    --env-file "$ENV_FILE" \
    -p "${DOCKER_BIND_HOST}:${BACKEND_PORT}:8000" \
    -v "$APP_DIR/datasets:/app/datasets" \
    -v "$APP_DIR/models:/app/models" \
    multimodal-backend:latest
else
  exec "$APP_DIR/.venv/bin/uvicorn" backend.main:app \
    --host "$BACKEND_HOST" \
    --port "$BACKEND_PORT" \
    --workers 1
fi
