# AWS Deployment Checklist

Use this checklist before, during, and after manually deploying the **Multimodal Intelligence Platform** to AWS.

## 1. Pre-Deployment Security & Repo Checks

- [ ] Verify `.env` is ignored by `.gitignore` and never staged or committed to Git.
- [ ] Rotate any previously shared API keys or secrets before placing them in EC2 `.env`.
- [ ] Generate a strong random `SECRET_KEY` (e.g., 32+ bytes hex/random string).
- [ ] Prepare production `.env` values without committing them: `APP_ENV=production`, `DEBUG=false`, `ALLOWED_ORIGINS=https://<cloudfront-domain>`, `STORAGE_BACKEND=s3`, `AWS_S3_BUCKET_NAME=<ArtifactBucketName>`, and at least one GenAI credential (`GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, or `HUGGINGFACE_API_TOKEN`).
- [ ] Confirm `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` are **not** placed in EC2 `.env` when using the EC2 IAM Instance Profile (`BackendInstanceProfile`).

## 2. CloudFormation Stack Verification

- [ ] Validate `cloud/aws/infrastructure/template.yaml` via `aws cloudformation validate-template`.
- [ ] Deploy the stack with `CAPABILITY_NAMED_IAM`.
- [ ] Leave `ArtifactBucketName` and `FrontendBucketName` blank unless using custom globally unique names.
- [ ] Set `AllowedSshCidr` strictly to `<your-public-ip>/32` (never `0.0.0.0/0`), or leave blank to use SSM Session Manager.
- [ ] Record CloudFormation Outputs: `ArtifactBucketName`, `FrontendBucketName`, `CloudFrontDistributionId`, `CloudFrontDomainName`, `FrontendUrl`, `LogGroupName`, `BackendInstanceProfileName`, `BackendSecurityGroupId`.

## 3. EC2 & Nginx Backend Verification

- [ ] Launch EC2 (Ubuntu 22.04/24.04 or Amazon Linux 2023) with `BackendInstanceProfileName` and `BackendSecurityGroupId` attached.
- [ ] Confirm security group opens only ports `80`/`443` publicly (plus port `22` only for your `/32` CIDR if enabled); confirm port `8000` is **not** exposed publicly.
- [ ] Populate `/opt/multimodal-intelligence-platform/.env` with `chmod 600`.
- [ ] Run `./scripts/deployment/deploy_ec2.sh deploy main` and verify `docker ps`, `--restart unless-stopped`, `http://127.0.0.1:8000/api/v1/health`, and `http://127.0.0.1:8000/api/v1/datasets`.
- [ ] Copy `cloud/aws/ec2/nginx.conf`, set your API domain/IP in `server_name`, run `sudo nginx -t`, and reload Nginx.
- [ ] Configure HTTPS via Certbot (recommended with a domain pointing to EC2) so CloudFront HTTPS frontend traffic does not hit mixed-content errors.
- [ ] Test public API health endpoint over HTTPS (`https://<api-domain>/api/v1/health`).

## 4. Frontend S3 + CloudFront Verification

- [ ] Run `scripts/deployment/deploy_frontend_s3.ps1` with `-FrontendBucket`, `-ApiBaseUrl "https://<api-domain>/api/v1"`, `-CloudFrontDistributionId`, and `-CloudFrontDomain`.
- [ ] Confirm `dist/index.html` uploaded with `no-cache,no-store,must-revalidate` and hashed assets uploaded with `public,max-age=31536000,immutable`.
- [ ] Open `FrontendUrl` (`https://<CloudFrontDomainName>`) in a browser and confirm:
  - [ ] Deep routes (e.g., `/computer-vision`, `/genai`) reload cleanly without S3 403/404 errors.
  - [ ] Browser DevTools Console shows zero CORS or mixed-content errors.
  - [ ] Backend status badge connects and dataset upload, ML training, NLP, CV, GenAI/RAG, and Decision Support execute end-to-end.

## 5. Cost & Cleanup Guardrails

- [ ] Set a monthly AWS Billing / Budgets alert (e.g., \$5–\$10 threshold).
- [ ] Stop the EC2 instance when idle between demonstrations if you want to minimize compute charges.
- [ ] Delete the CloudFormation stack (after emptying both S3 buckets) and terminate the EC2 instance when the project evaluation is finished.
