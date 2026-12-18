"""
N6 · Canonical JSON, idempotency keys and webhook signatures.

The same data can serialise to many byte strings (key order, whitespace, escaping). That matters when:
  * you HMAC-verify a webhook: always verify the RAW bytes you received, never json.dumps(parsed)
  * you derive an idempotency / dedupe key from a payload: canonicalise first, then hash

`canonical_dumps` follows the core rules of RFC 8785 (JCS): sorted keys, no whitespace, UTF-8.
(Full JCS also fixes number formatting; here money is already a string, which sidesteps that.)

Run:  python labs/json/src/canonical.py
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any


def canonical_dumps(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def idempotency_key(obj: Any, namespace: str = "") -> str:
    return hashlib.sha256(namespace.encode() + canonical_dumps(obj)).hexdigest()


def sign(raw_body: bytes, secret: str, timestamp: int | None = None) -> str:
    """Stripe-style header value: t=<unix>,v1=<hex hmac of 't.body'>."""
    ts = int(time.time()) if timestamp is None else timestamp
    mac = hmac.new(secret.encode(), f"{ts}.".encode() + raw_body, hashlib.sha256).hexdigest()
    return f"t={ts},v1={mac}"


def verify(raw_body: bytes, header: str, secret: str, tolerance_s: int = 300, now: int | None = None) -> bool:
    parts = dict(p.split("=", 1) for p in header.split(","))
    ts = int(parts["t"])
    if abs((int(time.time()) if now is None else now) - ts) > tolerance_s:
        return False  # replay window
    expected = hmac.new(secret.encode(), f"{ts}.".encode() + raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, parts["v1"])


if __name__ == "__main__":
    a = {"order_id": "1042", "value": "217.99", "currency": "GBP"}
    b = json.loads('{ "currency":"GBP",  "value":"217.99", "order_id":"1042" }')
    print("same data, different bytes:", json.dumps(a) != json.dumps(b))
    print("canonical bytes equal:     ", canonical_dumps(a) == canonical_dumps(b))
    print("idempotency key:           ", idempotency_key(a, "purchase:"))

    secret = "whsec_lab_secret"
    raw = b'{"id":820982911946154508,"total_price":"217.99"}'   # exactly what arrived on the wire
    header = sign(raw, secret)
    print("verify raw bytes:          ", verify(raw, header, secret))
    reserialised = json.dumps(json.loads(raw)).encode()
    print("verify re-serialised body: ", verify(reserialised, header, secret),
          "<- same JSON, different bytes" if reserialised != raw else "")
    tampered = raw.replace(b"217.99", b"2.99")
    print("verify tampered body:      ", verify(tampered, header, secret))
