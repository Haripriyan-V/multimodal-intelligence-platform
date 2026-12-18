# AWS Deployment Guide (Step-by-Step)

This guide gives the exact Windows PowerShell and Linux EC2 commands to deploy **Multimodal Intelligence Platform** on AWS in execution order.

> **Important:** Do not store real secrets in Git, and ensure the backend exposes HTTPS (via Nginx + domain/Certbot) before connecting the HTTPS CloudFront frontend so browsers do not block API requests due to mixed-content rules.

---

## Step 1: Validate & Deploy CloudFormation Infrastructure (Windows PowerShell)

Run from the repository root after authenticating AWS CLI (`aws configure` or `aws sso login`):

```powershell
# Optional: detect your current public IP for SSH restriction
$MyIp = (Invoke-RestMethod -Uri "https://checkip.amazonaws.com").Trim()
$AllowedSshCidr = "$MyIp/32"

# 1. Validate CloudFormation syntax
aws cloudformation validate-template `
  --template-body file://cloud/aws/infrastructure/template.yaml

# 2. Deploy infrastructure stack (unique S3 bucket names auto-generated)
aws cloudformation deploy `
  --stack-name multimodal-platform-prod `
  --template-file cloud/aws/infrastructure/template.yaml `
  --capabilities CAPABILITY_NAMED_IAM `
  --parameter-overrides `
    ProjectName=multimodal-intelligence-platform `
    EnvironmentName=prod `
    AllowedSshCidr=$AllowedSshCidr `
    CloudFrontPriceClass=PriceClass_100

# 3. Inspect stack outputs
aws cloudformation describe-stacks `
  --stack-name multimodal-platform-prod `
  --query "Stacks[0].Outputs" `
  --output table
```

Record these output values:
- `ArtifactBucketName`
- `FrontendBucketName`
- `CloudFrontDistributionId`
- `CloudFrontDomainName` / `FrontendUrl`
- `LogGroupName`
- `BackendInstanceProfileName`
- `BackendSecurityGroupId`

---

## Step 2: Launch the EC2 Instance Manually

Launch a single EC2 instance (e.g., **Ubuntu 24.04 LTS** or **Amazon Linux 2023**, `t3.small` or `t3.medium`, 20–30 GB gp3 root volume for Docker + PyTorch/spaCy weights) in the AWS Console (or CLI) using the CloudFormation outputs:
1. **IAM instance profile:** Attach `BackendInstanceProfileName` (from Stack Outputs).
2. **Security group:** Attach `BackendSecurityGroupId` (from Stack Outputs).
3. **Key pair:** Select your EC2 SSH key pair (or connect via EC2 Instance Connect / SSM).
4. Point an `A` DNS record (e.g., `api.yourdomain.com`) to the EC2 public IPv4 address so Nginx can obtain a free Let's Encrypt HTTPS certificate.

---

## Step 3: Deploy the FastAPI Backend on EC2 (Linux EC2 Shell)

Connect to EC2 over SSH, then prepare the application directory and production `.env`:

```bash
# 1. Create app directory and clone repository
sudo mkdir -p /opt/multimodal-intelligence-platform
sudo chown -R "$USER:$USER" /opt/multimodal-intelligence-platform
git clone https://github.com/Haripriyan-V/multimodal-intelligence-platform.git /opt/multimodal-intelligence-platform
cd /opt/multimodal-intelligence-platform

# 2. Create production .env from template (never commit this file)
cp .env.example .env
chmod 600 .env
```

Edit `/opt/multimodal-intelligence-platform/.env` (for example with `nano .env`) and configure:

```ini
APP_ENV=production
DEBUG=false
SECRET_KEY=<paste-a-strong-random-32-byte-secret>
ALLOWED_ORIGINS=https://<CloudFrontDomainName>
MAX_UPLOAD_SIZE_MB=25
STORAGE_BACKEND=s3
AWS_REGION=us-east-1
AWS_S3_BUCKET_NAME=<ArtifactBucketName>
AWS_CLOUDWATCH_LOG_GROUP=/multimodal-intelligence-platform/prod/app
USE_AWSLOGS=false
# Set at least one LLM credential below if using Generative AI:
GEMINI_API_KEY=<your-rotated-key>
```

> Leave `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` unset on EC2 so `boto3` automatically uses the attached `BackendInstanceProfile`.

Run the automated Docker build, health check, and startup script:

```bash
chmod +x scripts/deployment/deploy_ec2.sh cloud/aws/ec2/start_backend.sh
./scripts/deployment/deploy_ec2.sh deploy main
```

To enable Docker streaming directly to CloudWatch Logs (optional; ensure `AWS_CLOUDWATCH_LOG_GROUP` matches `LogGroupName` from Stack Outputs):

```bash
USE_AWSLOGS=true \
AWS_REGION=us-east-1 \
AWS_CLOUDWATCH_LOG_GROUP=/multimodal-intelligence-platform/prod/app \
./scripts/deployment/deploy_ec2.sh deploy main
```

Verify Docker and health locally on EC2:

```bash
docker ps
curl -fsS http://127.0.0.1:8000/api/v1/health
```

---

## Step 4: Configure Nginx Reverse Proxy & HTTPS on EC2 (Linux EC2 Shell)

Install Nginx and configure `cloud/aws/ec2/nginx.conf`:

```bash
# Ubuntu / Debian
sudo apt-get update -y && sudo apt-get install -y nginx certbot python3-certbot-nginx
sudo cp /opt/multimodal-intelligence-platform/cloud/aws/ec2/nginx.conf /etc/nginx/sites-available/multimodal-platform
sudo ln -sf /etc/nginx/sites-available/multimodal-platform /etc/nginx/sites-enabled/multimodal-platform
sudo rm -f /etc/nginx/sites-enabled/default

# Update server_name with your API domain (or EC2 public IP for HTTP-only check)
sudo nano /etc/nginx/sites-available/multimodal-platform

# Validate and reload Nginx
sudo nginx -t
sudo systemctl enable --now nginx
sudo systemctl reload nginx
```

Enable HTTPS with Let's Encrypt (recommended once DNS `A` record resolves to EC2):

```bash
sudo certbot --nginx -d api.yourdomain.com
sudo nginx -t
sudo systemctl reload nginx
curl -fsS https://api.yourdomain.com/api/v1/health
```

> Note: On Amazon Linux 2023, install Nginx into `/etc/nginx/conf.d/multimodal-platform.conf` instead of `/etc/nginx/sites-available/`.

---

## Step 5: Build & Deploy the React/Vite Frontend (Windows PowerShell)

Run `scripts/deployment/deploy_frontend_s3.ps1` from Windows PowerShell to build `frontend/dist/`, upload assets to the private S3 frontend bucket, set cache headers, and invalidate CloudFront:

```powershell
.\scripts\deployment\deploy_frontend_s3.ps1 `
  -FrontendBucket "<FrontendBucketName>" `
  -ApiBaseUrl "https://api.yourdomain.com/api/v1" `
  -CloudFrontDistributionId "<CloudFrontDistributionId>" `
  -CloudFrontDomain "<CloudFrontDomainName>"
```

Wait 1–2 minutes for the CloudFront invalidation to complete, then open `FrontendUrl` (`https://<CloudFrontDomainName>`) in your browser and verify all modules work end-to-end.

---

## Rollback Commands (EC2)

If a new backend deployment has an issue:

```bash
cd /opt/multimodal-intelligence-platform
./scripts/deployment/deploy_ec2.sh rollback <previous_commit_or_tag>
```
