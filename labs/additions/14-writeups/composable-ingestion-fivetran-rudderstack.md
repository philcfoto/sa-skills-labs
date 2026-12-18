# Census/Fivetran and RudderStack: composable CDP alternatives (skill 18)

> Companion to lab 03 (dbt + reverse ETL). Checked December 2026.

## The 2025 consolidation you need to know
- **Fivetran acquired Census** (announced 1 May 2025), adding reverse ETL to its ELT connectors, so one vendor now moves data both into and out of the warehouse.
- **Fivetran also bought Tobiko Data** (SQLMesh, a dbt alternative) and then **agreed to merge with dbt Labs** (announced October 2025) in an all-stock deal. The combined company covers ingestion, transformation and activation.
- **SA implication:** customers will ask whether to buy the bundle or stay best-of-breed. Neutral framing: the bundle means fewer contracts and one support path; best-of-breed means more negotiating leverage and less lock-in. dbt Core stays open source, so lab 03's models are portable either way.

## Where each piece sits
```mermaid
flowchart LR
  subgraph Ingest
    F[Fivetran / Airbyte<br/>SaaS + DB ELT]
    R[RudderStack / Segment<br/>event streams]
  end
  subgraph Warehouse
    W[(Snowflake · BigQuery · Databricks)]
    D[dbt models + tests + semantic layer]
  end
  subgraph Activate
    C[Census / Hightouch<br/>reverse ETL]
  end
  F --> W
  R --> W
  W --- D
  W --> C --> E[ESP · ads · CRM]
```

## RudderStack vs Segment (the question I'd expect)
| | RudderStack | Segment (Twilio) |
|---|---|---|
| Positioning | Warehouse-first, developer-led | Packaged CDP with a large integration catalogue |
| Data residency | Self-host / hybrid data plane options | SaaS |
| Pricing driver | Events | MTUs / events (plan-dependent) |
| Strengths | Cost at scale, transformations in code, warehouse as source of truth | Ecosystem, Protocols governance, marketer-friendly UI |
| Pick it when | Data team owns the pipeline, high volume, warehouse already central | Marketing owns it, speed to value, broad destination needs |

## How lab 03 maps
| Lab component | Production equivalent |
|---|---|
| `esp_source()` macro reading CSVs | Fivetran/Airbyte connector landing `esp_raw.*` |
| `stg_ → int_ → marts` + tests | dbt Cloud / Core job (or SQLMesh) |
| `metrics.yml` | dbt Semantic Layer queried by BI and AI agents |
| `sync_audience.py` diff + hashed payloads | Census / Hightouch sync with match keys |

## Sources
- TechCrunch, [Fivetran acquires Census](https://techcrunch.com/2025/05/01/fivetran-acquires-census-to-become-end-to-end-data-movement-platform/) (May 2025)
- TechTarget, [Fivetran, dbt Labs merge](https://www.techtarget.com/searchdatamanagement/news/366632699/Fivetran-DBT-Labs-merge-to-add-complementary-capabilities) (Oct 2025)
- TechTarget, [Fivetran's Tobiko Data acquisition](https://www.techtarget.com/data-technologies/news/366630327/Fivetrans-Tobiko-Data-acquisition-aids-data-transformation)
