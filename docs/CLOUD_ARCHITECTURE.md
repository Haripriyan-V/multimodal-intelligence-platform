# Cloud Architecture Specification

**Platform:** An Integrated AI-Powered Multimodal Intelligence and Decision Support Platform

---

## 1. Production AWS Topology

```text
User Browser (HTTPS)
   │
   ├──▶ Amazon CloudFront (HTTPS + Origin Access Control)
   │       └──▶ Private Amazon S3 Frontend Bucket (dist/ SPA)
   │
   └──▶ HTTPS (Nginx Reverse Proxy on Amazon EC2)
           └──▶ FastAPI Container (127.0.0.1:8000, Docker)
                   ├──▶ AI Modules (Data Science, ML, NLP, CV, GenAI/RAG, Decision Support)
                   ├──▶ External LLM APIs (Gemini / OpenAI / Groq / OpenRouter / HuggingFace)
                   ├──▶ Private Amazon S3 Artifacts Bucket (datasets/*, models/* via IAM Role)
                   └──▶ Amazon CloudWatch Logs & Metric Alarms
```

---

## 2. Component Responsibilities

1. **CloudFront + Private S3 Frontend Origin (`FrontendHostingBucket`, `FrontendOriginAccessControl`):**
   - Serves the compiled React/Vite bundle (`frontend/dist/`) over HTTPS with HTTP-to-HTTPS redirect.
   - S3 Block Public Access is enabled across all four controls; CloudFront accesses objects exclusively via SigV4 Origin Access Control (OAC) bucket policy.
   - Custom error responses map HTTP `403` and `404` to `/index.html` (`200`) for SPA routing.
2. **EC2 Compute + Nginx + Dockerized FastAPI (`BackendSecurityGroup`, `BackendInstanceProfile`):**
   - FastAPI runs inside a non-root Python 3.11-slim Docker container bound to `127.0.0.1:8000`.
   - Nginx handles reverse proxying on ports `80`/`443` with `client_max_body_size 30M` and `proxy_read_timeout 180s` for CV/ML workloads.
   - Automatic restarts (`--restart unless-stopped`) and Docker `HEALTHCHECK` monitor `/api/v1/health`.
3. **Private Artifacts S3 Storage (`PlatformArtifactsBucket`, `S3StorageClient`):**
   - Versioning + SSE-S3 (`AES256`) encryption + TLS-only bucket policy (`aws:SecureTransport: false` denied).
   - Scoped IAM role permits `s3:GetObject`, `s3:PutObject`, `s3:DeleteObject` strictly under `datasets/*` and `models/*`.
4. **Metadata Persistence (`MetadataStore` / `SqlMetadataStore`):**
   - Uses local JSON persistence (`datasets/metadata_registry.json`) by default to avoid mandatory RDS costs during initial academic demonstrations, while supporting PostgreSQL/SQLite via SQLAlchemy (`STORAGE_BACKEND=database`).
5. **Observability (`ApplicationLogGroup`, `monitoring_config.json`):**
   - Structured logs with 30-day retention, 5xx error metric filter, and ML training failure metric filter.
