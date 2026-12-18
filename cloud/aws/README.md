# AWS Cloud Infrastructure (`cloud/aws/`)

This directory contains all AWS Infrastructure-as-Code templates, IAM least-privilege policies, S3 security configs, EC2 startup/Nginx units, CloudWatch monitoring rules, and step-by-step deployment guides for the **Multimodal Intelligence Platform**.

> **Important:** No AWS resources are provisioned automatically. Review and run commands manually when ready to deploy.

## Directory Layout

- `infrastructure/template.yaml` — CloudFormation template (Private Artifacts S3 bucket with AES256 & Block Public Access, Frontend S3 bucket, EC2 IAM Role & Instance Profile, EC2 Security Group, CloudWatch Log Group).
- `iam/least-privilege-backend-policy.json` — Scoped S3 (`datasets/*`, `models/*`) and CloudWatch Logs IAM policy.
- `s3/bucket-policy-example.json` — TLS-only (`aws:SecureTransport: false` deny) bucket policy.
- `s3/storage_config.py` — `S3ArtifactLayout` & lazy `boto3` `S3StorageClient` with AES256 uploads.
- `ec2/start_backend.sh` — EC2 startup helper (Docker or virtualenv Uvicorn).
- `ec2/multimodal-backend.service` — Systemd unit for non-Docker EC2 hosting.
- `ec2/nginx.conf` — Nginx reverse proxy with 30 MB upload ceiling and 180s timeout for ML/CV workloads.
- `cloudwatch/monitoring_config.json` — Log group retention, 5xx & ML failure metric filters, and alarm thresholds.
- `deployment/deployment_architecture.md` — Full cost-conscious deployment runbook, CloudFront OAC guide, health checks, and rollback procedures.

## Related Root & Script Files

- `Dockerfile` & `.dockerignore` — Production FastAPI container image.
- `scripts/deployment/deploy_ec2.sh` — EC2 container build, health-check, and rollback script.
- `scripts/deployment/deploy_frontend_s3.ps1` & `scripts/deployment/deploy_frontend_s3.sh` — React production build, S3 sync, and CloudFront cache invalidation.
