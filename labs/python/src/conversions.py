"""
Lab P3: send one order to Meta Conversions API and Google Ads (click conversions)
from the server, the way a CAPI/sGTM relay or backend integration would.

By default it targets the local mock API (no accounts needed). Point the base URLs at
https://graph.facebook.com and https://googleads.googleapis.com with real credentials
(environment variables) to run it against sandbox accounts.
"""

from __future__ import annotations

import os
import time
import uuid
from datetime import datetime, timezone

import httpx

try:
    from .hashing import google_user_identifiers, meta_user_data
except ImportError:  # run as a script
    from hashing import google_user_identifiers, meta_user_data

META_BASE = os.getenv("META_BASE_URL", "http://localhost:8080/mock/meta")
META_VERSION = os.getenv("META_GRAPH_VERSION", "v26.0")       # check the Graph API changelog
META_DATASET_ID = os.getenv("META_DATASET_ID", "1234567890")
META_TOKEN = os.getenv("META_ACCESS_TOKEN", "mock-token")
META_TEST_CODE = os.getenv("META_TEST_EVENT_CODE", "TEST12345")

GADS_BASE = os.getenv("GADS_BASE_URL", "http://localhost:8080/mock/googleads")
GADS_VERSION = os.getenv("GADS_API_VERSION", "v26")          # monthly releases: check release notes
GADS_CUSTOMER_ID = os.getenv("GADS_CUSTOMER_ID", "1234567890")
GADS_CONVERSION_ACTION_ID = os.getenv("GADS_CONVERSION_ACTION_ID", "987654321")
GADS_DEV_TOKEN = os.getenv("GADS_DEVELOPER_TOKEN", "mock-dev-token")
GADS_OAUTH_TOKEN = os.getenv("GADS_OAUTH_ACCESS_TOKEN", "mock-oauth-token")


def build_meta_event(order: dict, event_id: str, page_url: str) -> dict:
    return {
        "event_name": "Purchase",
        "event_time": int(time.time()),
        "event_id": event_id,                       # same ID the Pixel sends → dedupe
        "action_source": "website",
        "event_source_url": page_url,
        "user_data": meta_user_data(email=order["email"], phone=order.get("phone"),
                                    external_id=str(order["customer_id"]),
                                    client_ip=order.get("ip"), user_agent=order.get("user_agent"),
                                    fbp=order.get("fbp"), fbc=order.get("fbc")),
        "custom_data": {"currency": "GBP", "value": order["value"], "order_id": order["order_id"],
                        "content_type": "product", "content_ids": order["sku_ids"]},
    }


def build_gads_conversion(order: dict) -> dict:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S+00:00")
    conv = {
        "conversionAction": f"customers/{GADS_CUSTOMER_ID}/conversionActions/{GADS_CONVERSION_ACTION_ID}",
        "conversionDateTime": ts,
        "conversionValue": order["value"],
        "currencyCode": "GBP",
        "orderId": order["order_id"],                 # dedupes repeated uploads
    }
    if order.get("gclid"):
        conv["gclid"] = order["gclid"]
    conv["userIdentifiers"] = google_user_identifiers(email=order["email"], phone=order.get("phone"))
    return conv


def send(order: dict, client: httpx.Client | None = None, event_id: str | None = None) -> dict:
    http = client or httpx.Client(timeout=10)
    event_id = event_id or str(uuid.uuid4())
    meta = http.post(f"{META_BASE}/{META_VERSION}/{META_DATASET_ID}/events",
                     params={"access_token": META_TOKEN},
                     json={"data": [build_meta_event(order, event_id, "https://shop.example.com/checkout/thanks")],
                           "test_event_code": META_TEST_CODE})
    gads = http.post(f"{GADS_BASE}/{GADS_VERSION}/customers/{GADS_CUSTOMER_ID}:uploadClickConversions",
                     headers={"developer-token": GADS_DEV_TOKEN, "Authorization": f"Bearer {GADS_OAUTH_TOKEN}"},
                     json={"conversions": [build_gads_conversion(order)], "partialFailure": True})
    return {"meta": {"status": meta.status_code, **meta.json()},
            "google_ads": {"status": gads.status_code, **gads.json()}}


SAMPLE_ORDER = {
    "order_id": "NW-100234", "customer_id": 1001, "email": "  Jane.Doe@Example.com ",
    "phone": "07700 900123", "value": 134.00, "sku_ids": ["SKU-0012", "SKU-0044"],
    "gclid": "EAIaIQobChMI-lab-gclid", "ip": "203.0.113.10", "user_agent": "Mozilla/5.0 (lab)",
    "fbp": "fb.1.1765000000000.1234567890",
}

if __name__ == "__main__":
    import json
    print(json.dumps(send(SAMPLE_ORDER), indent=2))
