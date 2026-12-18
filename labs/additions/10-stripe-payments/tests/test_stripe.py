import json
import sys
import time
from pathlib import Path

import pytest
import stripe
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from payments import app as app_module  # noqa: E402
from payments.orders import Order, OrderService  # noqa: E402
from payments.webhooks import SignatureError, signature_header, verify  # noqa: E402

SECRET = "whsec_test_lab"


class FakePaymentIntents:
    """Mimics Stripe's idempotency: same key → same object, no second charge."""

    def __init__(self):
        self.by_key, self.calls = {}, 0

    def create(self, idempotency_key, **params):
        self.calls += 1
        if idempotency_key not in self.by_key:
            n = len(self.by_key) + 1
            self.by_key[idempotency_key] = {"id": f"pi_{n}", "client_secret": f"pi_{n}_secret_x", **params}
        return self.by_key[idempotency_key]


def event(eid, etype, order_id, **obj):
    return {"id": eid, "object": "event", "type": etype, "data": {"object": {"id": "pi_1", "object": "payment_intent", "metadata": {"order_id": order_id}, **obj}}}


def test_our_verifier_agrees_with_the_official_sdk():
    payload = json.dumps(event("evt_1", "payment_intent.succeeded", "o1")).encode()
    header = signature_header(SECRET, payload)
    assert verify(payload, header, SECRET)["id"] == "evt_1"
    assert stripe.Webhook.construct_event(payload, header, SECRET).id == "evt_1"
    with pytest.raises(SignatureError):
        verify(payload.replace(b"o1", b"o2"), header, SECRET)
    with pytest.raises(stripe.SignatureVerificationError):
        stripe.Webhook.construct_event(payload.replace(b"o1", b"o2"), header, SECRET)


def test_replay_outside_tolerance_and_secret_rotation():
    payload = b'{"id":"evt_2"}'
    old = signature_header(SECRET, payload, timestamp=int(time.time()) - 3600)
    with pytest.raises(SignatureError, match="tolerance"):
        verify(payload, old, SECRET)
    t = int(time.time())
    rotated = f"{signature_header('whsec_old', payload, t)},{signature_header(SECRET, payload, t).split(',')[1]}"
    assert verify(payload, rotated, SECRET)["id"] == "evt_2"  # either v1 may match during rotation


def test_idempotency_key_prevents_double_charges():
    pis = FakePaymentIntents()
    svc = OrderService(pis)
    order = Order("o1", 12900)
    a = svc.create_payment_intent(order)
    b = svc.create_payment_intent(order)  # e.g. client retried after a timeout
    assert a == b and len(pis.by_key) == 1 and pis.calls == 2
    assert "client_secret" in a and "amount" not in a  # browser gets only what it needs


def test_state_machine_with_3ds_duplicates_and_out_of_order_events():
    svc = OrderService(FakePaymentIntents())
    svc.create_payment_intent(Order("o1", 5000))
    assert svc.handle_event(event("evt_a", "payment_intent.requires_action", "o1")) == "requires_action"
    assert svc.handle_event(event("evt_b", "payment_intent.succeeded", "o1")) == "paid"
    assert svc.handle_event(event("evt_b", "payment_intent.succeeded", "o1")) == "duplicate"
    assert svc.handle_event(event("evt_c", "payment_intent.processing", "o1")).startswith("stale")  # arrived late
    assert svc.orders["o1"].status == "paid"
    assert svc.side_effects.count("fulfil:o1") == 1  # fulfilled exactly once


def test_refunds_partial_then_full():
    svc = OrderService(FakePaymentIntents())
    svc.create_payment_intent(Order("o2", 10000))
    svc.handle_event(event("e1", "payment_intent.succeeded", "o2"))
    assert svc.handle_event(event("e2", "charge.refunded", "o2", amount=10000, amount_refunded=2500)) == "partially_refunded"
    assert svc.handle_event(event("e3", "charge.refunded", "o2", amount=10000, amount_refunded=10000)) == "refunded"


def test_webhook_endpoint_end_to_end():
    svc = OrderService(FakePaymentIntents())
    svc.create_payment_intent(Order("o3", 2500))
    app_module.service = svc
    client = TestClient(app_module.app)
    payload = json.dumps(event("evt_z", "payment_intent.succeeded", "o3")).encode()
    ok = client.post("/webhooks/stripe", content=payload, headers={"Stripe-Signature": signature_header(SECRET, payload), "content-type": "application/json"})
    assert ok.status_code == 200 and ok.json()["result"] == "paid"
    bad = client.post("/webhooks/stripe", content=payload, headers={"Stripe-Signature": "t=1,v1=deadbeef"})
    assert bad.status_code == 400
