# AWS Production Readiness Audit Report — Multimodal Intelligence Platform

**Audit Date:** 2026-12-22  
**Branch:** `feature/s3-storage-integration` (base commit `205c98a`)  
**Target AWS Region / Stack:** `ap-south-1` / `multimodal-platform-dev` (`CREATE_COMPLETE`)  
**Phase Status:** **PHASE 1 COMPLETED** (Read-only audit; no application code modified)

---

## 1. Executive Summary

The repository already contains a complete FastAPI backend, React/Vite frontend, six integrated AI/ML modules, an offline-tested `DatasetStorageBackend` (`local` + `s3` with `datasets/cache/`), JSON & SQLAlchemy metadata persistence, and provisioned AWS foundation resources (`mip-data-dev-494452560450-ap-south-1`, `mip-web-dev-494452560450-ap-south-1`, CloudFront `E3X3ZRMH4A2XC`, `sg-017b4ccbdcd579fc5`, IAM role/instance profile, and CloudWatch Log Group).

Before deploying to live AWS EC2 for multi-user or demonstration reliability, **specific reliability, concurrency, persistence, and HTTPS gaps** identified below in `dataset_service.py`, `metadata_store.py`, `sql_store.py`, `settings.py`, and EC2/HTTPS provisioning must be resolved and pushed cleanly from Git.

---

## 2. Inventory & Status Breakdown

### A. What Is Already Completed

| Component | Exact Files / Resources Inspected | Verified State |
| :--- | :--- | :--- |
| **Storage Abstraction (`local` & `s3`)** | `backend/storage/base.py`, `local_storage.py`, `s3_storage.py`, `__init__.py` | Supports `DATASET_STORAGE_BACKEND=local\|s3`, AES256 `put_object`, atomic temp-file local caching (`datasets/cache/{raw,processed}`), path traversal blocking (`parse_dataset_id`, `sanitize_filename`, `validate_trusted_s3_key`), sample dataset protection, and HTTP `404`/`503` error translation (`error_handler.py`). |
| **Downstream AI/ML Integration** | `analysis_service.py`, `ml_service.py`, `decision_service.py`, `multimodal_service.py`, `ai_modules_service.py` | All read calls route through `resolve_dataset_local_path()`; `clean_and_save_dataset()` writes `processed:` CSVs through `DatasetStorageBackend`. |
| **API & Frontend Connectivity** | `backend/api/routes/`, `cors.py`, `auth.py`, `frontend/src/services/api.js`, `frontend/package.json` | Health checks (`/health`, `/api/v1/health`), opt-in HS256 JWT auth, strict production CORS (`allowed_origins` only when `APP_ENV != development`), Vite build reads `VITE_API_BASE_URL` with trailing-slash normalization and zero hardcoded `localhost` elsewhere in `frontend/src/`. |
| **Container & Reverse Proxy** | `Dockerfile`, `.dockerignore`, `cloud/aws/ec2/nginx.conf`, `scripts/deployment/deploy_ec2.sh`, `deploy_frontend_s3.ps1` | Non-root `appuser`, CPU PyTorch wheels, `127.0.0.1:8000` Docker binding, `--restart unless-stopped`, Nginx `30M` upload limit & `180s` timeouts, PowerShell S3/CloudFront deploy script. |
| **AWS Core Infrastructure** | `cloud/aws/infrastructure/template.yaml` + deployed `multimodal-platform-dev` | Private encrypted S3 buckets, CloudFront `E3X3ZRMH4A2XC` (`https://d1a1bx16kaw1db.cloudfront.net`) with OAC, Security Group `sg-017b4ccbdcd579fc5` (`80`, `443`, `/32` SSH, no `8000`), IAM instance profile (`AmazonSSMManagedInstanceCore`, scoped S3 & CloudWatch Logs). |
| **Automated Baseline Tests** | `tests/` | Prior baseline reported `52 passed, 1 warning` (`45` original + `7` storage/compatibility tests with mocked S3); needs re-run after upcoming Phase 2–6 fixes. |

### B. What Is Partially Implemented (Needs Hardening in Phases 2–5)

1. **`backend/services/dataset_service.py` & `analysis_service.py`:**
   - Timestamp uses 1-second precision (`%Y%m%d_%H%M%S`): two uploads or clean operations for the same base filename within 1 second overwrite the same `dataset_id` / S3 key.
   - `await file.read()` buffers full uploads in memory (bounded by `MAX_UPLOAD_SIZE_MB=25`, safe with `--workers 1` and >= 2 GB RAM, risky under smaller EC2 memory).
