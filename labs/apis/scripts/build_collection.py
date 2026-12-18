"""
Builds the Postman collection and environments for the API lab.
Keeping the collection as code means it's reviewable in Git and regenerable.

    python labs/apis/scripts/build_collection.py
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "postman"


def req(name, method, url, *, headers=None, body=None, tests="", prerequest="", description="", form=None):
    r = {"method": method, "header": [{"key": k, "value": v} for k, v in (headers or {}).items()],
         "url": url, "description": description}
    if body is not None:
        r["body"] = {"mode": "raw", "raw": body if isinstance(body, str) else json.dumps(body, indent=2),
                     "options": {"raw": {"language": "json"}}}
    if form is not None:
        r["body"] = {"mode": "urlencoded", "urlencoded": [{"key": k, "value": v} for k, v in form.items()]}
    events = []
    if prerequest:
        events.append({"listen": "prerequest", "script": {"type": "text/javascript", "exec": prerequest.strip().splitlines()}})
    if tests:
        events.append({"listen": "test", "script": {"type": "text/javascript", "exec": tests.strip().splitlines()}})
    return {"name": name, "request": r, "event": events}


KEY = {"X-API-Key": "{{api_key}}"}
JSON_H = {"Content-Type": "application/json"}

# ----------------------------------------------------------------------------- 01 mock fundamentals
mock = [
    req("Health check", "GET", "{{base_url}}/health",
        tests="""pm.test('200 OK', () => pm.response.to.have.status(200));
pm.test('status ok', () => pm.expect(pm.response.json().status).to.eql('ok'));"""),
    req("Auth: missing key → 401", "GET", "{{base_url}}/v1/products",
        tests="pm.test('401 without X-API-Key', () => pm.response.to.have.status(401));",
        description="Shows the error your integration gets when credentials are missing. Never retry a 401."),
    req("Products: page pagination", "GET", "{{base_url}}/v1/products?page=2&per_page=25", headers=KEY,
        tests="""const b = pm.response.json();
pm.test('page 2 of N', () => { pm.expect(b.page).to.eql(2); pm.expect(b.data.length).to.eql(25); });
pm.test('X-Total-Count header', () => pm.expect(Number(pm.response.headers.get('X-Total-Count'))).to.eql(b.total));
pm.test('rate-limit headers present', () => pm.expect(pm.response.headers.has('X-RateLimit-Remaining')).to.be.true);"""),
    req("Contacts: cursor page 1", "GET", "{{base_url}}/v1/contacts?brand_id=1&limit=50", headers=KEY,
        tests="""const b = pm.response.json();
pm.test('has more + cursor', () => { pm.expect(b.has_more).to.be.true; pm.expect(b.next_cursor).to.be.a('string'); });
pm.collectionVariables.set('next_cursor', b.next_cursor);
pm.collectionVariables.set('last_id_page1', b.data[b.data.length - 1].contact_id);"""),
    req("Contacts: cursor page 2", "GET", "{{base_url}}/v1/contacts?brand_id=1&limit=50&cursor={{next_cursor}}", headers=KEY,
        tests="""const b = pm.response.json();
