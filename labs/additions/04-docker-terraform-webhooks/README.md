# Lab 04 · Webhook-to-warehouse pipeline: Docker locally, Terraform on AWS (skills 6, 7)

> Shows a production-shaped event ingestion pipeline defined as code: the same Python runs in a local Docker stack and in AWS Lambda, deployed with a reusable Terraform module.

## The customer problem
Shopify, Stripe, Klaviyo and Attentive all push webhooks. The brand loses events when their endpoint is slow or down, can't prove events are genuine, and can't query them. They need a cheap, secure, repeatable landing zone.

## Architecture
```mermaid
flowchart LR
  V[Vendor webhooks] -->|HMAC + timestamp| G[API Gateway HTTP API<br/>throttled]
  G --> I[Lambda ingest<br/>verify · validate · 202]
  I --> Q[(SQS, encrypted)]
  Q -->|batch 100,<br/>partial failures| P[Lambda process<br/>dedupe · partition]
  Q -.->|5 tries| D[(DLQ)] -.-> A[CloudWatch alarm → SNS]
  P --> S[(S3 landing, private,<br/>encrypted, 30-day lifecycle)]
  SM[Secrets Manager] -.-> I
```
Locally, `docker compose up` replaces API Gateway + SQS + S3 with a FastAPI container, an in-process queue and a volume, using the same `pipeline/core.py`.

## What this proves
- **Docker:** multi-stage build, non-root user, healthcheck, `.dockerignore`, compose with a tools profile (DuckDB querying the landing zone)
- **Terraform:** a reusable module + an environment root; least-privilege IAM per function; encrypted S3 with public-access block and lifecycle; SQS + DLQ + alarm; secret generated into Secrets Manager; remote-state backend ready to enable
- **Webhook engineering:** constant-time HMAC check with a replay window, fast 202 ack, idempotent dedupe, Hive-style partitions (`source=/event_type=/dt=`), SQS partial batch failure reporting

## Run it
```bash
cd labs/additions/04-docker-terraform-webhooks
pytest -q tests                                     # 6 tests (incl. HCL parse + guardrail checks)
docker compose up -d --build && python src/send_test_webhook.py
docker compose --profile tools run --rm query       # count events in the landing zone
# AWS (free tier friendly; you pay only for usage):
cd terraform/envs/dev && terraform init && terraform plan && terraform apply
SECRET=$(aws secretsmanager get-secret-value --secret-id "$(terraform output -raw webhook_secret_arn)" --query SecretString --output text)
python ../../../src/send_test_webhook.py "$(terraform output -raw webhook_base_url)webhooks/shopify" "$SECRET"
terraform destroy
```

## Production considerations
| Area | What I'd do for real |
|---|---|
| Security | Per-source secrets, WAF on the API, VPC endpoints, KMS CMKs, `tfsec`/`checkov` in CI |
| Scale | SQS absorbs spikes; reserved concurrency on the processor; Firehose if volume grows |
| Cost | Lambda + SQS + S3 at 1M events/day is low double-digit USD/month; lifecycle to Glacier |
| Operations | DLQ redrive runbook; dashboards on age of oldest message; state in S3 with lockfile |

## Interview talking points
- "Ack fast, process async: vendors retry on slow responses, and retries plus at-least-once delivery mean dedupe is mandatory."
- "Terraform plan in CI on every PR; apply only from main with a reviewed plan."
