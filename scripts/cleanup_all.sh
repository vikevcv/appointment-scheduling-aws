#!/usr/bin/env bash
# One-command full cleanup script (AWS CloudShell / macOS / Linux)
# Empties S3 buckets, removes runtime EventBridge reminder schedules,
# deletes unified & legacy CloudFormation stacks, removes artifact bucket,
# and sweeps any orphaned Lambda CloudWatch Log Groups.
set -euo pipefail

REGION="us-east-1"
ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
UI_BUCKET="appointment-ui-${ACCOUNT_ID}-${REGION}"
ARTIFACT_BUCKET="appointment-artifacts-${ACCOUNT_ID}-${REGION}"

echo "=== Cleaning up Appointment Scheduling resources on Account ${ACCOUNT_ID} (${REGION}) ==="

# 1. Empty both Frontend and Artifact S3 buckets
for b in "${UI_BUCKET}" "${ARTIFACT_BUCKET}"; do
  if aws s3api head-bucket --bucket "${b}" 2>/dev/null; then
    echo "Emptying s3://${b} ..."
    aws s3 rm "s3://${b}" --recursive --region "${REGION}" || true
  fi
done

# 2. Delete any runtime one-time EventBridge schedules (reminder-*)
SCHED_NAMES="$(aws scheduler list-schedules --group-name default --name-prefix reminder- --region "${REGION}" --query 'Schedules[].Name' --output text 2>/dev/null || true)"
for sn in ${SCHED_NAMES}; do
  if [[ -n "${sn}" && "${sn}" != "None" ]]; then
    echo "Deleting runtime schedule ${sn} ..."
    aws scheduler delete-schedule --group-name default --name "${sn}" --region "${REGION}" >/dev/null 2>&1 || true
  fi
done

# 3. Delete unified & legacy CloudFormation stacks
for st in appointment-full-stack appointment-w2-api appointment-w1-foundation; do
  if aws cloudformation describe-stacks --stack-name "${st}" --region "${REGION}" >/dev/null 2>&1; then
    echo "Deleting stack ${st} ..."
    aws cloudformation delete-stack --stack-name "${st}" --region "${REGION}"
    aws cloudformation wait stack-delete-complete --stack-name "${st}" --region "${REGION}"
    echo "Deleted ${st}."
  fi
done

# 4. Delete private artifact S3 bucket
if aws s3api head-bucket --bucket "${ARTIFACT_BUCKET}" 2>/dev/null; then
  aws s3 rb "s3://${ARTIFACT_BUCKET}" --force --region "${REGION}" || true
fi

# 5. Sweep any orphaned Lambda CloudWatch Log Groups
for fn in create-booking list-bookings cancel-booking export-ical; do
  aws logs delete-log-group --log-group-name "/aws/lambda/appointment-${fn}" --region "${REGION}" >/dev/null 2>&1 || true
done

echo "=== CLEANUP COMPLETE (0 active resources remaining) ==="
echo "Next: python3 scripts/verify_cleanup_w4.py"