pm.test('continues after page 1', () => pm.expect(b.data[0].contact_id).to.be.above(Number(pm.collectionVariables.get('last_id_page1'))));"""),
    req("Orders since date", "GET", "{{base_url}}/v1/orders?since=2026-11-01&limit=20", headers=KEY,
        tests="""pm.test('all orders on/after since', () => pm.response.json().data.forEach(o => pm.expect(o.order_at >= '2026-11-01').to.be.true));"""),
    req("Flaky: attempt 1 → 503 + Retry-After", "GET", "{{base_url}}/v1/flaky?key={{flaky_key}}&failures=1", headers=KEY,
        prerequest="pm.collectionVariables.set('flaky_key', pm.variables.replaceIn('{{$guid}}'));",
        tests="""pm.test('503 with Retry-After', () => { pm.response.to.have.status(503); pm.expect(pm.response.headers.get('Retry-After')).to.exist; });"""),
    req("Flaky: attempt 2 → 200", "GET", "{{base_url}}/v1/flaky?key={{flaky_key}}&failures=1", headers=KEY,
        tests="pm.test('retry succeeds', () => pm.response.to.have.status(200));",
        description="In code you'd loop with backoff (see the Python/JS api clients). Here the retry is a second request."),
    req("Track event (Idempotency-Key)", "POST", "{{base_url}}/v1/events", headers={**KEY, **JSON_H, "Idempotency-Key": "{{idem_key}}"},
        prerequest="pm.collectionVariables.set('idem_key', pm.variables.replaceIn('{{$guid}}'));",
        body={"event": "Order Completed", "user_id": "U-1001", "properties": {"order_id": "NW-1", "revenue": 134.0, "currency": "GBP"}},
        tests="""pm.test('202 accepted', () => pm.response.to.have.status(202));
pm.collectionVariables.set('message_id', pm.response.json().message_id);"""),
    req("Track event retry (same key) → replayed", "POST", "{{base_url}}/v1/events", headers={**KEY, **JSON_H, "Idempotency-Key": "{{idem_key}}"},
        body={"event": "Order Completed", "user_id": "U-1001", "properties": {"order_id": "NW-1", "revenue": 134.0, "currency": "GBP"}},
        tests="""pm.test('200 replay, same message_id', () => {
  pm.response.to.have.status(200);
  pm.expect(pm.response.headers.get('Idempotent-Replayed')).to.eql('true');
  pm.expect(pm.response.json().message_id).to.eql(pm.collectionVariables.get('message_id'));
});"""),
    req("Webhook: get signed sample", "GET", "{{base_url}}/v1/webhooks/sample", headers=KEY,
        tests="""const b = pm.response.json();
pm.collectionVariables.set('wh_body', b.raw_body);
pm.collectionVariables.set('wh_sig', b.headers['X-Lab-Signature']);
// Verify the HMAC ourselves with CryptoJS (available in the Postman sandbox)
const parts = Object.fromEntries(b.headers['X-Lab-Signature'].split(',').map(p => p.split('=')));
const mac = CryptoJS.HmacSHA256(parts.t + '.' + b.raw_body, pm.environment.get('webhook_secret')).toString();
pm.test('signature verifies in Postman', () => pm.expect(mac).to.eql(parts.v1));"""),
    req("Webhook: verify endpoint (valid)", "POST", "{{base_url}}/v1/webhooks/verify",
        headers={"X-Lab-Signature": "{{wh_sig}}", **JSON_H}, body="{{wh_body}}",
        tests="pm.test('valid', () => pm.expect(pm.response.json().valid).to.be.true);"),
    req("Webhook: tampered body (invalid)", "POST", "{{base_url}}/v1/webhooks/verify",
        headers={"X-Lab-Signature": "{{wh_sig}}", **JSON_H}, body="{{wh_body}} ",
        tests="pm.test('tampering detected', () => pm.expect(pm.response.json().valid).to.be.false);"),
]

# ----------------------------------------------------------------------------- 02 Meta CAPI
META_PRE = """// Normalise + SHA-256 PII before sending (Meta requires hashed customer information)
const norm = s => s.trim().toLowerCase();
pm.collectionVariables.set('em_hash', CryptoJS.SHA256(norm(pm.environment.get('customer_email') || 'jane.doe@example.com')).toString());
pm.collectionVariables.set('ph_hash', CryptoJS.SHA256('447700900123').toString());
pm.collectionVariables.set('event_time', Math.floor(Date.now() / 1000));
pm.collectionVariables.set('event_id', pm.variables.replaceIn('{{$guid}}'));"""

meta_body = """{
  "data": [
    {
      "event_name": "Purchase",
      "event_time": {{event_time}},
      "event_id": "{{event_id}}",
      "action_source": "website",
      "event_source_url": "https://shop.example.com/checkout/thanks",
      "user_data": {
        "em": ["{{em_hash}}"],
        "ph": ["{{ph_hash}}"],
        "client_ip_address": "203.0.113.10",
        "client_user_agent": "Mozilla/5.0 (Postman lab)",
        "fbp": "fb.1.1765000000000.1234567890"
      },
      "custom_data": {"currency": "GBP", "value": 134.00, "order_id": "NW-100234",
                      "content_type": "product", "content_ids": ["SKU-0012", "SKU-0044"]}
    }
  ],
  "test_event_code": "{{meta_test_event_code}}"
}"""

meta = [
    req("Purchase event (hashed, dedupe-ready)", "POST",
        "{{meta_base}}/{{meta_graph_version}}/{{meta_dataset_id}}/events?access_token={{meta_access_token}}",
        headers=JSON_H, body=meta_body, prerequest=META_PRE,
        description="Mock by default. With the live environment this posts to graph.facebook.com. Use a test_event_code so events show in Events Manager → Test events, not in reporting.",
        tests="""pm.test('200', () => pm.response.to.have.status(200));
