# <Lab name>

> One-line value statement: *"Shows how <customer problem> is solved with <tools>, end to end."*

## The customer problem
2–3 sentences in business language (revenue, risk, efficiency).

## Architecture
```mermaid
flowchart LR
  A[Source] -->|protocol / auth| B[Processing]
  B --> C[Destination]
```

## What this proves (skills)
- Skill 1 (vendor/product)
- Skill 2
- Skill 3

## Run it
```bash
cp .env.example .env   # fill in your own sandbox keys; never commit .env
# setup steps
# run steps
```

## Walkthrough (2–3 min video)
1. Step and what to point out
2. …

## Production considerations
| Area | What I'd do for real |
|---|---|
| Security | secrets manager, least-privilege scopes, signature verification |
| Privacy | consent gating, PII hashing/minimisation, DPIA |
| Scale | queues, retries, idempotency, rate limits |
| Cost | pricing drivers, estimate |
| Operations | monitoring, alerting, runbook |

## Interview talking points
- …

## References
- Vendor docs links
