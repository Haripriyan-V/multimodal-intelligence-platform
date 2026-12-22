#!/usr/bin/env bash
set -euo pipefail

# Production EC2 Deployment & Rollback Script for FastAPI Backend
# Usage:
#   ./scripts/deployment/deploy_ec2.sh deploy [branch_or_tag]
#   ./scripts/deployment/deploy_ec2.sh rollback <previous_tag_or_commit>

ACTION="${1:-deploy}"
TARGET_REF="${2:-main}"
case "$ACTION" in
  deploy|rollback) ;;
  *)
    echo "ERROR: Unsupported action '$ACTION'. Use 'deploy [branch_or_tag]' or 'rollback <tag_or_commit>'." >&2
    exit 1
    ;;
esac
if [ "$ACTION" = "rollback" ] && [ -z "${2:-}" ]; then
  echo "ERROR: Rollback requires an explicit target ref: $0 rollback <previous_tag_or_commit>" >&2
  exit 1
fi
REPO_URL="${REPO_URL:-https://github.com/Haripriyan-V/multimodal-intelligence-platform.git}"
APP_DIR="${APP_DIR:-/opt/multimodal-intelligence-platform}"
CONTAINER_NAME="multimodal-backend"
HEALTH_URL="http://127.0.0.1:8000/api/v1/health"
DATASETS_URL="http://127.0.0.1:8000/api/v1/datasets"
USE_AWSLOGS="${USE_AWSLOGS:-false}"
AWS_REGION="${AWS_REGION:-us-east-1}"
AWS_CLOUDWATCH_LOG_GROUP="${AWS_CLOUDWATCH_LOG_GROUP:-/multimodal-intelligence-platform/dev/app}"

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
    sudo systemctl enable --now docker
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
  git fetch --all --tags --prune
  if [ "$ACTION" = "rollback" ]; then
    echo "Rolling back repository to ref: $TARGET_REF"
    git checkout --force "$TARGET_REF"
  else
    echo "Updating repository on ref: $TARGET_REF"
    git checkout "$TARGET_REF"
    if git show-ref --verify --quiet "refs/remotes/origin/$TARGET_REF"; then
      git pull --ff-only origin "$TARGET_REF"
    fi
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
  if ! grep -qE '^SECRET_KEY=.+' "$env_file" || grep -qE '^SECRET_KEY=change-me-to-a-secure-random-key$' "$env_file"; then
    echo "ERROR: SECRET_KEY in $env_file is missing or still uses the insecure default placeholder." >&2
    echo "Generate a random secret and set SECRET_KEY before deploying to production." >&2
    exit 1
  fi

  mkdir -p \
    "$APP_DIR/datasets/raw" \
    "$APP_DIR/datasets/processed" \
    "$APP_DIR/datasets/external" \
    "$APP_DIR/datasets/rag_store" \
    "$APP_DIR/models/trained" \
    "$APP_DIR/models/model_configs" \
    "$APP_DIR/models/checkpoints"
}

run_container() {
  local image_tag="$1"
  local log_args=(
    --log-driver json-file
    --log-opt max-size=20m
    --log-opt max-file=5
  )
  if [ "$USE_AWSLOGS" = "true" ]; then
    log_args=(
      --log-driver awslogs
      --log-opt "awslogs-region=$AWS_REGION"
      --log-opt "awslogs-group=$AWS_CLOUDWATCH_LOG_GROUP"
      --log-opt "awslogs-stream=ec2-backend"
    )
  fi

  docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
  docker run -d \
    --name "$CONTAINER_NAME" \
    --restart unless-stopped \
    --env-file "$APP_DIR/.env" \
    -e APP_ENV=production \
    -e DEBUG=false \
    "${log_args[@]}" \
    -p 127.0.0.1:8000:8000 \
    -v "$APP_DIR/datasets:/app/datasets" \
    -v "$APP_DIR/models:/app/models" \
    "$image_tag"
}

verify_backend() {
  echo "Waiting for FastAPI backend health check..."
  local health_json=""
  for _ in $(seq 1 25); do
    if health_json="$(curl -fsS "$HEALTH_URL" 2>/dev/null)"; then
      echo "Health endpoint OK: $health_json"
      if curl -fsS "$DATASETS_URL" >/dev/null 2>&1; then
        echo "Datasets endpoint OK."
      fi
      echo "Container restart policy: $(docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' "$CONTAINER_NAME")"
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