pm.test('1 event received', () => pm.expect(pm.response.json().events_received).to.eql(1));
pm.test('no warnings (mock only)', () => { const m = pm.response.json().messages; if (m) pm.expect(m).to.be.empty; });"""),
    req("Bad request: unhashed email (see warning)", "POST",
        "{{meta_base}}/{{meta_graph_version}}/{{meta_dataset_id}}/events?access_token={{meta_access_token}}",
        headers=JSON_H, prerequest="pm.collectionVariables.set('event_time', Math.floor(Date.now() / 1000));",
        body="""{"data":[{"event_name":"Purchase","event_time":{{event_time}},"action_source":"website",
"user_data":{"em":["jane.doe@example.com"]},"custom_data":{"currency":"GBP","value":10}}]}""",
        tests="""pm.test('warns about hashing / dedupe / EMQ', () => {
  const m = (pm.response.json().messages || []).join(' ');
  pm.expect(m).to.include('SHA-256'); pm.expect(m).to.include('event_id');
});""", description="Mock-only teaching request: shows the three most common CAPI mistakes."),
]

# ----------------------------------------------------------------------------- 03 Google Ads
GADS_PRE = """// Google wants yyyy-mm-dd hh:mm:ss+|-hh:mm and SHA-256 of normalised identifiers
const d = new Date(); const p = n => String(n).padStart(2, '0');
pm.collectionVariables.set('gads_dt', `${d.getUTCFullYear()}-${p(d.getUTCMonth()+1)}-${p(d.getUTCDate())} ${p(d.getUTCHours())}:${p(d.getUTCMinutes())}:${p(d.getUTCSeconds())}+00:00`);
pm.collectionVariables.set('g_em_hash', CryptoJS.SHA256('jane.doe@example.com').toString());
pm.collectionVariables.set('g_ph_hash', CryptoJS.SHA256('+447700900123').toString());"""

gads_body = """{
  "conversions": [
    {
      "conversionAction": "customers/{{gads_customer_id}}/conversionActions/{{gads_conversion_action_id}}",
      "conversionDateTime": "{{gads_dt}}",
      "conversionValue": 134.0,
      "currencyCode": "GBP",
      "orderId": "NW-100234",
      "gclid": "{{gclid}}",
      "userIdentifiers": [{"hashedEmail": "{{g_em_hash}}"}, {"hashedPhoneNumber": "{{g_ph_hash}}"}]
    }
  ],
  "partialFailure": true
}"""

gads = [
    req("uploadClickConversions (gclid + enhanced)", "POST",
        "{{gads_base}}/{{gads_api_version}}/customers/{{gads_customer_id}}:uploadClickConversions",
        headers={**JSON_H, "developer-token": "{{gads_developer_token}}", "login-customer-id": "{{gads_login_customer_id}}",
                 "Authorization": "Bearer {{gads_oauth_access_token}}"},
        body=gads_body, prerequest=GADS_PRE,
        description="Live: needs a developer token, OAuth access token and a test account. login-customer-id is your manager (MCC) account, digits only.",
        tests="""pm.test('200', () => pm.response.to.have.status(200));
