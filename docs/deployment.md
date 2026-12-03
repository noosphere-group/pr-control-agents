# Deployment

There are two independent automation paths. You can use one or both.

## Option A — GitHub Actions only (recommended, $0, no GCP)

The `AI PR Review` workflow runs the agents on every pull request and posts the
verdict as a PR comment. No server or GCP project is required.

Required repo secret: `OPENCODE_API_KEY` (already configured for this repository).

Required repository variables (optional overrides):
`OPENCODE_BASE_URL`, `REVIEWER_MODEL`, `QA_MODEL`.

## Option B — Cloud Run webhook service

Use this when you want a live `*.run.app` endpoint (for the portfolio demo) that
receives GitHub webhooks directly.

### What you need

1. A GCP project with **billing enabled** (free tier, but billing must be on).
2. `gcloud` installed and authenticated (`gcloud auth login`) **or** a service
   account for CI with these roles:
   - `roles/run.admin`
   - `roles/iam.serviceAccountUser`
   - `roles/artifactregistry.writer`
   - `roles/cloudbuild.builds.editor`
   - `roles/secretmanager.secretAccessor`
3. Runtime secrets in Secret Manager:
   - `OPENCODE_API_KEY`
   - `GITHUB_TOKEN` (a token able to comment on PRs; for the GitHub App/Actions
     token this is the built-in `GITHUB_TOKEN`)
   - `GITHUB_WEBHOOK_SECRET` (`openssl rand -hex 32`)
4. Admin permission on the repository/org to register the webhook.

### Steps

```bash
export PROJECT_ID=your-project
export REGION=us-central1
export SERVICE=pr-control-agents

gcloud services enable \
  run.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com secretmanager.googleapis.com

# Create the secrets once (paste values when prompted).
printf '%s' "$OPENCODE_API_KEY"   | gcloud secrets create OPENCODE_API_KEY   --data-file=-
printf '%s' "$GITHUB_TOKEN"       | gcloud secrets create GITHUB_TOKEN       --data-file=-
printf '%s' "$(openssl rand -hex 32)" | gcloud secrets create GITHUB_WEBHOOK_SECRET --data-file=-

gcloud artifacts repositories create "$SERVICE" \
  --repository-format=docker --location="$REGION" || true

gcloud builds submit \
  --tag "$REGION-docker.pkg.dev/$PROJECT_ID/$SERVICE/$SERVICE:latest"

gcloud run deploy "$SERVICE" \
  --image "$REGION-docker.pkg.dev/$PROJECT_ID/$SERVICE/$SERVICE:latest" \
  --region "$REGION" --platform managed --allow-unauthenticated \
  --min-instances=0 --max-instances=1 --memory=512Mi --cpu=1 --timeout=300 \
  --set-secrets=OPENCODE_API_KEY=OPENCODE_API_KEY:latest,GITHUB_TOKEN=GITHUB_TOKEN:latest,GITHUB_WEBHOOK_SECRET=GITHUB_WEBHOOK_SECRET:latest \
  --set-env-vars=OPENCODE_BASE_URL=https://opencode.ai/zen/go/v1,REVIEWER_MODEL=deepseek-v4.1-flash,QA_MODEL=qwen3.8-flash
```

Then register the webhook:

- Payload URL: `https://<service-url>/webhook/github`
- Content type: `application/json`
- Secret: the same value as `GITHUB_WEBHOOK_SECRET`
- Events: **Pull requests**

### Verify

```bash
curl -s https://<service-url>/health   # {"status":"ok"}
```

Open a PR and confirm the bot comments and applies `ai-approved` or
`changes-requested`.

### Cost guardrails

- `--min-instances=0` scales to zero when idle.
- `--max-instances=1` caps fan-out.
- Set a GCP Billing budget + alert (e.g. $1 USD) as a safety net.
