"""Webhook endpoint: uvicorn payments.app:app --port 8000"""
import os

from fastapi import FastAPI, Header, HTTPException, Request

from .orders import OrderService
from .webhooks import SignatureError, verify

app = FastAPI(title="Stripe webhooks (lab)")
SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "whsec_test_lab")
service: OrderService | None = None  # set by tests or a real bootstrap


@app.post("/webhooks/stripe")
async def stripe_webhook(request: Request, stripe_signature: str | None = Header(None)):
    raw = await request.body()  # raw bytes: re-serialised JSON would break the signature
    try:
        event = verify(raw, stripe_signature, SECRET)
    except SignatureError as e:
        raise HTTPException(400, str(e)) from e
    result = service.handle_event(event) if service else "no-service"
    # Return 2xx quickly for anything you have recorded; Stripe retries non-2xx for up to 3 days.
    return {"received": True, "result": result}