pm.test('no partial failure', () => pm.expect(pm.response.json().partialFailureError).to.be.undefined);"""),
    req("Partial failure example (bad date format)", "POST",
        "{{gads_base}}/{{gads_api_version}}/customers/{{gads_customer_id}}:uploadClickConversions",
        headers={**JSON_H, "developer-token": "{{gads_developer_token}}", "Authorization": "Bearer {{gads_oauth_access_token}}"},
        body="""{"conversions":[{"conversionAction":"customers/{{gads_customer_id}}/conversionActions/{{gads_conversion_action_id}}",
"conversionDateTime":"18/12/2026 10:00","gclid":"abc"}],"partialFailure":true}""",
        tests="pm.test('partialFailureError returned', () => pm.expect(pm.response.json().partialFailureError).to.exist);",
        description="Mock-only teaching request: partial failure means HTTP 200 but per-row errors, so always inspect partialFailureError."),
]

# ----------------------------------------------------------------------------- 04 retail (live)
retail = [
    req("Fake Store API: products (no key)", "GET", "https://fakestoreapi.com/products?limit=5",
        tests="pm.test('200', () => pm.response.to.have.status(200));",
        description="Free public practice API for product catalogue work."),
    req("Shopify Admin GraphQL: first 5 products", "POST",
        "https://{{shopify_store}}.myshopify.com/admin/api/{{shopify_api_version}}/graphql.json",
        headers={**JSON_H, "X-Shopify-Access-Token": "{{shopify_admin_token}}"},
        body={"query": "{ products(first: 5) { edges { node { id title totalInventory } } } }"},
        tests="""pm.test('200', () => pm.response.to.have.status(200));
