# AWS Cloud Architecture

This document describes the cost-conscious AWS production architecture for the **Multimodal Intelligence Platform** (`Haripriyan-V/multimodal-intelligence-platform`).

## High-Level Traffic & Data Flow

```text
User Browser (HTTPS)
   │
   ▼
Amazon CloudFront (PriceClass_100, HTTPS Redirect, SPA 403/404 -> /index.html)
   │ Origin Access Control (OAC - SigV4 signed)
   ▼
Private Amazon S3 Bucket (FrontendHostingBucket - AES256, BlockPublicAccess)

User Browser (HTTPS API calls via VITE_API_BASE_URL)
   │
   ▼
Amazon EC2 Instance (SecurityGroup: 80/443 public, port 8000 NOT public, optional CIDR SSH)
   │
   ▼
Nginx Reverse Proxy (ports 80/443 -> 127.0.0.1:8000, 30M upload limit, 180s AI timeouts)
   │
   ▼
Docker Container (FastAPI + Python 3.11 + Data Science / ML / NLP / CV / GenAI / RAG / Decision Support)
   │
   ├──► Host Persistent Volumes (/opt/multimodal-intelligence-platform/datasets, /models)
   ├──► Private Amazon S3 Data Bucket (PlatformArtifactsBucket: datasets/* & models/* via EC2 IAM Role)
   ├──► Amazon CloudWatch Logs (/multimodal-intelligence-platform/<env>/app via IAM Role)
   └──► External LLM Providers (OpenAI / Gemini / Groq / OpenRouter / Hugging Face over outbound HTTPS)
```

## CloudFormation Infrastructure (`cloud/aws/infrastructure/template.yaml`)

The CloudFormation template provisions all foundational storage, CDN, IAM, networking, and logging resources without launching billable EC2 compute, NAT Gateways, Application Load Balancers, or RDS instances automatically.

| Resource Logical ID | AWS Type | Security & Configuration |
| :--- | :--- | :--- |
| `PlatformArtifactsBucket` | `AWS::S3::Bucket` | Auto-generated globally unique name (`${ProjectName}-data-${EnvironmentName}-${AWS::AccountId}-${AWS::Region}`), AES256 encryption, versioning enabled, all 4 Public Access Block flags `true` |
| `PlatformArtifactsBucketPolicy` | `AWS::S3::BucketPolicy` | Explicitly denies non-TLS (`aws:SecureTransport: false`) requests |
| `FrontendHostingBucket` | `AWS::S3::Bucket` | Auto-generated globally unique name (`${ProjectName}-web-${EnvironmentName}-${AWS::AccountId}-${AWS::Region}`), AES256 encryption, all 4 Public Access Block flags `true` |
| `FrontendOriginAccessControl` | `AWS::CloudFront::OriginAccessControl` | SigV4 (`always`) access so CloudFront reads the private frontend bucket |
| `FrontendCloudFrontDistribution` | `AWS::CloudFront::Distribution` | `PriceClass_100`, `redirect-to-https`, HTTP/2, custom error pages (`403`/`404` -> `/index.html` HTTP 200 for React Router SPA routes) |
| `FrontendHostingBucketPolicy` | `AWS::S3::BucketPolicy` | Allows `s3:GetObject` only from `cloudfront.amazonaws.com` scoped to `AWS:SourceArn` of `FrontendCloudFrontDistribution`, plus denies non-TLS access |
| `ApplicationLogGroup` | `AWS::Logs::LogGroup` | `/multimodal-intelligence-platform/<env>/app` with 14-day retention |
| `BackendServiceRole` | `AWS::IAM::Role` | Scoped S3 `GetObject`/`PutObject`/`DeleteObject` on `datasets/*` and `models/*`, prefix-conditioned `ListBucket`, and CloudWatch `CreateLogStream`/`PutLogEvents`/`DescribeLogStreams` |
| `BackendInstanceProfile` | `AWS::IAM::InstanceProfile` | Attached manually when launching the EC2 instance (zero static AWS keys on EC2) |
| `BackendSecurityGroup` | `AWS::EC2::SecurityGroup` | Allows inbound `80` and `443` only; keeps FastAPI port `8000` private (`127.0.0.1:8000`); optional SSH port `22` created only if `AllowedSshCidr` is non-empty |

## Application Stack Mapping

- **Frontend (`frontend/`)**: Built with React 18 + Vite (`vite v6`). `frontend/src/services/api.js` reads `VITE_API_BASE_URL` (falling back to `REACT_APP_API_BASE_URL`).
- **Reverse Proxy (`cloud/aws/ec2/nginx.conf`)**: Disables `server_tokens`, adds security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `X-XSS-Protection`, `Permissions-Policy`), allows `client_max_body_size 30M` for dataset/video/document uploads, and configures `180s` timeouts for ML/CV/LLM requests.
- **Backend (`Dockerfile`, `scripts/deployment/deploy_ec2.sh`)**: Runs `uvicorn backend.main:app` as non-root `appuser` inside Docker, bound to `127.0.0.1:8000`, with `--restart unless-stopped` and persistent host mounts for `datasets/` and `models/`.

## Cost Considerations (Student / Free-Tier Friendly)

1. **Avoided high-cost services:** No NAT Gateway (saves ~\$32+/month), no Application Load Balancer (saves ~\$16+/month), no managed RDS instance (uses local SQLite/JSON by default).
2. **S3 + CloudFront:** Only stores static Vite build artifacts and uploaded datasets/models; `PriceClass_100` restricts edge locations to North America and Europe.
3. **EC2 Compute:** Manually launched instance (e.g., `t3.small` or `t3.medium` with EBS gp3) can be stopped when not demonstrating the project to pause EC2 compute billing (note: EBS storage and any Elastic IP/domain still incur small storage charges).
4. **CloudWatch Logs:** Retention set to `14` days in `template.yaml` to prevent unbounded log storage growth.
