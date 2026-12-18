# Security Hardening Checklist

This checklist reflects verified controls in the repository and mandatory operational actions prior to live AWS deployment.

---

## 1. Credentials & Secrets Hygiene
- [x] `.env` is listed in `.gitignore` and excluded from Docker builds via `.dockerignore`.
- [x] Frontend (`frontend/src/`) contains zero API keys or AWS secrets; only `VITE_API_BASE_URL` / `REACT_APP_API_BASE_URL` is embedded at build time.
- [x] `S3StorageClient` (`cloud/aws/s3/storage_config.py`) uses IAM role credentials via `boto3` default credential chain (no hardcoded AWS keys).
- [ ] **Manual Action Required:** Rotate any credentials in your local `.env` before production rollout, and generate a strong random `SECRET_KEY` on EC2.

## 2. Network, Transport & Perimeter Controls
- [x] `cloud/aws/infrastructure/template.yaml` does **not** open SSH (`22`) to `0.0.0.0/0` by default (`AllowedSshCidr` defaults to `''` and uses `EnableSshIngress` condition).
- [x] FastAPI development/container port `8000` is **not** exposed in `BackendSecurityGroup` and is bound to `127.0.0.1:8000` in `deploy_ec2.sh`.
- [x] CloudFront enforces `ViewerProtocolPolicy: redirect-to-https`.
- [x] Both S3 buckets enforce `PublicAccessBlockConfiguration` (`true` on all 4 flags), SSE-S3 `AES256` encryption, and `aws:SecureTransport: false` Deny policies.

## 3. Application & API Hardening
- [x] Origin-restricted CORS (`backend/api/middleware/cors.py`): wildcard localhost regex is disabled when `APP_ENV=production`; only `ALLOWED_ORIGINS` are permitted.
- [x] Consistent upload size enforcement (`MAX_UPLOAD_SIZE_MB`, HTTP `413`) across dataset, NLP, image, video, RAG, and multimodal uploads.
- [x] Filename sanitization & path traversal prevention (`backend/utils/file_manager.py`).
- [x] Global exception handler (`backend/api/middleware/error_handler.py`) masks unhandled 500 tracebacks from HTTP responses.
- [x] Optional HS256 Bearer JWT authentication (`ENABLE_AUTH=true`) available for multi-user or public deployments.
- [x] Non-root container user (`appuser`) configured in `Dockerfile`.
