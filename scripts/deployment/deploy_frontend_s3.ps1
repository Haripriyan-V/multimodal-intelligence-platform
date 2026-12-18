param(
    [Parameter(Mandatory=$true)][string]$FrontendBucket,
    [Parameter(Mandatory=$true)][string]$ApiBaseUrl,
    [string]$CloudFrontDistributionId = "",
    [string]$CloudFrontDomain = ""
)

$ErrorActionPreference = "Stop"

# Verify required local tooling
foreach ($cmd in @("node", "npm", "aws")) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
        throw "Required command '$cmd' was not found on PATH. Install it before running deployment."
    }
}

$NodeVersion = (& node --version).Trim()
$NpmVersion = (& npm --version).Trim()
Write-Host "Using Node $NodeVersion and npm $NpmVersion"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$FrontendDir = Join-Path $RepoRoot "frontend"

Push-Location $FrontendDir
try {
    npm ci

    # Set both Vite-native VITE_API_BASE_URL and legacy REACT_APP_API_BASE_URL
    $env:VITE_API_BASE_URL = $ApiBaseUrl
    $env:REACT_APP_API_BASE_URL = $ApiBaseUrl
    Write-Host "Building Vite production bundle for API base URL: $ApiBaseUrl"
    npm run build

    $DistDir = Join-Path $FrontendDir "dist"
    $IndexHtml = Join-Path $DistDir "index.html"
    if (-not (Test-Path $IndexHtml)) {
        throw "Frontend build failed: $IndexHtml was not generated."
    }

    Write-Host "Uploading assets to private S3 bucket s3://$FrontendBucket/ ..."
    aws s3 sync $DistDir "s3://$FrontendBucket/" --delete `
        --cache-control "public,max-age=31536000,immutable" `
        --exclude "index.html"

    aws s3 cp $IndexHtml "s3://$FrontendBucket/index.html" `
        --cache-control "no-cache,no-store,must-revalidate"

    aws s3 ls "s3://$FrontendBucket/index.html" | Out-Null

    if ($CloudFrontDistributionId) {
        Write-Host "Creating CloudFront invalidation for distribution $CloudFrontDistributionId ..."
        aws cloudfront create-invalidation `
            --distribution-id $CloudFrontDistributionId `
            --paths "/index.html" "/"
    }

    if ($CloudFrontDomain) {
        $TargetUrl = if ($CloudFrontDomain.StartsWith("https://")) { $CloudFrontDomain } else { "https://$CloudFrontDomain" }
        Write-Host "Verifying CloudFront response at $TargetUrl ..."
        $Resp = Invoke-WebRequest -Uri $TargetUrl -UseBasicParsing -TimeoutSec 20
        Write-Host "CloudFront verification HTTP status: $($Resp.StatusCode)"
    }

    Write-Host "Frontend deployment completed for s3://$FrontendBucket/"
} finally {
    Pop-Location
}
