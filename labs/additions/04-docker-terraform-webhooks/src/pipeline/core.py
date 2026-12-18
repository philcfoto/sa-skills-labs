"""Cloud-neutral pipeline logic shared by the local Docker stack and the AWS Lambdas.

Flow: vendor webhook → verify HMAC signature → validate & normalise → enqueue → batch to
date-partitioned NDJSON in object storage (the "landing zone" a warehouse reads from).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone

ALLOWED_TYPES = {"order.created", "order.refunded", "profile.updated", "message.clicked", "message.delivered"}
MAX_SKEW_SECONDS = 300


class WebhookError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def sign(secret: str, timestamp: str, body: bytes) -> str:
    return hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()


def verify_signature(secret: str, timestamp: str | None, signature: str | None, body: bytes, now: float | None = None) -> None:
    """Shopify/Stripe-style check: HMAC over timestamp + raw body, constant-time compare, replay window."""
    if not timestamp or not signature:
        raise WebhookError(401, "missing signature headers")
    now = time.time() if now is None else now
    if abs(now - int(timestamp)) > MAX_SKEW_SECONDS:
        raise WebhookError(401, "timestamp outside tolerance (possible replay)")
    if not hmac.compare_digest(sign(secret, timestamp, body), signature):
        raise WebhookError(401, "bad signature")


@dataclass(frozen=True)
class Event:
    event_id: str
    event_type: str
    occurred_at: str
    source: str
    payload: dict

    def partition(self) -> str:
        d = datetime.fromisoformat(self.occurred_at.replace("Z", "+00:00"))
        return f"source={self.source}/event_type={self.event_type}/dt={d:%Y-%m-%d}"


def normalise(body: bytes, source: str) -> Event:
    try:
        raw = json.loads(body)
    except json.JSONDecodeError as e:
        raise WebhookError(400, f"invalid JSON: {e.msg}") from e
    missing = [k for k in ("id", "type", "created_at") if k not in raw]
    if missing:
        raise WebhookError(400, f"missing fields: {', '.join(missing)}")
    if raw["type"] not in ALLOWED_TYPES:
        raise WebhookError(422, f"unsupported event type {raw['type']!r}")
    return Event(
        event_id=str(raw["id"]),
        event_type=raw["type"],
        occurred_at=raw["created_at"],
        source=source,
        payload=raw.get("data", {}),
    )


def to_ndjson(events: list[Event]) -> dict[str, str]:
    """Group a batch into one NDJSON object per partition, de-duplicating on event_id (at-least-once delivery)."""
    seen: set[str] = set()
    out: dict[str, list[str]] = {}
    for e in events:
        if e.event_id in seen:
            continue
        seen.add(e.event_id)
        out.setdefault(e.partition(), []).append(json.dumps({**e.__dict__, "ingested_at": datetime.now(timezone.utc).isoformat()}))
    return {k: "\n".join(v) + "\n" for k, v in out.items()}
