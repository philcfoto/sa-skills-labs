"""Checkout service instrumented with OpenTelemetry.

The journey: POST /api/checkout → reserve inventory → authorise payment → confirm order.
Each step is a child span with semantic-convention attributes; failures set span status and
record exceptions; business metrics (checkouts, revenue, latency) are emitted alongside traces.
Chaos switches (?fail=payment, ?slow=inventory) let the synthetic test and alerting be demoed.
"""
from __future__ import annotations

import random
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from opentelemetry import metrics, trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.trace import Status, StatusCode
from pydantic import BaseModel, Field

STATIC = Path(__file__).parent / "static"
PRICES = {"trail-jacket": 129.0, "wool-socks": 14.0, "rain-shell": 149.0}
beacons: list[dict] = []  # analytics hits received at /collect (what a tag QA test inspects)


class Line(BaseModel):
    sku: str
    qty: int = Field(ge=1, le=10)


class CheckoutRequest(BaseModel):
    lines: list[Line]
    email_hash: str | None = None


class PaymentDeclined(Exception):
    pass


def create_app() -> FastAPI:
    tracer = trace.get_tracer("checkout")
    meter = metrics.get_meter("checkout")
    checkouts = meter.create_counter("checkout.completed", unit="{checkout}", description="Completed checkouts")
    failures = meter.create_counter("checkout.failed", unit="{checkout}", description="Failed checkouts by reason")
    revenue = meter.create_counter("checkout.revenue", unit="GBP", description="Revenue from completed checkouts")
    latency = meter.create_histogram("checkout.duration", unit="ms", description="End-to-end checkout latency")

    app = FastAPI(title="Checkout (OTel lab)")

    def reserve_inventory(lines: list[Line], slow: bool) -> None:
        with tracer.start_as_current_span("inventory.reserve", kind=trace.SpanKind.CLIENT) as span:
            span.set_attribute("peer.service", "inventory")
            span.set_attribute("app.cart.line_count", len(lines))
            time.sleep(1.2 if slow else random.uniform(0.005, 0.02))
            unknown = [l.sku for l in lines if l.sku not in PRICES]
            if unknown:
                span.set_status(Status(StatusCode.ERROR, "unknown sku"))
                raise HTTPException(422, f"Unknown SKU: {', '.join(unknown)}")

    def authorise_payment(amount: float, fail: bool) -> str:
        with tracer.start_as_current_span("payment.authorise", kind=trace.SpanKind.CLIENT) as span:
            span.set_attribute("peer.service", "payments")
            span.set_attribute("app.payment.amount", amount)
            span.set_attribute("app.payment.currency", "GBP")
            time.sleep(random.uniform(0.01, 0.03))
            if fail:
                err = PaymentDeclined("card_declined")
                span.record_exception(err)
                span.set_status(Status(StatusCode.ERROR, "card_declined"))
                raise err
            return f"pi_{uuid.uuid4().hex[:12]}"

    @app.post("/api/checkout")
    def checkout(req: CheckoutRequest, request: Request):
        started = time.perf_counter()
        fail = request.query_params.get("fail") == "payment"
        slow = request.query_params.get("slow") == "inventory"
        with tracer.start_as_current_span("checkout.process") as span:
            amount = round(sum(PRICES.get(l.sku, 0) * l.qty for l in req.lines), 2)
            span.set_attribute("app.order.amount", amount)
            span.set_attribute("app.cart.item_count", sum(l.qty for l in req.lines))
            # Never put raw PII on spans; a hash or nothing.
            span.set_attribute("app.customer.has_email_hash", bool(req.email_hash))
            try:
                reserve_inventory(req.lines, slow)
                payment_id = authorise_payment(amount, fail)
            except PaymentDeclined as e:
                failures.add(1, {"reason": str(e)})
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise HTTPException(402, "Payment declined") from e
            except HTTPException as e:
                failures.add(1, {"reason": "validation"})
                span.set_status(Status(StatusCode.ERROR, e.detail))
                raise
            order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
            span.set_attribute("app.order.id", order_id)
            checkouts.add(1)
            revenue.add(amount)
            latency.record((time.perf_counter() - started) * 1000, {"outcome": "success"})
            trace_id = format(span.get_span_context().trace_id, "032x")
            return {"order_id": order_id, "payment_id": payment_id, "amount": amount, "currency": "GBP", "trace_id": trace_id}

    @app.post("/collect", status_code=204)
    async def collect(request: Request):
        beacons.append(await request.json())

    @app.get("/api/beacons")
    def list_beacons():
        return beacons

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/")
    def page():
        return FileResponse(STATIC / "checkout.html")

    FastAPIInstrumentor.instrument_app(app)  # server spans + W3C traceparent extraction
    return app