pm.test('query cost reported', () => pm.expect(pm.response.json().extensions.cost).to.exist);""",
        description="Needs a free Shopify Partner development store and an Admin API access token from a custom app. Check the latest stable API version."),
    req("Stripe (test mode): create PaymentIntent", "POST", "https://api.stripe.com/v1/payment_intents",
        headers={"Authorization": "Bearer {{stripe_test_secret_key}}", "Idempotency-Key": "{{$guid}}"},
        form={"amount": "13400", "currency": "gbp", "automatic_payment_methods[enabled]": "true",
              "metadata[order_id]": "NW-100234"},
        tests="pm.test('200 + requires_payment_method', () => { pm.response.to.have.status(200); pm.expect(pm.response.json().status).to.eql('requires_payment_method'); });",
        description="Use your sk_test_ key only. Amounts are in minor units (pence). Note the Idempotency-Key header."),
]

# ----------------------------------------------------------------------------- 05/06 financial markets
markets_mock = [
    req("Mock: quotes (GBX vs USD)", "GET", "{{base_url}}/v1/markets/quotes?symbols=VOD.L,HSBA.L,AAPL", headers=KEY,
        tests="pm.test('London quotes in pence (GBX)', () => pm.expect(pm.response.json().quotes.find(q => q.symbol === 'VOD.L').currency).to.eql('GBX'));"),
    req("Mock: FX latest (base GBP)", "GET", "{{base_url}}/v1/fx/latest?base=GBP", headers=KEY,
        tests="pm.test('USD rate present', () => pm.expect(pm.response.json().rates.USD).to.be.above(0));"),
]
markets_live = [
    req("Frankfurter: ECB reference rates (no key)", "GET", "https://api.frankfurter.dev/v2/rates?base=GBP",
        tests="pm.test('200', () => pm.response.to.have.status(200));",
        description="Free ECB reference rates. Daily, not real-time: be explicit about this in any architecture."),
    req("Alpha Vantage: global quote", "GET",
        "https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol=VOD.LON&apikey={{alphavantage_key}}",
        tests="pm.test('200', () => pm.response.to.have.status(200));",
        description="Free API key from alphavantage.co (low daily quota). Free-tier data is delayed and not licensed for redistribution."),
]

collection = {
    "info": {
        "name": "SA Labs: API integration patterns",
        "_postman_id": "8a8c6a5e-6b7e-4d33-9a64-5a1ab0000001",
        "description": "Auth, pagination, rate limits, retries, idempotency, signed webhooks; Meta Conversions API; "
                       "Google Ads click conversions; retail and financial-markets APIs. Folders 01–03 and 05 run against the "
                       "local mock (CI runs them with Newman). Folders 04 and 06 call live public APIs.",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "item": [
        {"name": "01 Mock API: fundamentals", "item": mock},
        {"name": "02 Meta Conversions API", "item": meta},
        {"name": "03 Google Ads click conversions", "item": gads},
        {"name": "04 Retail APIs (live)", "item": retail},
        {"name": "05 Financial markets (mock)", "item": markets_mock},
        {"name": "06 Financial markets (live)", "item": markets_live},
    ],
    "variable": [{"key": k, "value": ""} for k in
                 ["next_cursor", "last_id_page1", "flaky_key", "idem_key", "message_id", "wh_body", "wh_sig",
                  "em_hash", "ph_hash", "event_time", "event_id", "gads_dt", "g_em_hash", "g_ph_hash"]],
}


def env(name: str, values: dict[str, str], secret_keys: set[str]) -> dict:
    return {"name": name, "values": [{"key": k, "value": v, "type": "secret" if k in secret_keys else "default",
                                      "enabled": True} for k, v in values.items()],
            "_postman_variable_scope": "environment"}


COMMON = {"api_key": "lab-key", "webhook_secret": "whsec_lab_secret", "customer_email": "jane.doe@example.com"}
mock_env = env("SA Labs: mock (local)", {
    "base_url": "http://localhost:8080", **COMMON,
    "meta_base": "http://localhost:8080/mock/meta", "meta_graph_version": "v26.0", "meta_dataset_id": "1234567890",
    "meta_access_token": "mock-token", "meta_test_event_code": "TEST12345",
    "gads_base": "http://localhost:8080/mock/googleads", "gads_api_version": "v26", "gads_customer_id": "1234567890",
    "gads_login_customer_id": "1112223334", "gads_conversion_action_id": "987654321",
    "gads_developer_token": "mock-dev-token", "gads_oauth_access_token": "mock-oauth", "gclid": "EAIaIQobChMI-lab-gclid",
}, set())
live_env = env("SA Labs: live (fill in your sandbox credentials)", {
    "base_url": "http://localhost:8080", **COMMON,
    "meta_base": "https://graph.facebook.com", "meta_graph_version": "v26.0", "meta_dataset_id": "",
    "meta_access_token": "", "meta_test_event_code": "",
    "gads_base": "https://googleads.googleapis.com", "gads_api_version": "v26", "gads_customer_id": "",
    "gads_login_customer_id": "", "gads_conversion_action_id": "", "gads_developer_token": "",
    "gads_oauth_access_token": "", "gclid": "",
    "shopify_store": "", "shopify_api_version": "2026-10", "shopify_admin_token": "",
    "stripe_test_secret_key": "", "alphavantage_key": "",
}, {"meta_access_token", "gads_developer_token", "gads_oauth_access_token", "shopify_admin_token",
    "stripe_test_secret_key", "alphavantage_key"})

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sa-labs.postman_collection.json").write_text(json.dumps(collection, indent=2))
    (OUT / "mock.postman_environment.json").write_text(json.dumps(mock_env, indent=2))
    (OUT / "live.postman_environment.json").write_text(json.dumps(live_env, indent=2))
    n = sum(len(f["item"]) for f in collection["item"])
    print(f"wrote collection with {n} requests + 2 environments to {OUT}")
