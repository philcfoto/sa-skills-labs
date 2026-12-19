"""
ESP Lab mock API: one local server for the Python, JavaScript and Postman labs.

It behaves like the real APIs a Solutions Architect integrates with, including the hard
parts: API-key auth, cursor and page pagination, rate limiting with Retry-After, flaky
endpoints, idempotency keys, signed webhooks, plus validating mocks of the
**Meta Conversions API** and **Google Ads uploadClickConversions**.

Run:
    pip install fastapi uvicorn
    uvicorn labs.shared.mock_api.app:app --reload --port 8080        (from repo root)
Docs (OpenAPI/Swagger): http://localhost:8080/docs
Default API key: lab-key    (override with MOCK_API_KEY)
"""

from __future__ import annotations

import csv
import hashlib
import hmac
import json
import os
import random
import re
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

DATA = Path(__file__).resolve().parents[2] / "sql" / "data"
API_KEY = os.getenv("MOCK_API_KEY", "lab-key")
WEBHOOK_SECRET = os.getenv("MOCK_WEBHOOK_SECRET", "whsec_lab_secret")
RATE_LIMIT = int(os.getenv("MOCK_RATE_LIMIT", "30"))      # requests ...
RATE_WINDOW = int(os.getenv("MOCK_RATE_WINDOW", "10"))    # ... per N seconds, per key


def _csv(name: str) -> list[dict]:
    with (DATA / f"{name}.csv").open() as fh:
        return list(csv.DictReader(fh))


CONTACTS = _csv("contacts")
ORDERS = _csv("orders")
_rng = random.Random(7)
CATEGORIES = ["Footwear", "Outerwear", "Accessories", "Home", "Beauty", "Pets", "Books"]
PRODUCTS = [
    {
        "id": f"SKU-{i:04d}",
        "title": f"{_rng.choice(['Classic', 'Trail', 'Everyday', 'Premium', 'Eco'])} "
                 f"{_rng.choice(['Boot', 'Jacket', 'Mug', 'Serum', 'Lead', 'Novel', 'Throw'])} {i}",
        "category": _rng.choice(CATEGORIES),
        "price_gbp": round(_rng.uniform(5, 180), 2),
        "in_stock": _rng.random() > 0.15,
        "gtin": f"50{_rng.randint(10**10, 10**11 - 1)}",
    }
    for i in range(1, 121)
]
QUOTES = {"VOD.L": 71.42, "BARC.L": 298.1, "HSBA.L": 912.4, "TSCO.L": 412.6, "AZN.L": 11890.0,
          "AAPL": 241.3, "MSFT": 512.8, "ADBE": 402.15, "CRM": 288.9, "SHOP": 121.7}
FX_FROM_GBP = {"GBP": 1.0, "USD": 1.27, "EUR": 1.18, "JPY": 192.4, "CHF": 1.12, "AUD": 1.93}

app = FastAPI(title="ESP Lab mock API", version="1.1.0",
              description="Local mock for SA labs. Synthetic data only.")

# v2: OAuth 2.0, problem+json, ETags, merge-patch, async jobs (Postman expert lab)
from labs.shared.mock_api.v2 import Problem, problem_response, router as v2_router  # noqa: E402

app.include_router(v2_router)
app.add_exception_handler(Problem, problem_response)

# ----------------------------------------------------------------------------- auth + rate limit
_hits: dict[str, deque] = defaultdict(deque)


def require_key(request: Request, x_api_key: str | None = Header(default=None)) -> str:
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Missing or invalid X-API-Key")
    now = time.monotonic()
    q = _hits[x_api_key]
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        retry = max(1, int(RATE_WINDOW - (now - q[0])) + 1)
        raise HTTPException(status_code=429, detail="Rate limit exceeded",
                            headers={"Retry-After": str(retry)})
    q.append(now)
    request.state.remaining = RATE_LIMIT - len(q)
    return x_api_key


@app.middleware("http")
async def rate_headers(request: Request, call_next):
    response = await call_next(request)
    if hasattr(request.state, "remaining"):
        response.headers["X-RateLimit-Limit"] = str(RATE_LIMIT)
        response.headers["X-RateLimit-Remaining"] = str(request.state.remaining)
    return response


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


