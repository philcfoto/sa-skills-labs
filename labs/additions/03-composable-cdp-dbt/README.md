# Lab 03 · Composable CDP: dbt on DuckDB, Snowflake or BigQuery + reverse ETL (skills 3, 4, 5, 18)

> Shows a warehouse-native CDP end to end: raw ESP data → dbt models with tests and a semantic layer → a consented audience → diff-based reverse ETL to Klaviyo and Meta.

## The customer problem
The brand wants to win back high-value lapsing customers. Data lives in the ESP, orders and consent tables. They don't want another black-box CDP copy; they want audiences built where the data already is, with consent enforced in one place.

## Architecture
```mermaid
flowchart LR
  CSV[(ESP Lab CSVs<br/>labs/sql/data)] -->|DuckDB: read_csv| STG
  RAW[(esp_raw.* landed by<br/>Fivetran / RudderStack)] -->|Snowflake / BigQuery| STG
  STG[stg_*<br/>typed, cleaned] --> INT[int_consent_latest<br/>int_customer_orders]
  INT --> MART[dim_customers · fct_orders<br/>fct_email_events incremental]
  MART --> AUD[audience_lapsing_vip_email]
  MART --> SEM[Semantic layer<br/>revenue · orders · AOV]
  AUD --> RETL[sync_audience.py<br/>diff adds/removes]
  RETL -->|profiles| K[Klaviyo]
  RETL -->|SHA-256 emails| M[Meta Custom Audience]
```

## What this proves
- **dbt:** sources, staging → intermediate → marts, generic + singular tests (26), an **incremental** model, Jinja macros, the **Semantic Layer** (MetricFlow) with a time spine
- **Warehouse portability:** one project, three targets (`duckdb`, `snowflake`, `bigquery`) via `esp_source()` / `days_between()` macros
- **Snowflake:** `snowflake/setup.sql`: separate warehouses, RBAC, stage + `COPY INTO`, **secure data sharing** with an aggregation threshold, a **dynamic table**
- **BigQuery beyond SQL:** `bigquery/ga4_export_cookbook.sql` (UNNEST `event_params`/`items`, funnel, abandoners) and `bqml_purchase_propensity.sql` (BigQuery ML logistic regression → top-decile audience)
- **Reverse ETL (Census/Hightouch pattern):** state-based diffs, batching, hashed identifiers for ad platforms, state saved only after success
- Context: [Fivetran/Census/dbt consolidation and RudderStack vs Segment](../14-writeups/composable-ingestion-fivetran-rudderstack.md)

## Run it
```bash
pip install -r labs/additions/requirements.txt
cd labs/additions/03-composable-cdp-dbt/dbt
export DBT_PROFILES_DIR=.
dbt build                                   # 7 views, 5 tables, 26 tests → cdp.duckdb
cd .. && python reverse_etl/sync_audience.py --dry-run   # payloads written to reverse_etl/output/
pytest -q tests                             # 7 tests
# Snowflake: run snowflake/setup.sql in a trial account, then: dbt build --target snowflake
# BigQuery:  gcloud auth application-default login; GCP_PROJECT=... dbt build --target bigquery
```

## Production considerations
| Area | What I'd do for real |
|---|---|
| Privacy | Consent enforced in the model + a singular test; hashed match keys; column masking for PII in Snowflake |
| Quality | Source freshness checks, `dbt build` in CI on every PR, contracts on mart models |
| Cost | Auto-suspend XS warehouses; incremental models; partition GA4 queries by `_TABLE_SUFFIX` |
| Operations | Orchestrate dbt → sync (dbt Cloud job + Hightouch trigger, or Airflow/Dagster) |

## Interview talking points
- "Consent lives in the model, so every destination inherits it. The singular test fails the build if anyone unconsented slips in."
- "Reverse ETL is a diff: only adds and removes go to the API, which matters for rate limits and audience-match costs."
- "On BigQuery I'd score propensity with BQML so no data leaves the warehouse."
