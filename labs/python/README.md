# Python Lab: integration patterns for Solutions Architects

Six small, tested modules that show how a Solutions Architect handles real vendor integrations: the parts that break in production, not just the happy path. They run against the shared **mock API** (`labs/shared/mock_api`), so you don't need any vendor accounts.

| Lab | File | What it proves |
|---|---|---|
| P1 | [`api_client.py`](src/api_client.py) | Timeouts, retries with backoff + `Retry-After`, cursor and page pagination, idempotency keys |
| P2 | [`hashing.py`](src/hashing.py) | Normalising and SHA-256 hashing PII for Meta CAPI and Google Enhanced Conversions (UK phones, Gmail rules) |
| P3 | [`conversions.py`](src/conversions.py) | Server-side Purchase to **Meta Conversions API** (`event_id` dedupe, EMQ fields) and **Google Ads uploadClickConversions** (`orderId`, `userIdentifiers`) |
| P4 | [`webhooks.py`](src/webhooks.py) | Webhook receiver: HMAC over the raw body, replay window, at-least-once dedupe, fast 2xx and async processing |
| P5 | [`analysis.py`](src/analysis.py) | pandas campaign KPIs + RFM segments → markdown report (the same questions as the SQL lab) |
| P6 | [`portfolio_fx.py`](src/portfolio_fx.py) | Financial-markets use case: GBX pence vs GBP, FX bases, `Decimal` money |

## Run
From the repo root:
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r labs/python/requirements.txt
pytest labs/python -q                                   # 21 tests, no server needed
uvicorn labs.shared.mock_api.app:app --port 8080        # terminal 1: mock API (docs at /docs)
python labs/python/src/api_client.py                    # terminal 2
python labs/python/src/conversions.py
python labs/python/src/portfolio_fx.py
python labs/python/src/analysis.py                      # → labs/python/output/report.md
```

## Going live (sandbox accounts)
`conversions.py` reads its settings from environment variables. Set `META_BASE_URL=https://graph.facebook.com`, `META_DATASET_ID`, `META_ACCESS_TOKEN` and `META_TEST_EVENT_CODE` (from Events Manager → Test events). For Google Ads, use a test account with `GADS_BASE_URL=https://googleads.googleapis.com`, `GADS_DEVELOPER_TOKEN`, `GADS_OAUTH_ACCESS_TOKEN`, `GADS_CUSTOMER_ID` and `GADS_CONVERSION_ACTION_ID`. Never commit these; use `.env` (git-ignored).
