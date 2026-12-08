# AWS Cloud Deployment Blueprint (Future Deployment Guide)

> **Note:** No AWS resources have been provisioned. These files define the target cloud architecture ready for deployment after explicit approval.

## 1. Target Component Mapping

| Layer | Local Development | AWS Target Service |
| :--- | :--- | :--- |
| React Frontend (`frontend/`) | Vite Dev Server (`:5173`) | Amazon S3 + Amazon CloudFront (or Amplify) |
| FastAPI Backend (`backend/`) | Uvicorn (`:8000`) | Amazon EC2 / AWS App Runner / Amazon ECS Fargate |
| Datasets & Trained Models | `./datasets/` and `./models/` | Amazon S3 (`datasets/*`, `models/*`) via `S3StorageClient` |
| Metadata Registry | `datasets/metadata_registry.json` | Amazon RDS (PostgreSQL) |
| Access Control | Local `.env` | AWS IAM Role (no static keys on compute instances) |
| Observability | Stdout Structured Logs | Amazon CloudWatch Logs & Metric Alarms |

## 2. Security Checklist Before Deployment

1. Never commit `.env` or static `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` values.
2. Prefer IAM instance/task roles (`BackendServiceRole` in `infrastructure/template.yaml`) over long-lived access keys.
3. Enforce S3 Block Public Access, SSE-S3 encryption, and TLS-only bucket policy (`s3/bucket-policy-example.json`).
4. Restrict CORS `ALLOWED_ORIGINS` to the deployed HTTPS frontend domain.
5. Configure CloudWatch `Api5xxErrorCount` and latency alarms (`cloudwatch/monitoring_config.json`).
