#!/usr/bin/env bash
set -euo pipefail

# Production EC2 Deployment & Rollback Script for FastAPI Backend
# Usage:
#   ./scripts/deployment/deploy_ec2.sh deploy [branch_or_tag]
#   ./scripts/deployment/deploy_ec2.sh rollback <previous_tag_or_commit>

ACTION="${1:-deploy}"
TARGET_REF="${2:-main}"
REPO_URL="${REPO_URL:-https://github.com/Haripriyan-V/multimodal-intelligence-platform.git}"
APP_DIR="${APP_DIR:-/opt/multimodal-intelligence-platform}"
CONTAINER_NAME="multimodal-backend"
HEALTH_URL="http://127.0.0.1:8000/api/v1/health"
DATASETS_URL="http://127.0.0.1:8000/api/v1/datasets"

install_prerequisites() {
  local need_pkg=false
  for bin in git curl docker; do
    if ! command -v "$bin" >/dev/null 2>&1; then
      need_pkg=true
    fi
  done

  if [ "$need_pkg" = true ]; then
    echo "Installing missing prerequisites (git, curl, docker)..."
    if command -v apt-get >/dev/null 2>&1; then
      sudo apt-get update -y
      sudo apt-get install -y git curl ca-certificates docker.io
    elif command -v dnf >/dev/null 2>&1; then
      sudo dnf install -y git curl docker
    elif command -v yum >/dev/null 2>&1; then
      sudo yum install -y git curl docker
    else
      echo "ERROR: Unsupported package manager. Install git, curl, and docker manually." >&2
      exit 1
    fi
  fi

  if command -v systemctl >/dev/null 2>&1; then
    sudo systemctl enable --now docker || true
  fi
}

sync_repository() {
  if [ ! -d "$APP_DIR/.git" ]; then
    echo "Cloning repository into $APP_DIR..."
    sudo mkdir -p "$(dirname "$APP_DIR")"
    sudo chown -R "$(id -u):$(id -g)" "$(dirname "$APP_DIR")" || true
    git clone "$REPO_URL" "$APP_DIR"
  fi

  cd "$APP_DIR"
  git fetch --all --tags
  if [ "$ACTION" = "rollback" ]; then
    echo "Rolling back repository to ref: $TARGET_REF"
    git checkout "$TARGET_REF"
  else
    echo "Updating repository on ref: $TARGET_REF"
    git checkout "$TARGET_REF"
    git pull --ff-only origin "$TARGET_REF" || true
  fi
}

verify_environment() {
  local env_file="$APP_DIR/.env"
  if [ ! -f "$env_file" ]; then
    cp "$APP_DIR/.env.example" "$env_file"
    chmod 600 "$env_file"
    echo "Created $env_file from .env.example." >&2
    echo "ACTION REQUIRED: Edit $env_file to set SECRET_KEY, ALLOWED_ORIGINS, and your LLM API key, then re-run this script." >&2
    exit 1
  fi
  chmod 600 "$env_file"
  mkdir -p "$APP_DIR/datasets/raw" "$APP_DIR/datasets/processed" "$APP_DIR/models/trained" "$APP_DIR/models/model_configs"
}

run_container() {
  local image_tag="$1"
  docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
  docker run -d \
    --name "$CONTAINER_NAME" \
    --restart unless-stopped \
    --env-file "$APP_DIR/.env" \
    --log-driver json-file \
    --log-opt max-size=20m \
    --log-opt max-file=5 \
    -p 127.0.0.1:8000:8000 \
    -v "$APP_DIR/datasets:/app/datasets" \
    -v "$APP_DIR/models:/app/models" \
    "$image_tag"
}

verify_backend() {
  echo "Waiting for FastAPI backend health check..."
  for _ in $(seq 1 20); do
    if curl -fsS "$HEALTH_URL" >/dev/null 2>&1; then
      echo "Health endpoint OK:"
      curl -fsS "$HEALTH_URL"
      echo ""
      echo "Datasets endpoint check:"
      curl -fsS "$DATASETS_URL" >/dev/null && echo "Datasets API reachable."
      echo "Recent container logs:"
      docker logs --tail 20 "$CONTAINER_NAME" || true
      return 0
    fi
    sleep 2
  done
  return 1
}

install_prerequisites
sync_repository
verify_environment

if docker image inspect "${CONTAINER_NAME}:latest" >/dev/null 2>&1; then
  docker tag "${CONTAINER_NAME}:latest" "${CONTAINER_NAME}:previous" || true
fi

echo "Building production Docker image..."
docker build -t "${CONTAINER_NAME}:latest" "$APP_DIR"
run_container "${CONTAINER_NAME}:latest"

if verify_backend; then
  echo "Deployment verified and healthy."
  exit 0
fi

echo "Health check failed! Attempting rollback to :previous image..." >&2
docker logs --tail 40 "$CONTAINER_NAME" >&2 || true
if docker image inspect "${CONTAINER_NAME}:previous" >/dev/null 2>&1; then
  run_container "${CONTAINER_NAME}:previous"
  verify_backend || true
fi
exit 1
