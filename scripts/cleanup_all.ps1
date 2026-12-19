# One-command cleanup script (Windows PowerShell)
$ErrorActionPreference = "Continue"

$Region = "us-east-1"
$AccountId = (aws sts get-caller-identity --query Account --output text).Trim()
$UiBucket = "appointment-ui-${AccountId}-${Region}"
$ArtifactBucket = "appointment-artifacts-${AccountId}-${Region}"

Write-Host "=== Cleaning up Appointment Scheduling stacks on Account $AccountId ($Region) ==="

foreach ($b in @($UiBucket, $ArtifactBucket)) {
    aws s3 rm "s3://$b" --recursive --region $Region 2>$null
}

foreach ($st in @("appointment-full-stack", "appointment-w2-api", "appointment-w1-foundation")) {
    aws cloudformation describe-stacks --stack-name $st --region $Region 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Deleting stack $st ..."
        aws cloudformation delete-stack --stack-name $st --region $Region
        aws cloudformation wait stack-delete-complete --stack-name $st --region $Region
        Write-Host "Deleted $st."
    }
}

aws s3 rb "s3://$ArtifactBucket" --region $Region 2>$null
Write-Host "=== CLEANUP COMPLETE ==="
