# Lab 10 · Stripe payments: Payment Intents, idempotency and webhooks (skill 15)

> Shows the payment integration details that break real checkouts: idempotency keys, 3DS states, webhook signature verification, duplicate and out-of-order events, and refunds.

## The customer problem
A brand sees occasional double charges after timeouts, orders stuck in "pending" after 3-D Secure, and fulfilment triggered twice. Marketing's purchase conversions (CAPI) don't match finance.

## Architecture
```mermaid
flowchart LR
  B[Browser<br/>Payment Element] -->|client_secret only| ST[Stripe]
  S[Order service] -->|PaymentIntent create<br/>Idempotency-Key: order-…| ST
  ST -->|Stripe-Signature t=,v1=| W[/webhooks/stripe/]
  W --> V{verify HMAC<br/>+ tolerance}
  V --> M[state machine<br/>dedupe event.id<br/>ignore stale]
  M -->|paid, once| F[fulfil · CAPI purchase · receipt]
```

## What this proves
- **Payment Intents** with automatic payment methods; only the `client_secret` reaches the browser (reduced PCI scope)
- **Idempotency keys** derived from the order so retries never double-charge
- **Webhook signatures** implemented from the documented scheme and **cross-checked against `stripe.Webhook.construct_event`**, including secret rotation and replay tolerance
- **Order state machine** handling 3DS (`requires_action`), duplicates, out-of-order delivery, partial and full refunds, disputes
- Optional `live_test_mode.py` against your own Stripe **test** account (refuses live keys)

## Run it
```bash
cd labs/additions/10-stripe-payments && pytest -q tests        # 6 tests
export STRIPE_SECRET_KEY=sk_test_... && python -m payments.live_test_mode
stripe listen --forward-to localhost:8000/webhooks/stripe       # Stripe CLI
uvicorn payments.app:app --port 8000
```

## Production considerations
| Area | What I'd do for real |
|---|---|
| Security | Restricted API keys; webhook secret per endpoint; raw-body verification |
| Reliability | Persist events before processing; retry queue; reconcile with the Events API nightly |
| Measurement | Send CAPI/Enhanced Conversions purchase on `payment_intent.succeeded` with `event_id` = order id for dedupe |
| Agentic commerce | Stripe's agent toolkit/MCP and scoped, tokenised payment credentials for AI agents, with human-set spend limits |

## Interview talking points
- "Stripe doesn't guarantee webhook order, so my state machine ignores transitions that would move an order backwards."
- "Fire the purchase conversion from the webhook, not the thank-you page, and finance and marketing agree."
