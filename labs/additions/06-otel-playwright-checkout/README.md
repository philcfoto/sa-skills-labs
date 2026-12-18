# Lab 06 · Checkout reliability: OpenTelemetry + Playwright synthetics (skills 9, 10)

> Shows how to instrument once with OpenTelemetry and send anywhere, and how a Playwright synthetic journey checks both the user experience and the analytics tags, the modern version of what RapidSpike and Datadog Synthetics do.

## The customer problem
Checkout incidents are found by customers first. When they're found, nobody can tell whether payments, inventory or the front end failed, or whether the purchase tag stopped firing (so marketing data is silently wrong).

## Architecture
```mermaid
flowchart LR
  PW[Playwright journey<br/>desktop + mobile] -->|clicks, asserts tags| UI[Checkout page]
  UI -->|fetch + traceparent| API[FastAPI checkout<br/>OTel SDK]
  API --> INV[inventory.reserve span]
  API --> PAY[payment.authorise span]
  API -->|OTLP| COL[OTel Collector<br/>scrub · tail-sample · batch]
  COL --> J[Jaeger]
  COL -.-> DD[Datadog / New Relic / Grafana]
  UI -->|/collect| TAG[analytics beacons]
```

## What this proves
- **OpenTelemetry:** resource attributes, nested spans with semantic-convention attributes, error status + recorded exceptions, **W3C trace context** continuation, business metrics (counter, histogram), exporter chosen by config
- **Collector:** memory limiter, PII scrub, **tail sampling** (keep all errors and slow traces), swap backends without code changes
- **Playwright:** auto-waiting locators, network interception for **tag QA** (data layer and beacon agree with the order), journey timing budget, trace/screenshot/video on failure, API-level pre-flight check, two device profiles
- Chaos switches (`?fail=payment`, `?slow=inventory`) for demoing alerts

## Run it
```bash
cd labs/additions/06-otel-playwright-checkout
pip install -r requirements.txt && pytest -q tests          # 5 OTel tests (in-memory exporter)
docker compose up -d --build                                 # app :8000, Jaeger UI :16686
cd synthetic && npx playwright install chromium && npm run test:e2e   # 6 browser checks
```
Open http://localhost:8000/?fail=payment, then find the red trace in Jaeger.

## Production considerations
| Area | What I'd do for real |
|---|---|
| Sampling | Tail sampling in a Collector tier; head sampling at the SDK for very high volume |
| Privacy | Hash or drop user identifiers in the Collector; never put raw emails on spans |
| Synthetics | Run the journey every 5 min from 3 regions; alert on 2 consecutive failures; SLO burn-rate alerts → PagerDuty → Slack |
| Tag QA | Run the tag assertions on every release in CI, not just in production |

## Interview talking points
- "OTel means the customer can change APM vendor without re-instrumenting; the Collector is where vendor choice lives."
- "My synthetic checks the purchase tag as well as the button, because broken tracking is an outage for marketing."
