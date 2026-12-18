"""Stripe webhook signature verification, implemented from the documented scheme so you can explain it:

  Stripe-Signature: t=1734512345,v1=<hex hmac>,v1=<hex hmac during secret rotation>
  signed_payload = f"{t}.{raw_body}"
  expected       = HMAC_SHA256(endpoint_secret, signed_payload)

Rules: use the RAW body (not re-serialised JSON), compare in constant time, reject old timestamps.
In production prefer stripe.Webhook.construct_event (the tests prove both agree).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time

TOLERANCE_SECONDS = 300


class SignatureError(Exception):
    pass


def compute_signature(secret: str, timestamp: int, payload: bytes) -> str:
    return hmac.new(secret.encode(), f"{timestamp}.".encode() + payload, hashlib.sha256).hexdigest()


def signature_header(secret: str, payload: bytes, timestamp: int | None = None) -> str:
    t = int(time.time()) if timestamp is None else timestamp
    return f"t={t},v1={compute_signature(secret, t, payload)}"


def verify(payload: bytes, header: str | None, secret: str, tolerance: int = TOLERANCE_SECONDS, now: float | None = None) -> dict:
    if not header:
        raise SignatureError("missing Stripe-Signature header")
    parts: dict[str, list[str]] = {}
    for item in header.split(","):
        k, _, v = item.strip().partition("=")
        parts.setdefault(k, []).append(v)
    try:
        t = int(parts["t"][0])
    except (KeyError, ValueError) as e:
        raise SignatureError("no timestamp in header") from e
    candidates = parts.get("v1", [])
    if not candidates:
        raise SignatureError("no v1 signature in header")
    expected = compute_signature(secret, t, payload)
    if not any(hmac.compare_digest(expected, c) for c in candidates):
        raise SignatureError("signature mismatch")
    if abs((time.time() if now is None else now) - t) > tolerance:
        raise SignatureError("timestamp outside tolerance")
    return json.loads(payload)
