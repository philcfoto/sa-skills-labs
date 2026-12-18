"""Local stand-in for API Gateway + SQS + S3, run by docker compose.
The same pipeline.core code is used, so what you test locally is what ships to Lambda."""
import os
import queue
import threading
import time
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request

from pipeline.core import WebhookError, normalise, to_ndjson, verify_signature

SECRET = os.environ.get("WEBHOOK_SECRET", "dev-secret-change-me")
LANDING = Path(os.environ.get("LANDING_DIR", "/data/landing"))
BATCH_SECONDS = float(os.environ.get("BATCH_SECONDS", "2"))

app = FastAPI(title="Webhook pipeline (local)")
q: "queue.Queue" = queue.Queue()


def flush_forever():
    while True:
        time.sleep(BATCH_SECONDS)
        batch = []
        while not q.empty():
            batch.append(q.get())
        for partition, body in to_ndjson(batch).items():
            path = LANDING / partition
            path.mkdir(parents=True, exist_ok=True)
            (path / f"{time.time_ns()}.ndjson").write_text(body)


threading.Thread(target=flush_forever, daemon=True).start()


@app.get("/health")
def health():
    return {"status": "ok", "queued": q.qsize()}


@app.post("/webhooks/{source}", status_code=202)
async def webhook(source: str, request: Request, x_webhook_timestamp: str | None = Header(None), x_webhook_signature: str | None = Header(None)):
    body = await request.body()
    try:
        verify_signature(SECRET, x_webhook_timestamp, x_webhook_signature, body)
        e = normalise(body, source)
    except WebhookError as err:
        raise HTTPException(err.status, str(err)) from err
    q.put(e)
    return {"accepted": e.event_id}
