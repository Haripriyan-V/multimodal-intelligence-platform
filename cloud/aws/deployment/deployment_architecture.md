# AWS Cloud Deployment Architecture & Runbook

> **Deployment Policy:** No AWS resources have been provisioned automatically. All templates, IAM policies, Dockerfiles, and deployment scripts below are ready for manual execution by the account owner.

---

## 1. Cost-Conscious Initial Architecture

| Layer | Local Development | AWS Production Target | Rationale |
| :--- | :--- | :--- | :--- |
| **React Frontend (`frontend/`)** | Vite Dev Server (`:5173`) | **Amazon S3 (Private) + Amazon CloudFront (OAC)** | Zero server cost, global HTTPS edge caching |
| **FastAPI Backend (`backend/`)** | Uvicorn (`:8000`) | **Amazon EC2** (`t3.medium` or `t3.large`, Docker or systemd + Nginx) | Predictable flat cost; avoids NAT Gateway & ALB charges |
| **Datasets & Models** | `./datasets/` and `./models/` | **Private Amazon S3 Bucket** (`SSE-S3 AES256`, Block Public Access) | Durable artifact storage via `S3StorageClient` |
| **Application Metadata** | `datasets/metadata_registry.json` | **JSON registry** (default) or **PostgreSQL (`STORAGE_BACKEND=database`)** | Avoids mandatory RDS cost on initial demo |
| **IAM & Credentials** | Local `.env` | **EC2 IAM Instance Role (`BackendInstanceProfile`)** | No static `AWS_ACCESS_KEY_ID` on EC2 |
| **Monitoring** | Stdout logs | **Amazon CloudWatch Logs & Alarms** | 30-day retention + 5xx alarm |

---

## 2. Environment Variables for AWS EC2 (`.env` on EC2)

Never commit `.env` to Git. On EC2 (`/opt/multimodal-intelligence-platform/.env`), configure:

```ini
APP_NAME=multimodal-intelligence-platform
APP_ENV=production
DEBUG=false
LOG_LEVEL=INFO

BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
API_V1_PREFIX=/api/v1
SECRET_KEY=<generate-64-char-random-secret>
ENABLE_AUTH=false
ALLOWED_ORIGINS=https://<your-cloudfront-domain>
MAX_UPLOAD_SIZE_MB=25

STORAGE_BACKEND=json
# Optional PostgreSQL (if configured):
# STORAGE_BACKEND=database
# DATABASE_URL=postgresql://user:password@host:5432/multimodal_platform

AWS_REGION=us-east-1
AWS_S3_BUCKET_NAME=<your-artifacts-bucket-name>
AWS_CLOUDWATCH_LOG_GROUP=/multimodal-intelligence-platform/prod/app

# Configure at least one LLM provider key:
OPENAI_API_KEY=<your-rotated-key>
```

> **Security Note:** Do **not** set `AWS_ACCESS_KEY_ID` or `AWS_SECRET_ACCESS_KEY` on EC2. Attach `BackendInstanceProfile` (`cloud/aws/infrastructure/template.yaml`) to the EC2 instance so `boto3` obtains temporary credentials automatically via IMDSv2.

---

## 3. Manual Step-by-Step Deployment Procedure

### Step 1: Deploy Foundation Stack (S3 Buckets, IAM Role, Security Group, CloudWatch)
```bash
aws cloudformation deploy \
  --template-file cloud/aws/infrastructure/template.yaml \
  --stack-name multimodal-platform-dev \
  --parameter-overrides \
    EnvironmentName=dev \
    ArtifactBucketName=multimodal-data-<unique-suffix> \
    FrontendBucketName=multimodal-web-<unique-suffix> \
    AllowedSshCidr=<YOUR_PUBLIC_IP>/32 \
  --capabilities CAPABILITY_NAMED_IAM
```

### Step 2: Launch EC2 Instance & Deploy FastAPI Backend
1. Launch an **Ubuntu 22.04/24.04 EC2 instance** (`t3.medium`, 30 GB gp3 EBS) in a public subnet with:
   - IAM Instance Profile: `multimodal-platform-ec2-profile-dev`
   - Security Group: `BackendSecurityGroupId` from CloudFormation outputs
2. SSH into EC2, install Docker & Nginx, clone your repository to `/opt/multimodal-intelligence-platform`, create `/opt/multimodal-intelligence-platform/.env`, and run:
   ```bash
   chmod +x scripts/deployment/deploy_ec2.sh cloud/aws/ec2/start_backend.sh
   ./scripts/deployment/deploy_ec2.sh deploy main
   ```
3. Configure Nginx reverse proxy (`cloud/aws/ec2/nginx.conf`) at `/etc/nginx/sites-available/multimodal` and enable HTTPS (e.g., Certbot / ACM via CloudFront custom origin).

### Step 3: Build & Upload React Frontend to S3 + CloudFront
1. Create a **CloudFront Distribution** pointing to `FrontendHostingBucket` using **Origin Access Control (OAC)** (keeping the S3 bucket 100% private).
2. Configure **Default Root Object** = `index.html`, and add CloudFront **Custom Error Responses** for HTTP `403` and `404` -> `/index.html` (`200 OK`) for SPA routing.
3. Build and upload the frontend locally:
   ```powershell
   .\scripts\deployment\deploy_frontend_s3.ps1 `
     -FrontendBucket "multimodal-web-<unique-suffix>" `
     -ApiBaseUrl "https://<your-api-domain-or-cloudfront-api>/api/v1" `
     -CloudFrontDistributionId "<DISTRIBUTION_ID>"
   ```

---

## 4. Health Check & Verification Instructions

```bash
# On EC2 or from your workstation:
curl -fsS https://<your-api-domain>/api/v1/health
# Expected JSON:
# {"status":"healthy","app_name":"multimodal-intelligence-platform","environment":"production"}

curl -fsS https://<your-api-domain>/api/v1/datasets
```

---

## 5. Rollback Instructions

### Backend Rollback (EC2)
```bash
# Roll back to a known-good Git commit/tag and restart the Docker container:
./scripts/deployment/deploy_ec2.sh rollback <previous-git-commit-or-tag>
```
If the new container fails its health check during `deploy_ec2.sh`, the script automatically attempts to restore the `:previous` Docker image.

### Frontend Rollback (S3 + CloudFront)
1. Check out the previous stable Git commit locally.
2. Re-run `scripts/deployment/deploy_frontend_s3.ps1` (or `.sh`) to sync the previous `dist/` build and invalidate `/index.html`.
