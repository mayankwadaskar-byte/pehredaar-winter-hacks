#!/usr/bin/env bash
# Publish the website to AWS Amplify Hosting (HTTPS, no server to run).
# Needs the AWS CLI signed in to your account. Run from the repository root:
#   bash site/deploy.sh
# Running it again updates the same site.
set -euo pipefail

APP_NAME="pehredaar"
BRANCH="main"
REGION="${AWS_REGION:-us-east-1}"
SITE_DIR="$(cd "$(dirname "$0")" && pwd)"
export AWS_REGION="$REGION"

app_id=$(aws amplify list-apps --query "apps[?name=='$APP_NAME'].appId | [0]" --output text)
if [ "$app_id" = "None" ] || [ -z "$app_id" ]; then
  echo "Creating Amplify app $APP_NAME in $REGION"
  app_id=$(aws amplify create-app --name "$APP_NAME" --platform WEB --query app.appId --output text)
fi

if ! aws amplify get-branch --app-id "$app_id" --branch-name "$BRANCH" >/dev/null 2>&1; then
  aws amplify create-branch --app-id "$app_id" --branch-name "$BRANCH" >/dev/null
fi

zip_file="$(mktemp -d)/site.zip"
(cd "$SITE_DIR" && zip -q -r "$zip_file" index.html)

read -r job_id upload_url < <(aws amplify create-deployment --app-id "$app_id" --branch-name "$BRANCH" \
  --query '[jobId, zipUploadUrl]' --output text)
curl -sS --fail -T "$zip_file" "$upload_url"
aws amplify start-deployment --app-id "$app_id" --branch-name "$BRANCH" --job-id "$job_id" >/dev/null

echo -n "Deploying"
while :; do
  status=$(aws amplify get-job --app-id "$app_id" --branch-name "$BRANCH" --job-id "$job_id" \
    --query job.summary.status --output text)
  case "$status" in
    SUCCEED) echo; echo "Live at https://$BRANCH.$app_id.amplifyapp.com"; break ;;
    FAILED|CANCELLED) echo; echo "Deployment $status" >&2; exit 1 ;;
    *) echo -n "."; sleep 3 ;;
  esac
done
