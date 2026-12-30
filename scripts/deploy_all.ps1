# One-command full-stack rebuild & deploy script (Windows PowerShell)
# Usage: .\scripts\deploy_all.ps1
$ErrorActionPreference = "Stop"

$Region = "us-east-1"
$StackName = "appointment-full-stack"
$ProjectTag = "AppointmentScheduling"
$OwnerTag = "24110342-24110240"
$EnvTag = "dev"

$RootDir = Split-Path -Parent $PSScriptRoot
$AccountId = (aws sts get-caller-identity --query Account --output text).Trim()
$LabRoleArn = "arn:aws:iam::${AccountId}:role/LabRole"
$ArtifactBucket = "appointment-artifacts-${AccountId}-${Region}"

Write-Host "=== Deploying Unified Stack ($StackName) on Account $AccountId ($Region) ==="

# 1. Ensure private artifact bucket exists & is tagged
try {
    aws s3api head-bucket --bucket $ArtifactBucket 2>$null | Out-Null
} catch {
    aws s3api create-bucket --bucket $ArtifactBucket --region $Region | Out-Null
    aws s3api put-public-access-block --bucket $ArtifactBucket --public-access-block-configuration "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true" | Out-Null
    aws s3api put-bucket-tagging --bucket $ArtifactBucket --tagging "TagSet=[{Key=Project,Value=$ProjectTag},{Key=Owner,Value=$OwnerTag},{Key=Environment,Value=$EnvTag}]" | Out-Null
}

# 2. Package & upload 4 Lambda functions
& (Join-Path $PSScriptRoot "package_lambdas.ps1")
foreach ($fn in @("create_booking", "list_bookings", "cancel_booking", "export_ical")) {
    aws s3 cp (Join-Path $RootDir "dist\$fn.zip") "s3://$ArtifactBucket/lambda/$fn.zip" --region $Region
}

# 3. Deploy unified CloudFormation stack
aws cloudformation deploy `
  --region $Region `
  --template-file (Join-Path $RootDir "iac\full-stack.yaml") `
  --stack-name $StackName `
  --parameter-overrides "ProjectTag=$ProjectTag" "OwnerTag=$OwnerTag" "EnvironmentTag=$EnvTag" "ArtifactS3Bucket=$ArtifactBucket" "LabRoleArn=$LabRoleArn" `
  --tags "Project=$ProjectTag" "Owner=$OwnerTag" "Environment=$EnvTag"

# 4. Inject ApiBaseUrl into a temp copy of Weekly Calendar UI & upload to Frontend S3 bucket
$FrontendBucket = (aws cloudformation describe-stacks --region $Region --stack-name $StackName --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" --output text).Trim()
$FrontendUrl = (aws cloudformation describe-stacks --region $Region --stack-name $StackName --query "Stacks[0].Outputs[?OutputKey=='FrontendWebsiteURL'].OutputValue" --output text).Trim()
$ApiUrl = (aws cloudformation describe-stacks --region $Region --stack-name $StackName --query "Stacks[0].Outputs[?OutputKey=='ApiBaseUrl'].OutputValue" --output text).Trim()

New-Item -ItemType Directory -Force -Path (Join-Path $RootDir "dist") | Out-Null
$RenderedUi = Join-Path $RootDir "dist\index.html"
$RawUi = Get-Content (Join-Path $RootDir "frontend\index.html") -Raw -Encoding UTF8
$RawUi = $RawUi.Replace('const BUILTIN_API_URL = "";', "const BUILTIN_API_URL = `"$ApiUrl`";")
[System.IO.File]::WriteAllText($RenderedUi, $RawUi, (New-Object System.Text.UTF8Encoding($false)))

aws s3 cp $RenderedUi "s3://$FrontendBucket/index.html" --content-type "text/html; charset=utf-8" --region $Region

Write-Host ""
Write-Host "=== DEPLOY COMPLETE ==="
Write-Host "FrontendWebsiteURL : $FrontendUrl"
Write-Host "ApiBaseUrl         : $ApiUrl"
Write-Host "CloudWatchDashboard: AppointmentScheduling-Ops"
Write-Host "Next: python tests\test_load_w4.py"