# ----------------------------------------------------------------------------- retail data
@app.get("/v1/contacts", dependencies=[Depends(require_key)])
def list_contacts(brand_id: int | None = None, limit: int = Query(50, ge=1, le=200),
                  cursor: str | None = None) -> dict:
    """Cursor pagination (opaque cursor = last contact_id seen)."""
    rows = [c for c in CONTACTS if brand_id is None or int(c["brand_id"]) == brand_id]
    start_after = int(cursor) if cursor else 0
    rows = [c for c in rows if int(c["contact_id"]) > start_after][: limit + 1]
    has_more = len(rows) > limit
    rows = rows[:limit]
    data = [{"contact_id": int(c["contact_id"]), "brand_id": int(c["brand_id"]),
             "email": c["email"], "first_name": c["first_name"] or None, "country": c["country"],
             "created_at": c["created_at"]} for c in rows]
    return {"data": data, "has_more": has_more,
            "next_cursor": str(data[-1]["contact_id"]) if has_more and data else None}


@app.get("/v1/products", dependencies=[Depends(require_key)])
def list_products(page: int = Query(1, ge=1), per_page: int = Query(20, ge=1, le=100),
                  category: str | None = None, response: Response = None) -> dict:
    """Page-number pagination with total count, like many commerce APIs."""
    rows = [p for p in PRODUCTS if category is None or p["category"].lower() == category.lower()]
    total = len(rows)
    pages = max(1, -(-total // per_page))
    response.headers["X-Total-Count"] = str(total)
    return {"data": rows[(page - 1) * per_page: page * per_page],
            "page": page, "per_page": per_page, "total": total, "total_pages": pages}


@app.get("/v1/orders", dependencies=[Depends(require_key)])
def list_orders(since: str | None = Query(None, description="ISO date, e.g. 2026-11-01"),
                limit: int = Query(100, ge=1, le=500)) -> dict:
    rows = [o for o in ORDERS if since is None or o["order_at"] >= since]
    rows.sort(key=lambda o: o["order_at"])
    return {"data": [{"order_id": int(o["order_id"]), "contact_id": int(o["contact_id"]),
                      "order_at": o["order_at"], "revenue_gbp": float(o["revenue_gbp"]),
                      "attributed_campaign_id": int(o["attributed_campaign_id"]) if o["attributed_campaign_id"] else None}
                     for o in rows[:limit]], "count": min(limit, len(rows)), "total": len(rows)}


# ----------------------------------------------------------------------------- events + idempotency
class TrackEvent(BaseModel):
    event: str = Field(..., examples=["Order Completed"])
    user_id: str | None = None
    anonymous_id: str | None = None
    properties: dict[str, Any] = {}
    timestamp: str | None = None


_idem: dict[str, dict] = {}


@app.post("/v1/events", status_code=202, dependencies=[Depends(require_key)])
def track(evt: TrackEvent, idempotency_key: str | None = Header(default=None)) -> JSONResponse:
    """Segment-style track call. Send an Idempotency-Key header to make retries safe."""
    if not (evt.user_id or evt.anonymous_id):
        raise HTTPException(422, "user_id or anonymous_id is required")
    if idempotency_key and idempotency_key in _idem:
        return JSONResponse(_idem[idempotency_key], status_code=200,
                            headers={"Idempotent-Replayed": "true"})
    body = {"accepted": True, "message_id": str(uuid.uuid4()), "event": evt.event}
    if idempotency_key:
        _idem[idempotency_key] = body
    return JSONResponse(body, status_code=202)


_flaky_calls: dict[str, int] = defaultdict(int)


@app.get("/v1/flaky", dependencies=[Depends(require_key)])
def flaky(key: str = "default", failures: int = Query(2, ge=0, le=5)) -> JSONResponse:
    """Fails the first `failures` calls per `key` with 503, then succeeds: practise retries."""
    _flaky_calls[key] += 1
    n = _flaky_calls[key]
    if n <= failures:
        return JSONResponse({"error": "temporarily unavailable", "attempt": n}, status_code=503,
                            headers={"Retry-After": "1"})
    return JSONResponse({"ok": True, "attempt": n})


# ----------------------------------------------------------------------------- webhooks
def sign(payload: bytes, timestamp: int, secret: str = WEBHOOK_SECRET) -> str:
    mac = hmac.new(secret.encode(), f"{timestamp}.".encode() + payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={mac}"


@app.get("/v1/webhooks/sample", dependencies=[Depends(require_key)])
def webhook_sample() -> dict:
    """Returns an `order.created` webhook body + the signature header a receiver must verify.
    Signature scheme (Stripe-style): HMAC-SHA256(secret, f"{t}." + raw_body), header `t=..,v1=..`."""
    o = ORDERS[0]
    body = json.dumps({"id": f"evt_{uuid.uuid4().hex[:12]}", "type": "order.created",
                       "data": {"order_id": int(o["order_id"]), "revenue_gbp": float(o["revenue_gbp"])}},
                      separators=(",", ":"))
    ts = int(time.time())
    return {"headers": {"X-Lab-Signature": sign(body.encode(), ts)}, "raw_body": body,
            "secret_hint": "default secret is whsec_lab_secret (MOCK_WEBHOOK_SECRET)"}


@app.post("/v1/webhooks/verify")
async def webhook_verify(request: Request, x_lab_signature: str = Header(...)) -> dict:
    """Echo endpoint: POST a raw body + X-Lab-Signature to check your signing code."""
    raw = await request.body()
    parts = dict(p.split("=", 1) for p in x_lab_signature.split(","))
    expected = sign(raw, int(parts.get("t", 0)))
    return {"valid": hmac.compare_digest(expected, x_lab_signature)}


# ----------------------------------------------------------------------------- financial markets
@app.get("/v1/markets/quotes", dependencies=[Depends(require_key)])
def quotes(symbols: str = Query(..., examples=["VOD.L,AAPL"])) -> dict:
    out, unknown = [], []
    for s in [x.strip().upper() for x in symbols.split(",") if x.strip()]:
        if s not in QUOTES:
            unknown.append(s)
            continue
        ccy = "GBX" if s.endswith(".L") else "USD"
        out.append({"symbol": s, "price": QUOTES[s], "currency": ccy, "as_of": "2026-11-30T16:30:00Z"})
    return {"quotes": out, "unknown": unknown,
            "note": "London (.L) prices are in pence (GBX), as on the LSE: divide by 100 for GBP."}


@app.get("/v1/fx/latest", dependencies=[Depends(require_key)])
def fx(base: str = "GBP") -> dict:
    base = base.upper()
    if base not in FX_FROM_GBP:
        raise HTTPException(400, f"Unsupported base {base}")
    rates = {k: round(v / FX_FROM_GBP[base], 6) for k, v in FX_FROM_GBP.items() if k != base}
    return {"base": base, "date": "2026-11-30", "rates": rates}


# ----------------------------------------------------------------------------- Meta CAPI mock
HEX64 = re.compile(r"^[a-f0-9]{64}$")
HASHED_FIELDS = {"em", "ph", "fn", "ln", "ge", "db", "ct", "st", "zp", "country", "external_id"}
ACTION_SOURCES = {"website", "app", "email", "phone_call", "chat", "physical_store",
                  "system_generated", "business_messaging", "other"}


@app.post("/mock/meta/{version}/{dataset_id}/events")
async def meta_capi(version: str, dataset_id: str, request: Request,
                    access_token: str | None = Query(None)) -> JSONResponse:
    """Validates a Conversions API request the way Meta does (simplified)."""
    if not access_token:
        return JSONResponse({"error": {"message": "An access token is required", "type": "OAuthException",
                                       "code": 190}}, status_code=400)
    body = await request.json()
    data = body.get("data")
    if not isinstance(data, list) or not data:
        return JSONResponse({"error": {"message": "(#100) The parameter data is required",
                                       "type": "OAuthException", "code": 100}}, status_code=400)
    now = int(time.time())
    warnings = []
    for i, ev in enumerate(data):
        for req in ("event_name", "event_time", "action_source", "user_data"):
            if req not in ev:
                return JSONResponse({"error": {"message": f"(#100) data[{i}] missing {req}", "code": 100}},
                                    status_code=400)
        if ev["action_source"] not in ACTION_SOURCES:
            return JSONResponse({"error": {"message": f"Invalid action_source {ev['action_source']}", "code": 100}},
                                status_code=400)
        if now - int(ev["event_time"]) > 7 * 86400:
            return JSONResponse({"error": {"message": "event_time is more than 7 days old", "code": 100}},
                                status_code=400)
        ud = ev["user_data"]
        for f in HASHED_FIELDS & ud.keys():
            vals = ud[f] if isinstance(ud[f], list) else [ud[f]]
            if not all(isinstance(v, str) and HEX64.match(v) for v in vals):
                warnings.append(f"data[{i}].user_data.{f} does not look SHA-256 hashed (normalise, then hash)")
        if ev["action_source"] == "website" and not ev.get("event_source_url"):
            warnings.append(f"data[{i}] website events should include event_source_url")
        if not ev.get("event_id"):
            warnings.append(f"data[{i}] has no event_id, so it can't be deduplicated with the Pixel")
        match_keys = {"em", "ph", "external_id", "fbp", "fbc", "client_ip_address"} & ud.keys()
        if len(match_keys) < 2:
            warnings.append(f"data[{i}] has few customer-information parameters, so Event Match Quality will be low")
    resp = {"events_received": len(data), "messages": warnings,
            "fbtrace_id": uuid.uuid4().hex[:11].upper()}
    if body.get("test_event_code"):
        resp["test_event_code"] = body["test_event_code"]
    return JSONResponse(resp)


# ----------------------------------------------------------------------------- Google Ads mock
GADS_DT = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")


@app.post("/mock/googleads/{version}/customers/{customer_id}:uploadClickConversions")
async def gads_upload(version: str, customer_id: str, request: Request,
                      developer_token: str | None = Header(default=None),
                      authorization: str | None = Header(default=None)) -> JSONResponse:
    """Validates a ConversionUploadService.UploadClickConversions REST request (simplified)."""
    if not developer_token or not (authorization or "").startswith("Bearer "):
        return JSONResponse({"error": {"code": 401, "status": "UNAUTHENTICATED",
                                       "message": "developer-token header and OAuth Bearer token required"}},
                            status_code=401)
    if not customer_id.isdigit():
        return JSONResponse({"error": {"code": 400, "message": "customer_id must be digits only (no dashes)"}},
                            status_code=400)
    body = await request.json()
    if body.get("partialFailure") is not True:
        return JSONResponse({"error": {"code": 400, "status": "INVALID_ARGUMENT",
                                       "message": "partialFailure must be true for uploadClickConversions"}},
                            status_code=400)
    results, errors = [], []
    for i, c in enumerate(body.get("conversions", [])):
        problems = []
        if not str(c.get("conversionAction", "")).startswith(f"customers/{customer_id}/conversionActions/"):
            problems.append("conversionAction must be a resource name for this customer")
        if not GADS_DT.match(str(c.get("conversionDateTime", ""))):
            problems.append("conversionDateTime must be 'yyyy-mm-dd hh:mm:ss+|-hh:mm'")
        ids = [k for k in ("gclid", "gbraid", "wbraid") if c.get(k)]
        uids = c.get("userIdentifiers") or []
        if not ids and not uids:
            problems.append("needs gclid/gbraid/wbraid or userIdentifiers (Enhanced Conversions for leads)")
        for u in uids:
            for k in ("hashedEmail", "hashedPhoneNumber"):
                if k in u and not HEX64.match(u[k]):
                    problems.append(f"{k} must be SHA-256 hex of the normalised value")
        if problems:
            errors.append({"index": i, "errors": problems})
            results.append({})
        else:
            results.append({"conversionAction": c["conversionAction"],
                            "conversionDateTime": c["conversionDateTime"], **{k: c[k] for k in ids}})
    resp: dict[str, Any] = {"results": results, "jobId": str(random.randint(10**9, 10**10))}
    if errors:
        resp["partialFailureError"] = {"code": 3, "message": f"{len(errors)} conversion(s) failed",
                                       "details": errors}
    return JSONResponse(resp)
