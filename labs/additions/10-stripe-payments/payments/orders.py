"""Order service on Stripe Payment Intents.

* create_payment_intent: idempotency key derived from the order, so a retried request (timeout,
  double click) can never create two charges
* handle_event: webhook-driven state machine; idempotent on event.id; ignores stale transitions
  because Stripe does not guarantee delivery order
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

# Allowed transitions. Anything else (e.g. succeeded → processing arriving late) is ignored.
TRANSITIONS: dict[str, set[str]] = {
    "created": {"requires_action", "processing", "paid", "failed", "canceled"},
    "requires_action": {"processing", "paid", "failed", "canceled"},  # 3DS / SCA challenge
    "processing": {"paid", "failed"},
    "failed": {"requires_action", "processing", "paid", "canceled"},  # customer retries with a new card
    "paid": {"refunded", "partially_refunded", "disputed"},
    "partially_refunded": {"refunded", "disputed"},
    "refunded": set(),
    "canceled": set(),
    "disputed": {"paid", "refunded"},
}

EVENT_TO_STATE = {
    "payment_intent.requires_action": "requires_action",
    "payment_intent.processing": "processing",
    "payment_intent.succeeded": "paid",
    "payment_intent.payment_failed": "failed",
    "payment_intent.canceled": "canceled",
    "charge.dispute.created": "disputed",
}


class PaymentIntents(Protocol):
    def create(self, **params: Any) -> Any: ...


@dataclass
class Order:
    order_id: str
    amount_pence: int
    currency: str = "gbp"
    status: str = "created"
    payment_intent_id: str | None = None
    history: list[str] = field(default_factory=list)


@dataclass
class OrderService:
    payment_intents: PaymentIntents
    orders: dict[str, Order] = field(default_factory=dict)
    seen_events: set[str] = field(default_factory=set)
    side_effects: list[str] = field(default_factory=list)

    def create_payment_intent(self, order: Order, customer_email_hash: str | None = None) -> dict:
        self.orders.setdefault(order.order_id, order)
        pi = self.payment_intents.create(
            amount=order.amount_pence,
            currency=order.currency,
            automatic_payment_methods={"enabled": True},
            metadata={"order_id": order.order_id, **({"email_sha256": customer_email_hash} if customer_email_hash else {})},
            idempotency_key=f"order-{order.order_id}-pi-v1",
        )
        order.payment_intent_id = pi["id"]
        # The browser gets only the client_secret, to confirm with Stripe.js / Payment Element (keeps you in SAQ A scope).
        return {"payment_intent_id": pi["id"], "client_secret": pi["client_secret"]}

    def _order_for(self, obj: dict) -> Order | None:
        oid = (obj.get("metadata") or {}).get("order_id")
        return self.orders.get(oid) if oid else None

    def handle_event(self, event: dict) -> str:
        if event["id"] in self.seen_events:
            return "duplicate"
        self.seen_events.add(event["id"])
        obj = event["data"]["object"]
        etype = event["type"]
        if etype == "charge.refunded":
            new_state = "refunded" if obj.get("amount_refunded") == obj.get("amount") else "partially_refunded"
        else:
            new_state = EVENT_TO_STATE.get(etype)
        if new_state is None:
            return "ignored"
        order = self._order_for(obj)
        if order is None:
            return "unknown_order"
        if new_state not in TRANSITIONS[order.status]:
            return f"stale:{order.status}->{new_state}"
        order.history.append(f"{order.status}->{new_state}")
        order.status = new_state
        if new_state == "paid":
            self.side_effects += [f"fulfil:{order.order_id}", f"capi_purchase:{order.order_id}", f"email_receipt:{order.order_id}"]
        return new_state
