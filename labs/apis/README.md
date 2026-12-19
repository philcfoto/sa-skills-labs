# API Lab: integration patterns in Postman

> Ready for more? The **[Postman expert lab](../postman-expert)** adds OAuth 2.0, contract tests generated from OpenAPI, ETags and merge-patch, async polling loops, data-driven runs, Spectral governance and Postman CLI in CI.

One Postman collection (**24 requests, 6 folders**) covering what Solutions Architects are asked about in every integration conversation. Folders 01, 02, 03 and 05 run against the local **mock API**, so they work with no accounts and run in CI with Newman. Folders 04 and 06 call live public APIs.

| Folder | Requests | What it teaches |
|---|---|---|
| **01 Mock API: fundamentals** | 13 | API-key auth (401), page vs cursor pagination, rate-limit headers, 503 + `Retry-After`, **idempotency keys**, **HMAC-signed webhooks** verified in Postman with CryptoJS |
| **02 Meta Conversions API** | 2 | Purchase with SHA-256-hashed `em`/`ph`, `event_id` for Pixel dedupe, `test_event_code`; a "what goes wrong" request (unhashed email, no `event_id`, low match quality) |
| **03 Google Ads click conversions** | 2 | `uploadClickConversions` with `gclid` + hashed `userIdentifiers`, `orderId` dedupe, required headers, **partial failure** handling |
| **04 Retail APIs (live)** | 3 | Fake Store API (no key); **Shopify Admin GraphQL** (query cost); **Stripe** test-mode PaymentIntent (minor units, idempotency) |
| **05 Financial markets (mock)** | 2 | Quotes in **GBX vs USD**; FX with a GBP base |
| **06 Financial markets (live)** | 2 | **Frankfurter** ECB reference rates (no key); **Alpha Vantage** global quote (free key) |

Files: [`postman/sa-labs.postman_collection.json`](postman/sa-labs.postman_collection.json) · environments [`mock`](postman/mock.postman_environment.json) and [`live`](postman/live.postman_environment.json) (blank secrets). The collection is generated from [`scripts/build_collection.py`](scripts/build_collection.py), so changes are reviewable in Git.

## Run
```bash
# 1. start the mock API (repo root)
pip install -r labs/python/requirements.txt
uvicorn labs.shared.mock_api.app:app --port 8080

# 2a. Postman: Import → the collection + mock environment → Run folders 01, 02, 03, 05
# 2b. or the command line:
npx newman run labs/apis/postman/sa-labs.postman_collection.json \
  -e labs/apis/postman/mock.postman_environment.json \
  --folder "01 Mock API: fundamentals" --folder "02 Meta Conversions API" \
  --folder "03 Google Ads click conversions" --folder "05 Financial markets (mock)"
# → 19 requests, 25 assertions, 0 failures
```

## Going live with sandbox accounts
Fill in the **live** environment. Secrets are marked as secret type, so keep them in Postman's *current value* and never export them.
- **Meta:** Events Manager → your dataset → Settings → *Generate access token*. Use **Test events** for the `test_event_code`. Check the Graph API changelog for the latest version: the environment defaults to `v26.0`, and a newer version was released in November 2026.
- **Google Ads:** use a manager (MCC) account to get a developer token, then a **test account**, OAuth credentials and a conversion action ID. The API has monthly releases, so check the current version.
- **Shopify:** a free Partner development store → custom app → Admin API token.
- **Stripe:** test-mode secret key (`sk_test_…`) only.
- **Alpha Vantage:** free API key. Free-tier data is delayed and has a low daily quota.

## Interview talking points
- **Retry safely:** retry 429/5xx with backoff and `Retry-After`. Never retry 4xx auth or validation errors. Make POSTs idempotent first.
- **Pagination:** cursor pagination is stable under inserts; offset/page pagination can skip or repeat rows.
- **Webhooks are at-least-once:** verify the signature on the raw body, check the timestamp, dedupe by event ID, then return 2xx fast.
- **CAPI and Enhanced Conversions:** normalise then hash; share `event_id`/`orderId` with the browser tag for dedupe; send more identifiers for better match quality, but only with consent.
- **Partial failure:** HTTP 200 doesn't mean every row succeeded.
- **Market data:** know the units (GBX), timestamps, delay and licensing before you design a dashboard.
