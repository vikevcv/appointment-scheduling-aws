#!/usr/bin/env bash
# One-command cleanup script (removes unified stack, legacy W1/W2 stacks if present, and artifact bucket)
set -euo pipefail

REGION="us-east-1"
ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
UI_BUCKET="appointment-ui-${ACCOUNT_ID}-${REGION}"
ARTIFACT_BUCKET="appointment-artifacts-${ACCOUNT_ID}-${REGION}"

echo "=== Cleaning up Appointment Scheduling stacks on Account ${ACCOUNT_ID} (${REGION}) ==="

for b in "${UI_BUCKET}" "${ARTIFACT_BUCKET}"; do
  if aws s3api head-bucket --bucket "${b}" 2>/dev/null; then
    echo "Emptying s3://${b} ..."
    aws s3 rm "s3://${b}" --recursive --region "${REGION}" || true
  fi
done

for st in appointment-full-stack appointment-w2-api appointment-w1-foundation; do
  if aws cloudformation describe-stacks --stack-name "${st}" --region "${REGION}" >/dev/null 2>&1; then
    echo "Deleting stack ${st} ..."
    aws cloudformation delete-stack --stack-name "${st}" --region "${REGION}"
    aws cloudformation wait stack-delete-complete --stack-name "${st}" --region "${REGION}"
    echo "Deleted ${st}."
  fi
done

if aws s3api head-bucket --bucket "${ARTIFACT_BUCKET}" 2>/dev/null; then
  aws s3 rb "s3://${ARTIFACT_BUCKET}" --region "${REGION}" || true
fi

echo "=== CLEANUP COMPLETE ==="
