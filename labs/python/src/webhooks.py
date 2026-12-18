"""
Lab P4: a webhook receiver that does the four things vendors' docs insist on:
  1. verify the HMAC signature over the *raw* body (constant-time compare)
  2. reject stale timestamps (replay protection)
  3. dedupe by event id (webhooks are delivered at-least-once)
  4. acknowledge fast (2xx), process asynchronously

Run:  uvicorn labs.python.src.webhooks:app --port 8090
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request

SECRET = os.getenv("WEBHOOK_SECRET", "whsec_lab_secret")
TOLERANCE_SECONDS = 300

app = FastAPI(title="Lab webhook receiver")
SEEN_EVENT_IDS: set[str] = set()
PROCESSED: list[dict] = []


def compute_signature(raw_body: bytes, timestamp: int, secret: str = SECRET) -> str:
    return hmac.new(secret.encode(), f"{timestamp}.".encode() + raw_body, hashlib.sha256).hexdigest()


def verify(raw_body: bytes, header: str, secret: str = SECRET, now: int | None = None) -> bool:
    try:
        parts = dict(p.split("=", 1) for p in header.split(","))
        ts, sig = int(parts["t"]), parts["v1"]
    except (ValueError, KeyError):
        return False
    now = now or int(time.time())
    if abs(now - ts) > TOLERANCE_SECONDS:
        return False
    return hmac.compare_digest(compute_signature(raw_body, ts, secret), sig)


def process(event: dict) -> None:
    # e.g. forward to CDP, enqueue to Pub/Sub, update CRM ...
    PROCESSED.append(event)


@app.post("/webhooks/orders")
async def receive(request: Request, background: BackgroundTasks,
                  x_lab_signature: str = Header(...)) -> dict:
    raw = await request.body()                       # raw bytes, NOT re-serialised JSON
    if not verify(raw, x_lab_signature):
        raise HTTPException(status_code=401, detail="invalid signature")
    event = json.loads(raw)
    if event["id"] in SEEN_EVENT_IDS:
        return {"received": True, "duplicate": True}
    SEEN_EVENT_IDS.add(event["id"])
    background.add_task(process, event)
    return {"received": True, "duplicate": False}
