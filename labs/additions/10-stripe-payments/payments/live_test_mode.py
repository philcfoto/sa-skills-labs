"""Optional: run against your own Stripe account in TEST mode.

    export STRIPE_SECRET_KEY=sk_test_...      # Dashboard → Developers → API keys (test mode)
    python -m payments.live_test_mode
    stripe listen --forward-to localhost:8000/webhooks/stripe   # Stripe CLI, prints the whsec_ secret

Refuses to run with a live key.
"""
import os
import sys
import uuid

import stripe

from .orders import Order, OrderService


def main() -> None:
    key = os.environ.get("STRIPE_SECRET_KEY", "")
    if not key.startswith(("sk_test_", "rk_test_")):
        sys.exit("Set STRIPE_SECRET_KEY to a TEST mode key (sk_test_...). Live keys are refused.")
    client = stripe.StripeClient(key)

    class Adapter:
        def create(self, idempotency_key: str, **params):
            return client.v1.payment_intents.create(params=params, options={"idempotency_key": idempotency_key})

    svc = OrderService(Adapter())
    order = Order(order_id=str(uuid.uuid4())[:8], amount_pence=12900)
    first = svc.create_payment_intent(order)
    again = svc.create_payment_intent(order)  # same idempotency key → same PaymentIntent
    print("PaymentIntent:", first["payment_intent_id"], "| idempotent retry returned same id:", first["payment_intent_id"] == again["payment_intent_id"])
    confirmed = client.v1.payment_intents.confirm(first["payment_intent_id"], params={"payment_method": "pm_card_visa", "return_url": "https://example.com/return"})
    print("Status after confirming with test card pm_card_visa:", confirmed.status)


if __name__ == "__main__":
    main()
