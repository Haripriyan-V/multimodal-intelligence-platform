#!/usr/bin/env bash
set -euo pipefail

# Build React/Vite production bundle and deploy to private Amazon S3 + CloudFront
# Usage:
#   FRONTEND_BUCKET=my-web-bucket VITE_API_BASE_URL=https://api.example.com/api/v1 CLOUDFRONT_DIST_ID=E123456 ./scripts/deployment/deploy_frontend_s3.sh

FRONTEND_BUCKET="${FRONTEND_BUCKET:?Set FRONTEND_BUCKET}"
API_URL="${VITE_API_BASE_URL:-${REACT_APP_API_BASE_URL:?Set VITE_API_BASE_URL (e.g. https://api.example.com/api/v1)}}"
CLOUDFRONT_DIST_ID="${CLOUDFRONT_DIST_ID:-}"
CLOUDFRONT_DOMAIN="${CLOUDFRONT_DOMAIN:-}"

for cmd in node npm aws; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "ERROR: Required command '$cmd' not found on PATH." >&2
    exit 1
  fi
done

echo "Using Node $(node --version) and npm $(npm --version)"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

cd "$REPO_ROOT/frontend"
npm ci

VITE_API_BASE_URL="$API_URL" REACT_APP_API_BASE_URL="$API_URL" npm run build

if [ ! -f dist/index.html ]; then
  echo "ERROR: dist/index.html was not produced by Vite build." >&2
  exit 1
fi

aws s3 sync dist/ "s3://${FRONTEND_BUCKET}/" --delete \
  --cache-control "public,max-age=31536000,immutable" \
  --exclude "index.html"

aws s3 cp dist/index.html "s3://${FRONTEND_BUCKET}/index.html" \
  --content-type "text/html; charset=utf-8" \
  --cache-control "no-cache,no-store,must-revalidate"

aws s3 ls "s3://${FRONTEND_BUCKET}/index.html" >/dev/null

if [ -n "$CLOUDFRONT_DIST_ID" ]; then
  aws cloudfront create-invalidation \
    --distribution-id "$CLOUDFRONT_DIST_ID" \
    --paths "/index.html" "/"
fi

if [ -n "$CLOUDFRONT_DOMAIN" ]; then
  curl -fsSI "https://${CLOUDFRONT_DOMAIN#https://}"
fi

echo "Frontend deployed to s3://${FRONTEND_BUCKET}/"
