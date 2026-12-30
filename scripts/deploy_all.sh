#!/usr/bin/env bash
# One-command full-stack rebuild & deploy script (AWS CloudShell / macOS / Linux)
# Usage: bash scripts/deploy_all.sh
set -euo pipefail

REGION="us-east-1"
STACK_NAME="appointment-full-stack"
PROJECT_TAG="AppointmentScheduling"
OWNER_TAG="24110342-24110240"
ENV_TAG="dev"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
LAB_ROLE_ARN="arn:aws:iam::${ACCOUNT_ID}:role/LabRole"
ARTIFACT_BUCKET="appointment-artifacts-${ACCOUNT_ID}-${REGION}"

echo "=== Deploying Unified Stack (${STACK_NAME}) on Account ${ACCOUNT_ID} (${REGION}) ==="

# 1. Ensure private artifact bucket exists & is tagged
if ! aws s3api head-bucket --bucket "${ARTIFACT_BUCKET}" 2>/dev/null; then
  aws s3api create-bucket --bucket "${ARTIFACT_BUCKET}" --region "${REGION}"
  aws s3api put-public-access-block --bucket "${ARTIFACT_BUCKET}" \
    --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
  aws s3api put-bucket-tagging --bucket "${ARTIFACT_BUCKET}" \
    --tagging "TagSet=[{Key=Project,Value=${PROJECT_TAG}},{Key=Owner,Value=${OWNER_TAG}},{Key=Environment,Value=${ENV_TAG}}]"
fi

# 2. Package & upload 4 Lambda functions
mkdir -p "${ROOT_DIR}/dist"
for fn in create_booking list_bookings cancel_booking export_ical; do
  (cd "${ROOT_DIR}/backend/${fn}" && zip -q -j "${ROOT_DIR}/dist/${fn}.zip" lambda_function.py)
  aws s3 cp "${ROOT_DIR}/dist/${fn}.zip" "s3://${ARTIFACT_BUCKET}/lambda/${fn}.zip" --region "${REGION}"
done

# 3. Deploy unified CloudFormation stack (S3 + DynamoDB + SNS + SSM + 4 Lambdas + HTTP API + CloudWatch)
aws cloudformation deploy \
  --region "${REGION}" \
  --template-file "${ROOT_DIR}/iac/full-stack.yaml" \
  --stack-name "${STACK_NAME}" \
  --parameter-overrides \
    ProjectTag="${PROJECT_TAG}" \
    OwnerTag="${OWNER_TAG}" \
    EnvironmentTag="${ENV_TAG}" \
    ArtifactS3Bucket="${ARTIFACT_BUCKET}" \
    LabRoleArn="${LAB_ROLE_ARN}" \
  --tags Project="${PROJECT_TAG}" Owner="${OWNER_TAG}" Environment="${ENV_TAG}"

# 4. Inject ApiBaseUrl into a temp copy of Weekly Calendar UI & upload to Frontend S3 bucket
FRONTEND_BUCKET="$(aws cloudformation describe-stacks --region "${REGION}" --stack-name "${STACK_NAME}" \
  --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" --output text)"
FRONTEND_URL="$(aws cloudformation describe-stacks --region "${REGION}" --stack-name "${STACK_NAME}" \
  --query "Stacks[0].Outputs[?OutputKey=='FrontendWebsiteURL'].OutputValue" --output text)"
API_URL="$(aws cloudformation describe-stacks --region "${REGION}" --stack-name "${STACK_NAME}" \
  --query "Stacks[0].Outputs[?OutputKey=='ApiBaseUrl'].OutputValue" --output text)"

python3 -c '
import pathlib, sys
src = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
dst = pathlib.Path(sys.argv[2])
dst.write_text(src.replace("const BUILTIN_API_URL = \"\";", f"const BUILTIN_API_URL = \"{sys.argv[3]}\";"), encoding="utf-8")
' "${ROOT_DIR}/frontend/index.html" "${ROOT_DIR}/dist/index.html" "${API_URL}"

aws s3 cp "${ROOT_DIR}/dist/index.html" "s3://${FRONTEND_BUCKET}/index.html" \
  --content-type "text/html; charset=utf-8" --region "${REGION}"

echo ""
echo "=== DEPLOY COMPLETE ==="
echo "FrontendWebsiteURL : ${FRONTEND_URL}"
echo "ApiBaseUrl         : ${API_URL}"
echo "CloudWatchDashboard: AppointmentScheduling-Ops"
echo "Next: python3 tests/test_load_w4.py"
