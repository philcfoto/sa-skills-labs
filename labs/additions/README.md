# Recommended-additions labs

Hands-on labs for all 22 skills in [`skills/17-recommended-additions.md`](../../skills/17-recommended-additions.md). Each runs offline on synthetic data, is tested in CI, and has an optional "real account" path (Snowflake trial, AWS free tier, Stripe test mode, Auth0 dev tenant, Claude API…).

## Skill → lab map
| # | Skill / product | Lab | Checks |
|---|---|---|---|
| 1 | TypeScript | [01 · TypeScript MCP server](01-typescript-mcp-server) | `tsc --strict` + 7 tests |
| 2 | GraphQL | [02 · GraphQL storefront with query cost](02-graphql-commerce) | 8 tests |
| 3 | Snowflake | [03 · Composable CDP](03-composable-cdp-dbt) (`snowflake/setup.sql`, `--target snowflake`) | SQL parse test |
| 4 | BigQuery (beyond SQL) | [03](03-composable-cdp-dbt) (GA4 export cookbook, BigQuery ML, `--target bigquery`) | SQL parse test |
| 5 | dbt | [03](03-composable-cdp-dbt) (staging → marts, incremental, semantic layer) | `dbt build`: 38 nodes + 7 tests |
| 6 | Docker | [04 · Webhook pipeline](04-docker-terraform-webhooks) (also 05, 06 compose stacks) | 6 tests |
| 7 | Terraform | [04](04-docker-terraform-webhooks) (AWS module: API GW, Lambda, SQS+DLQ, S3, Secrets Manager) | `terraform validate` in CI |
| 8 | Kafka / event streaming | [05 · Kafka / Redpanda](05-kafka-event-streaming) | 5 tests (+ live broker test) |
| 9 | OpenTelemetry | [06 · Checkout reliability](06-otel-playwright-checkout) | 5 tests |
| 10 | Playwright | [06](06-otel-playwright-checkout/synthetic) (synthetic journey + tag QA) | 6 browser checks |
| 11 | CMPs + IAB TCF 2.2 / GPP | [07 · Consent](07-consent-tcf-gpp) | 6 tests (IAB reference vectors) |
| 12 | Data clean rooms | [08 · Clean room + retail media](08-clean-room-retail-media) | 7 tests |
| 13 | Retail media networks | [08](08-clean-room-retail-media) (incrementality, ROAS vs iROAS) | (as above) |
| 14 | CIAM: OAuth/OIDC | [09 · OAuth 2.1 + PKCE for MCP](09-ciam-oauth-pkce) | 8 tests |
| 15 | Stripe / payments | [10 · Stripe payments](10-stripe-payments) | 6 tests |
| 16 | Vercel / Netlify / Cloudflare Workers | [11 · Edge experimentation](11-edge-experimentation) | 9 tests |
| 17 | Contentsquare | [Write-up](14-writeups/contentsquare-experience-analytics.md) | — |
| 18 | Census/Fivetran, RudderStack | [03 reverse ETL](03-composable-cdp-dbt) + [write-up](14-writeups/composable-ingestion-fivetran-rudderstack.md) | (lab 03 tests) |
| 19 | Claude platform | [12 · Claude agent + Skills](12-claude-agent-skills) (also 01) | 7 tests + evals |
| 20 | Vertex AI / Bedrock AgentCore | [12](12-claude-agent-skills) (`LLM_PROVIDER`) + [write-up](14-writeups/cloud-agent-platforms.md) | — |
| 21 | Diagrams as code | [13 · C4 / Structurizr / Mermaid](13-architecture-as-code) | 3 lint checks |
| 22 | AWS SA Associate / GCP PCA | [8-week study plan](14-writeups/cloud-cert-study-plan.md) tied to labs 04, 05, 12 | — |

## How they connect
```mermaid
flowchart LR
  EDGE[11 Edge A/B] --> WEB[02 GraphQL storefront]
  CMP[07 Consent] --> WEB
  WEB --> CO[06 Checkout + OTel]
  CO --> PAY[10 Stripe]
  PAY -->|webhooks| WH[04 Webhook pipeline]
  WH --> K[05 Kafka]
  K --> WHS[(03 Snowflake / BigQuery)]
  WHS --> DBT[03 dbt]
  DBT --> RETL[03 Reverse ETL] --> ESP[ESP / ads]
  WHS --> CR[08 Clean room]
  AG[12 Claude agent] --> MCP[01 TS MCP server]
  MCP --> IDP[09 OAuth / CIAM]
  CO --> PW[06 Playwright]
```
The full C4 model is in [lab 13](13-architecture-as-code).

## Quick start (everything, offline)
```bash
# Python labs
pip install -r labs/additions/requirements.txt
(cd labs/additions/03-composable-cdp-dbt/dbt && DBT_PROFILES_DIR=. dbt build)
pytest -q labs/additions                       # 54 tests

# Node / TypeScript labs (npm workspaces)
(cd labs/additions && npm install && npm test) # 30 tests

# Browser synthetics
(cd labs/additions/06-otel-playwright-checkout && pip install -r requirements.txt)
(cd labs/additions/06-otel-playwright-checkout/synthetic && npx playwright install --with-deps chromium && npm run test:e2e)
```

Every lab README follows [`templates/LAB_TEMPLATE.md`](../../templates/LAB_TEMPLATE.md): problem → architecture → what it proves → run it → production considerations → talking points.
