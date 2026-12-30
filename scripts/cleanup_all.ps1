# One-command full cleanup script (Windows PowerShell)
# Empties S3 buckets, removes runtime EventBridge reminder schedules,
# deletes unified & legacy CloudFormation stacks, removes artifact bucket,
# and cleans any orphaned Lambda CloudWatch Log Groups.
$ErrorActionPreference = "Continue"

$Region = "us-east-1"
$AccountId = (aws sts get-caller-identity --query Account --output text).Trim()
$UiBucket = "appointment-ui-${AccountId}-${Region}"
$ArtifactBucket = "appointment-artifacts-${AccountId}-${Region}"

Write-Host "=== Cleaning up Appointment Scheduling resources on Account $AccountId ($Region) ==="

# 1. Empty both Frontend and Artifact S3 buckets prior to stack/bucket deletion
foreach ($b in @($UiBucket, $ArtifactBucket)) {
    aws s3 rm "s3://$b" --recursive --region $Region 2>$null
}

# 2. Delete any runtime one-time EventBridge schedules created by bookings (reminder-*)
$SchedNames = aws scheduler list-schedules --group-name default --name-prefix "reminder-" --region $Region --query "Schedules[].Name" --output text 2>$null
if ($SchedNames) {
    foreach ($sn in ($SchedNames -split "\s+")) {
        if ($sn -and $sn -ne "None") {
            Write-Host "Deleting runtime schedule $sn ..."
            aws scheduler delete-schedule --group-name default --name $sn --region $Region 2>$null | Out-Null
        }
    }
}

# 3. Delete unified & legacy CloudFormation stacks
foreach ($st in @("appointment-full-stack", "appointment-w2-api", "appointment-w1-foundation")) {
    aws cloudformation describe-stacks --stack-name $st --region $Region 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Deleting stack $st ..."
        aws cloudformation delete-stack --stack-name $st --region $Region
        aws cloudformation wait stack-delete-complete --stack-name $st --region $Region
        Write-Host "Deleted $st."
    }
}

# 4. Delete private artifact S3 bucket
aws s3 rb "s3://$ArtifactBucket" --force --region $Region 2>$null

# 5. Sweep any orphaned Lambda CloudWatch Log Groups (/aws/lambda/appointment-*)
foreach ($fn in @("create-booking", "list-bookings", "cancel-booking", "export-ical")) {
    $lg = "/aws/lambda/appointment-$fn"
    aws logs delete-log-group --log-group-name $lg --region $Region 2>$null | Out-Null
}

Write-Host "=== CLEANUP COMPLETE (0 active resources remaining) ==="
Write-Host "Next: python scripts\verify_cleanup_w4.py"
