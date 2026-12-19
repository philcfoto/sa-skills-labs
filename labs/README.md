# Core skills labs: SQL, Python, JavaScript, APIs, Postman expert, JSON, Adtech, Databricks

The first four tracks share one synthetic dataset (the **ESP Lab**: brands on Adobe Campaign, Acoustic, Dotdigital and Klaviyo, with contacts, consent, campaigns, sends, events and orders) and one local **mock API**. The same business questions therefore show up in SQL, pandas, JavaScript and Postman.

| Track | What's in it | Verified by |
|---|---|---|
| [**SQL**](sql/) | SQL Server 2022 in Docker, 8-table ESP schema, **30 graded exercises** (joins → windows → RFM, cohorts, deliverability, consent compliance, data quality) | `sql/scripts/verify.py`: 30/30 solutions run (T-SQL translated to DuckDB) |
| [**Python**](python/) | Resilient API client, PII hashing, Meta CAPI + Google Ads conversions, signed webhooks, pandas RFM report, FX/portfolio valuation | `pytest`: 21 tests |
| [**JavaScript**](javascript/) | GA4 data layer builders + validator, fetch client, Web Crypto hashing, Node webhook server, SPA virtual page views | `node --test`: 7 tests |
| [**APIs**](apis/) | Postman collection: auth, pagination, rate limits, idempotency, webhooks, Meta CAPI, Google Ads, Shopify, Stripe, market data | Newman: 19 requests, 25 assertions |
| [**Postman expert**](postman-expert/) | OpenAPI 3.1 contract (Spectral-governed) → generated collection with a coverage gate; OAuth2 client credentials with a cached token and self-healing 401; ETags, If-Match, JSON Merge Patch; RFC 9457 errors; async export polling loop; data-driven CSV; Newman + Postman CLI; Postman API publishing | Newman: 154 + 33 data-driven assertions; `pytest`: 16 tests |
| [**JSON**](json/) | JSON Schema contracts + breaking-change detector, money / 2^53 ID / timestamp pitfalls, declarative mapping, Merge Patch vs JSON Patch, NDJSON bulk + batching, canonical JSON + HMAC, 10 jq exercises, DuckDB / SQL Server JSON queries, **top-10 SA Q&A** | `pytest`: 30 tests |
| [**Adtech**](adtech/) | OpenRTB 2.6 request + sellers.json check + toy DSP + first-price auction + Prebid `hb_pb`; UID2 normalisation (published test vectors) and AES-GCM token envelope; CM360 Floodlight + v5 offline conversions; DV360 v4 line item checks; Amazon Ads v3 async reports + AMC SQL in DuckDB with aggregation thresholds; TikTok Events API 2.0 + dedupe + Meta/TikTok/Google fan-out; partner-encoded IDs + clean-room lift; **top-10 SA Q&A** | `pytest`: 34 tests |
| [**Databricks**](databricks/) | The ESP data as a governed lakehouse: bronze → silver → gold on Delta with quarantine, MERGE + change data feed, consent SCD2 with point-in-time lookups, time travel/RESTORE, liquid clustering; Unity Catalog grants linter, row filter and email mask; the same rules as Spark Declarative Pipeline expectations with AUTO CDC; MLflow propensity model; Statement Execution + Jobs API clients in Python and JavaScript; bundle + Free Edition notebooks; **top-20 SA Q&A** | `pytest`: 21 tests (local Spark 4.1 + Delta 4.1); `node --test`: 8 tests |
| [shared](shared/) | `generate_esp_data.py` (deterministic data) · `mock_api/` (FastAPI, Swagger at `/docs`; v1 API-key endpoints + v2 OAuth2 surface) | Used by all of the above |

```mermaid
flowchart LR
  G[generate_esp_data.py] --> CSV[(ESP Lab CSVs)]
  CSV --> SQL[SQL Server / DuckDB<br/>30 exercises]
  CSV --> PD[pandas report]
  CSV --> M[Mock API<br/>FastAPI]
  CSV --> DBX[Databricks lakehouse<br/>Delta · UC · MLflow]
  M --> PY[Python clients]
  M --> JS[JS clients]
  M --> PM[Postman / Newman]
  PY & PM -->|hashed, deduped| CAPI[Meta CAPI mock]
  PY & PM -->|partialFailure| GADS[Google Ads mock]
```

## Quick start
```bash
pip install -r labs/python/requirements.txt duckdb sqlglot
python labs/sql/scripts/verify.py          # SQL answers
pytest labs/python -q                      # Python
(cd labs/javascript && npm test)           # JavaScript
pip install -r labs/json/requirements.txt && pytest labs/json -q   # JSON
pip install -r labs/adtech/requirements.txt && pytest labs/adtech -q   # Adtech
pip install -r labs/databricks/requirements.txt && pytest labs/databricks -q && (cd labs/databricks/js && npm test)   # Databricks (needs Java 17+)
uvicorn labs.shared.mock_api.app:app --port 8080 &
npx newman run labs/apis/postman/sa-labs.postman_collection.json -e labs/apis/postman/mock.postman_environment.json \
  --folder "01 Mock API: fundamentals" --folder "02 Meta Conversions API" --folder "03 Google Ads click conversions" --folder "05 Financial markets (mock)"
pytest labs/postman-expert -q && npx newman run labs/postman-expert/postman/postman-expert.postman_collection.json \
  -e labs/postman-expert/postman/local.postman_environment.json     # Postman expert
```
