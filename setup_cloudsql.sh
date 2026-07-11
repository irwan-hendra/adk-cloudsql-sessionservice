#!/usr/bin/env bash
# One-time setup: enables APIs, creates a small Cloud SQL for PostgreSQL
# instance, a database, a DB user, and grants the Agent Engine Runtime
# service account permission to connect to it.
#
# Usage: source your .env (or export the vars below) then run this script.

set -euo pipefail

: "${GOOGLE_CLOUD_PROJECT:?set GOOGLE_CLOUD_PROJECT}"
: "${GOOGLE_CLOUD_LOCATION:=us-central1}"
: "${DB_USER:?set DB_USER}"
: "${DB_PASSWORD:?set DB_PASSWORD}"
: "${DB_NAME:?set DB_NAME}"

INSTANCE_ID="adk-sessions"

echo "==> Enabling required APIs"
gcloud services enable \
  aiplatform.googleapis.com \
  sqladmin.googleapis.com \
  cloudresourcemanager.googleapis.com \
  --project="${GOOGLE_CLOUD_PROJECT}"

echo "==> Creating Cloud SQL for PostgreSQL instance (a few minutes)"
gcloud sql instances create "${INSTANCE_ID}" \
  --project="${GOOGLE_CLOUD_PROJECT}" \
  --database-version=POSTGRES_16 \
  --tier=db-f1-micro \
  --edition=ENTERPRISE \
  --region="${GOOGLE_CLOUD_LOCATION}" \
  --storage-size=10GB \
  || echo "(instance may already exist, continuing)"

echo "==> Creating database '${DB_NAME}'"
gcloud sql databases create "${DB_NAME}" \
  --instance="${INSTANCE_ID}" \
  --project="${GOOGLE_CLOUD_PROJECT}" \
  || echo "(database may already exist, continuing)"

echo "==> Creating DB user '${DB_USER}'"
gcloud sql users create "${DB_USER}" \
  --instance="${INSTANCE_ID}" \
  --password="${DB_PASSWORD}" \
  --project="${GOOGLE_CLOUD_PROJECT}" \
  || echo "(user may already exist, continuing)"

PROJECT_NUMBER=$(gcloud projects describe "${GOOGLE_CLOUD_PROJECT}" --format="value(projectNumber)")
REASONING_ENGINE_SA="service-${PROJECT_NUMBER}@gcp-sa-aiplatform-re.iam.gserviceaccount.com"

echo "==> Granting roles/cloudsql.client to ${REASONING_ENGINE_SA}"
echo "    (this is the default identity your deployed agent runs as)"
gcloud projects add-iam-policy-binding "${GOOGLE_CLOUD_PROJECT}" \
  --member="serviceAccount:${REASONING_ENGINE_SA}" \
  --role="roles/cloudsql.client" \
  --condition=None

CONNECTION_NAME=$(gcloud sql instances describe "${INSTANCE_ID}" \
  --project="${GOOGLE_CLOUD_PROJECT}" --format="value(connectionName)")

echo ""
echo "Done. Set this in your .env:"
echo "  INSTANCE_CONNECTION_NAME=${CONNECTION_NAME}"
