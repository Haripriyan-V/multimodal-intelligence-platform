param(
    [Parameter(Mandatory=$true)][string]$FrontendBucket,
    [Parameter(Mandatory=$true)][string]$ApiBaseUrl,
    [string]$CloudFrontDistributionId = "",
    [string]$CloudFrontDomain = ""
)

$ErrorActionPreference = "Stop"

function Invoke-CheckedCommand {
    param([string]$Description, [scriptblock]$Command)
    & $Command
    if ($LASTEXITCODE -ne 0) {
        throw "$Description failed with exit code $LASTEXITCODE."
    }
}

# Verify required local tooling
foreach ($cmd in @("node", "npm", "aws")) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
        throw "Required command '$cmd' was not found on PATH. Install it before running deployment."
    }
}

$NormalizedApiBaseUrl = $ApiBaseUrl.Trim().TrimEnd('/')
if (-not $NormalizedApiBaseUrl.StartsWith("https://")) {
    Write-Warning "ApiBaseUrl ('$NormalizedApiBaseUrl') does not use HTTPS. Production CloudFront origins require an HTTPS backend API to avoid mixed-content errors."
}

$NodeVersion = (& node --version).Trim()
$NpmVersion = (& npm --version).Trim()
Write-Host "Using Node $NodeVersion and npm $NpmVersion"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$FrontendDir = Join-Path $RepoRoot "frontend"

Push-Location $FrontendDir
try {
    Invoke-CheckedCommand "npm ci" { npm ci }

    # Vite uses VITE_ prefix; vite.config.js also allows REACT_APP_ for backward compatibility
    $env:VITE_API_BASE_URL = $NormalizedApiBaseUrl
    $env:REACT_APP_API_BASE_URL = $NormalizedApiBaseUrl
    Write-Host "Building Vite production bundle for API base URL: $NormalizedApiBaseUrl"
    Invoke-CheckedCommand "npm run build" { npm run build }

    $DistDir = Join-Path $FrontendDir "dist"
    $IndexHtml = Join-Path $DistDir "index.html"
    if (-not (Test-Path $DistDir) -or -not (Test-Path $IndexHtml)) {
        throw "Frontend build verification failed: $DistDir or $IndexHtml does not exist."
    }

    Write-Host "Uploading dist/ to private S3 bucket s3://$FrontendBucket/ ..."
    Invoke-CheckedCommand "aws s3 sync" {
        aws s3 sync $DistDir "s3://$FrontendBucket/" --delete `
            --cache-control "public,max-age=31536000,immutable" `
            --exclude "index.html"
    }

    Invoke-CheckedCommand "aws s3 cp index.html" {
        aws s3 cp $IndexHtml "s3://$FrontendBucket/index.html" `
            --cache-control "no-cache,no-store,must-revalidate" `
            --content-type "text/html; charset=utf-8"
    }

    Invoke-CheckedCommand "aws s3 verify index.html" {
        aws s3 ls "s3://$FrontendBucket/index.html" | Out-Null
    }

    if ($CloudFrontDistributionId) {
        Write-Host "Creating CloudFront invalidation for distribution $CloudFrontDistributionId ..."
        Invoke-CheckedCommand "aws cloudfront create-invalidation" {
            aws cloudfront create-invalidation `
                --distribution-id $CloudFrontDistributionId `
                --paths "/index.html" "/"
        }
    }

    if ($CloudFrontDomain) {
        $TargetUrl = if ($CloudFrontDomain.StartsWith("https://")) { $CloudFrontDomain } else { "https://$CloudFrontDomain" }
        Write-Host "Verifying CloudFront response at $TargetUrl ..."
        $Resp = Invoke-WebRequest -Uri $TargetUrl -UseBasicParsing -TimeoutSec 20
        Write-Host "CloudFront verification HTTP status: $($Resp.StatusCode)"
    }

    Write-Host "Frontend deployment completed successfully for s3://$FrontendBucket/"
} finally {
    Pop-Location
}