2. **`backend/database/metadata_store.py` (JSON Store):**
   - `_write()` uses direct `write_text()` instead of temp-file + `os.replace()` (non-atomic write risk on crash).
   - `_read()` catches any JSON error and silently returns empty `{"datasets": {}, ...}` (can wipe all metadata on the next write instead of backing up the corrupt file and surfacing an error).
   - No `threading.Lock` protecting concurrent read-modify-write calls.
   - `get_metadata_store()` silently falls back from SQL (`SqlMetadataStore`) to local JSON if database initialization fails, even in `APP_ENV=production`.
3. **`backend/database/sql_store.py` (SQLAlchemy Store):**
   - No explicit `session.rollback()` / structured logging wrapper on commit errors.
   - `list_decision_reports()` uses `limit=25` on read while accumulating unbounded rows (unlike JSON's 25-item cap).
   - Uses `Base.metadata.create_all()` only; no Alembic migrations if schema evolves later.
4. **`backend/config/settings.py` & `.env.example`:**
   - Metadata store still reads `STORAGE_BACKEND` (ambiguous next to `DATASET_STORAGE_BACKEND`); supporting `METADATA_STORAGE_BACKEND` (with `STORAGE_BACKEND` fallback) clarifies production config.
   - `deploy_ec2.sh` defaults `AWS_REGION` to `us-east-1` unless overridden on EC2 (`ap-south-1` required).
5. **`.dockerignore` & `cloud/aws/cloudwatch/monitoring_config.json`:**
   - `.dockerignore` excludes `datasets/raw/*` and `datasets/processed/*` but does not explicitly exclude `datasets/cache/*`.
   - `monitoring_config.json` documents `/multimodal-intelligence-platform/app` (`30` days), whereas the CloudFormation stack uses `/multimodal-intelligence-platform/dev/app` (`14` days) and alarms are not provisioned yet.

### C. What Is Missing Before Production Launch

1. **Public Backend HTTPS Endpoint (Mixed-Content Blocker):**
   - CloudFront serves the frontend on `https://d1a1bx16kaw1db.cloudfront.net`. Calling `http://<ec2-ip>` from an HTTPS frontend is blocked by browsers (`Mixed Content`). A domain/subdomain `A` record + Let's Encrypt Certbot TLS (`443`) on EC2 Nginx (or HTTPS reverse-proxy endpoint) is mandatory before building `frontend/dist/`.
2. **Provisioned EC2 Compute & Host `.env`:**
   - EC2 instance (`t3.small` or `t3.medium` with `20–30 GB gp3` EBS and `2 GB` swap recommended), `BackendInstanceProfile`, and `BackendSecurityGroupId` (`sg-017b4ccbdcd579fc5`) have not yet been launched/attached.
3. **Production PostgreSQL (Optional/Recommended for Multi-User Concurrency):**
   - Either keep single-worker SQLite/JSON on mounted EBS (`/opt/multimodal-intelligence-platform/datasets/`) or connect PostgreSQL via `DATABASE_URL`.
4. **S3 Persistence Beyond Datasets:**
   - Trained ML models (`models/trained/`, `models/model_configs/`), FAISS RAG stores (`datasets/rag_store/`), and JSON metadata (`metadata_registry.json`) stay on local EC2 EBS rather than syncing to S3.
5. **Committed Code on Target Git Branch:**
   - Uncommitted work sits on `feature/s3-storage-integration` (base `205c98a`); must be committed and pushed before `deploy_ec2.sh` pulls from GitHub.
6. **Live AWS Smoke Tests & Frontend S3 Deployment:**
   - Deploying `frontend/dist` to `mip-web-dev-494452560450-ap-south-1`, invalidating `E3X3ZRMH4A2XC`, and running live end-to-end tests from EC2 against `mip-data-dev-494452560450-ap-south-1`.

---

## 3. Security Findings & Confirmed Risks

| Severity | Finding | Current State / Remediation |
| :--- | :--- | :--- |
| **High (Blocker)** | **HTTP-only EC2 blocks HTTPS CloudFront frontend** | Browsers block mixed HTTP API calls from `https://d1a1bx16kaw1db.cloudfront.net`; attach API domain + Certbot TLS on EC2 before frontend build. |
| **Medium** | **Silent SQL -> JSON fallback in `metadata_store.py`** | Misconfigured `DATABASE_URL` in production silently writes to local JSON instead of failing fast; fail explicitly in `APP_ENV=production` when DB backend fails. |
| **Medium** | **Non-atomic JSON write + silent empty read on corruption** | Concurrent requests or crash during `write_text()` can lose `metadata_registry.json`; add lock + atomic temp replace + `.corrupt` backup. |
| **Medium** | **Same-second upload filename collision** | `%Y%m%d_%H%M%S` timestamps can collide in 1s; append 8-char UUID hex in `dataset_service.py` & `analysis_service.py`. |
| **Low** | **EC2 Memory OOM Risk on `t2.micro` / `t3.micro`** | PyTorch + Transformers + YOLOv8 + Pandas exceed 1 GB RAM; deploy on `t3.small` (2 GB + 2 GB swap) or `t3.medium` (4 GB). |
| **Verified OK** | **Secrets, IAM, Bucket Privacy, Ports, Path Traversal** | `.env` gitignored; no keys in `frontend/` or repo; S3 buckets private & encrypted; SG exposes only `80`/`443` (+ optional `/32` SSH); port `8000` bound to `127.0.0.1` only. |

---

## 4. Prioritized Deployment Blockers

1. **[Code — Phase 2/3]** Fix same-second dataset ID uniqueness, atomic/locked JSON metadata persistence (with corrupt backup, no silent production DB fallback), SQL transaction rollback handling, and `METADATA_STORAGE_BACKEND` config clarity (`settings.py`).
2. **[Testing — Phase 7]** Add missing unit/database/concurrency tests (JSON corruption, SQLite CRUD, duplicate same-second uploads, partial cleanup) and verify all tests pass locally.
3. **[Git]** Safely review and push verified changes on `feature/s3-storage-integration` (or merged to `main`) so EC2 can pull them (keeping `aws-deployment-backup.patch` locally).
4. **[AWS EC2 — Phase 9]** Launch EC2 (`ap-south-1`, `sg-017b4ccbdcd579fc5`, `multimodal-platform-ec2-profile-dev`), configure swap, set `.env` (`chmod 600`), run `deploy_ec2.sh`, verify real IAM S3 access to `mip-data-dev-494452560450-ap-south-1`.
5. **[HTTPS & CDN — Phase 10]** Configure DNS + Certbot HTTPS on Nginx (`443`), run `deploy_frontend_s3.ps1` with `-ApiBaseUrl "https://<api-domain>/api/v1"`, upload to `mip-web-dev-494452560450-ap-south-1`, invalidate CloudFront `E3X3ZRMH4A2XC`.

---

## 5. What Can Safely Remain Unchanged

- Core AI module implementations under `ai_modules/` (Data Science, ML, NLP, CV, GenAI/RAG, Decision Support, Multimodal Orchestrator).
- React UI pages and components (`frontend/src/`) and API routes/response schemas (`backend/api/routes/`, `backend/api/schemas/`).
- CloudFormation stack `multimodal-platform-dev` (`cloud/aws/infrastructure/template.yaml`) and existing provisioned buckets/CloudFront/SG/IAM role (`CREATE_COMPLETE`).
- Existing 6 AWS deployment changes and `aws-deployment-backup.patch`.

---

## 6. Proposed Implementation Plan (Phases 2–11)

- **Phase 2 (Dataset Storage Fixes):** Add short UUID suffix (`<stem>_<ts>_<uid8><ext>`) in `dataset_service.py` and `analysis_service.py`; verify upload cleanup on both Pandas failure and metadata failure; ensure `S3DatasetStorage` cache cleanup & `.dockerignore` excludes `datasets/cache/*`.
- **Phase 3 (Metadata Database Hardening):** Add `METADATA_STORAGE_BACKEND` alias in `settings.py` (preserving `STORAGE_BACKEND` backward compatibility); add `threading.Lock` + temp-file `os.replace()` + corrupt JSON backup in `metadata_store.py`; fail fast in `APP_ENV=production` when SQL init fails; add rollback/error handling and capped retention parity in `sql_store.py`.
- **Phase 4–6 (Security, Config & AI Compatibility Verification):** Audit `deploy_ec2.sh` / `.env.example` env alignment (`ap-south-1`, `AWS_S3_BUCKET_NAME`, `ALLOWED_ORIGINS=https://d1a1bx16kaw1db.cloudfront.net`); verify all 6 AI modules work against cached S3 paths and return clean HTTP errors when unconfigured/failed.
- **Phase 7 (Testing):** Expand `tests/unit/test_dataset_storage.py` + `tests/unit/test_metadata_store.py` (same-second uniqueness, atomic/corrupt JSON, SQLite CRUD, concurrent writes, mocked S3 upload/metadata rollback) and run full `pytest`.
- **Phase 8–11 (Manual EC2 Deploy, HTTPS, S3 Frontend Upload, Monitoring & Live E2E Check):** Execute ordered AWS deployment steps with cost-conscious guardrails (`t3.small`/`t3.medium`, stop-when-idle option, CloudWatch billing alarm).
