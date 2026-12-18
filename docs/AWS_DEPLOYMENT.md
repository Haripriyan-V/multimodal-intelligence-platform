# AWS Deployment Guide (Manual Execution Runbook)

> **Important:** No AWS resources have been created or modified automatically. Every AWS CLI command below is prepared for you to review and run manually after account approval.

---

## 1. Prerequisites

1. An AWS account with permissions to create S3 buckets, CloudFront distributions, IAM roles, Security Groups, CloudWatch Log Groups, and EC2 instances.
2. Locally installed tools:
   - AWS CLI v2 (`aws --version`, configured via `aws configure`)
   - Node.js 18+ and npm (`node --version`, `npm --version`)
   - PowerShell 5.1+ (Windows) or Bash (macOS/Linux)
3. Rotate all secrets from `.env` before deploying to AWS.

---

## 2. Step-by-Step Deployment

### Step 1: Deploy Foundation Infrastructure (CloudFormation)

Run from the repository root (replace `<UNIQUE>` and `<YOUR_PUBLIC_IP>`):

```powershell
aws cloudformation deploy `
  --template-file cloud/aws/infrastructure/template.yaml `
  --stack-name multimodal-platform-dev `
  --parameter-overrides `
    EnvironmentName=dev `
    ArtifactBucketName=multimodal-data-<UNIQUE> `
    FrontendBucketName=multimodal-web-<UNIQUE> `
    AllowedSshCidr=<YOUR_PUBLIC_IP>/32 `
  --capabilities CAPABILITY_NAMED_IAM
```

Inspect stack outputs (save `CloudFrontDistributionId`, `CloudFrontDomainName`, `FrontendUrl`, `BackendInstanceProfileName`, `BackendSecurityGroupId`):

```powershell
aws cloudformation describe-stacks `
  --stack-name multimodal-platform-dev `
  --query "Stacks[0].Outputs" `
  --output table
```

### Step 2: Provision EC2 Compute Instance (Separate Manual Step)

EC2 is intentionally provisioned separately from the CloudFormation stack so you control exact instance type, start/stop schedule, and student budget.

1. In **AWS Console -> EC2 -> Launch Instance**:
   - **OS:** Ubuntu Server 24.04 LTS (or 22.04 LTS)
   - **Instance Type:** `t3.medium` (4 GB RAM recommended for PyTorch/YOLOv8/FAISS CPU inference; `t3.small` for lightweight tabular/API testing)
   - **Storage:** 25–30 GB gp3 EBS
   - **IAM Instance Profile:** `multimodal-platform-ec2-profile-dev` (from Stack Output)
   - **Security Group:** `BackendSecurityGroupId` (from Stack Output — allows 80/443 and your restricted SSH CIDR; port 8000 is **not** exposed publicly)
2. SSH into your EC2 instance and prepare `/opt/multimodal-intelligence-platform/.env`:
   ```bash
   sudo mkdir -p /opt/multimodal-intelligence-platform
   sudo chown -R ubuntu:ubuntu /opt/multimodal-intelligence-platform
   git clone https://github.com/Haripriyan-V/multimodal-intelligence-platform.git /opt/multimodal-intelligence-platform
   cp /opt/multimodal-intelligence-platform/.env.example /opt/multimodal-intelligence-platform/.env
   chmod 600 /opt/multimodal-intelligence-platform/.env
   nano /opt/multimodal-intelligence-platform/.env
   ```
   Set in `.env` on EC2:
   - `APP_ENV=production`
   - `DEBUG=false`
   - `SECRET_KEY=<64-char random hex>`
   - `ALLOWED_ORIGINS=https://<CloudFrontDomainName>`
   - `AWS_S3_BUCKET_NAME=multimodal-data-<UNIQUE>`
   - At least one LLM provider key (e.g., `GEMINI_API_KEY` or `OPENAI_API_KEY`)
   - Do **not** put `AWS_ACCESS_KEY_ID` or `AWS_SECRET_ACCESS_KEY` in `.env` (EC2 uses its IAM Instance Profile!).
3. Build and start the Dockerized FastAPI backend:
   ```bash
   cd /opt/multimodal-intelligence-platform
   chmod +x scripts/deployment/deploy_ec2.sh
   ./scripts/deployment/deploy_ec2.sh deploy main
   ```
4. Configure Nginx reverse proxy (`80/443 -> 127.0.0.1:8000`):
   ```bash
   sudo apt-get install -y nginx
   sudo cp cloud/aws/ec2/nginx.conf /etc/nginx/sites-available/multimodal
   sudo ln -sf /etc/nginx/sites-available/multimodal /etc/nginx/sites-enabled/multimodal
   sudo rm -f /etc/nginx/sites-enabled/default
   sudo nginx -t && sudo systemctl restart nginx
   ```
   *(Attach an HTTPS certificate via Certbot if using a custom domain, or terminate TLS via CloudFront custom origin in front of EC2.)*

### Step 3: Build & Deploy React/Vite Frontend to S3 + CloudFront

From your local workstation:

```powershell
.\scripts\deployment\deploy_frontend_s3.ps1 `
  -FrontendBucket "multimodal-web-<UNIQUE>" `
  -ApiBaseUrl "https://<YOUR_HTTPS_API_DOMAIN>/api/v1" `
  -CloudFrontDistributionId "<CloudFrontDistributionId>" `
  -CloudFrontDomain "<CloudFrontDomainName>"
```

---

## 3. Verification & Rollback Commands

```bash
# Verify backend locally on EC2
curl -fsS http://127.0.0.1:8000/api/v1/health
curl -fsS http://127.0.0.1:8000/api/v1/datasets

# Verify via HTTPS domain
curl -fsS https://<YOUR_HTTPS_API_DOMAIN>/api/v1/health

# Roll back EC2 backend to a previous commit/tag
./scripts/deployment/deploy_ec2.sh rollback <git-tag-or-commit>
```

---

## 4. Cost & Free-Tier Considerations (Student Budget)

| AWS Service | Free Tier / Pricing Notes | Cost-Saving Guardrail |
| :--- | :--- | :--- |
| **Amazon S3** | 5 GB Standard storage, 20,000 GET, 2,000 PUT free for 12 months (new accounts) | Both buckets are private; datasets/models use standard tier only |
| **Amazon CloudFront** | Always-free tier includes 1 TB data transfer out/month & 10M HTTP/HTTPS requests | Template defaults to `PriceClass_100` (cheapest edge regions) |
| **Amazon EC2** | `t2.micro`/`t3.micro` (750 hrs/mo for 12 mos), **not** enough RAM for PyTorch+YOLO; `t3.medium` is ~$0.0416/hr (~$30/mo if left 24/7) | **Stop the EC2 instance** when not presenting/testing to pay only ~$0.08/GB-mo for EBS |
| **CloudWatch Logs** | 5 GB ingestion + 5 GB archiving free/month | Log group retention capped at `30` days |
| **Avoided Services** | NAT Gateway (~$32+/mo), ALB (~$16+/mo), RDS (~$15+/mo) | Intentionally omitted to keep initial project cost near zero |
