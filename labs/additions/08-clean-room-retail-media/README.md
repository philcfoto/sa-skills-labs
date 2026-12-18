# Lab 08 · Data clean room + retail media measurement (skills 12, 13)

> Shows how a retailer and a brand measure a retail media campaign without sharing customer rows: approved query templates, hashed-email joins, aggregation thresholds, differential privacy, an audit log, and the gap between platform ROAS and incremental ROAS.

## The customer problem
A CPG brand spends £25k with a grocer's retail media network. The network reports a 3.8× ROAS. The brand's CFO asks how much of that would have happened anyway. Neither side will hand over customer-level data.

## Architecture
```mermaid
flowchart LR
  R[(Retailer<br/>loyalty + purchases)] -->|SHA-256 email| CR
  B[(Brand<br/>CRM + exposure log)] -->|SHA-256 email| CR
  subgraph CR [Clean room]
    J[join on hem] --> T{approved template?}
    T -->|overlap / overlap_by / lift| K[k ≥ 50 threshold]
    K --> N[optional Laplace noise, ε budget]
    N --> L[audit log]
  end
  CR -->|aggregates only| OUT[Lift, iROAS, overlap by region]
```

## What this proves
- **Clean room controls:** template allowlist, join on agreed identity key, aggregation thresholds (per group *and* per test arm), **differential privacy** with a spendable ε budget, query audit log
- **Closed-loop incrementality:** randomised holdout, relative lift with a z-score; recovers the planted 25% lift (≈22%, z≈5)
- **Retail media economics:** platform ROAS (3.76×) vs **iROAS** (0.67×); only ~18% of credited buyers were incremental
- Vendor mapping: Snowflake / AWS Clean Rooms / Google Ads Data Hub / LiveRamp (Habu) / InfoSum; networks: Amazon Ads, Criteo, Citrus Ad (Epsilon), Rokt, Tesco/dunnhumby

## Run it
```bash
cd labs/additions/08-clean-room-retail-media
python run_demo.py              # walkthrough with blocked queries and the audit log
pytest -q tests                 # 7 tests
```

## Production considerations
| Area | What I'd do for real |
|---|---|
| Identity | RampID / UID2 / hashed email with agreed normalisation; match-rate reporting |
| Governance | Data contract per collaboration: allowed templates, outputs, retention, who can run what |
| Privacy | Thresholds + DP on outputs; no row-level exports; DPIA for both parties |
| Measurement | Pre-registered holdout design; geo tests where user-level holdout isn't possible |

## Interview talking points
- "Platform ROAS counts every exposed buyer; iROAS counts only the lift over control. That gap is the conversation to have with a brand."
- "A clean room is a set of controls, not a database: templates, thresholds, noise and audit."
