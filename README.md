# Solutions Architect Skills Labs

**Hands-on refresher labs, demos and interview Q&A covering a 15-year martech / customer-experience Solutions Architect toolkit**: CDP, analytics and tagging, experimentation, commerce, messaging, CRM, advertising signals, observability, cloud and AI agents (MCP).

Built by **Phil Carpenter**, Solutions Architect (Adobe, Attentive, IBM Watson Marketing / Acoustic, RapidSpike).

> Everything here uses **synthetic or public data**, sandbox/free-tier accounts, and no customer information. Vendor names are used descriptively; this repo isn't affiliated with any vendor.

---

## Start here
| | |
|---|---|
| 🗺️ **[ARCHITECTURE.md](ARCHITECTURE.md)** | Reference architecture of a composable CX stack + 10 demo stories |
| 📅 **[ROADMAP.md](ROADMAP.md)** | 12-week build plan, ordered by interview value |
| 🔄 **[VENDOR-STATUS.md](VENDOR-STATUS.md)** | 2024–2026 rebrands, acquisitions and sunsets (Adobe CX Enterprise, Data 360, SitecoreAI…) |
| 🃏 **[qa-flashcards.csv](qa-flashcards.csv)** | **1,625 Q&As** (146 vendors/topics × 10, 21 recommended additions × 5, plus the JSON and Adtech labs' top 10s and the Postman expert and Databricks top 20s) ready to import to Anki/Quizlet |

## Core skills labs: SQL · Python · JavaScript · APIs · Postman expert · JSON · Adtech · Databricks
The first five share one synthetic ESP dataset and a local mock API; the JSON lab covers the payload design underneath all of them, and the Adtech lab covers the programmatic and clean-room stack, and the Databricks lab turns the shared dataset into a governed lakehouse. All eight run in CI. See **[labs/README.md](labs/README.md)**.

| Track | Highlights | Checks |
|---|---|---|
| [SQL](labs/sql) | SQL Server 2022 in Docker; ESP schema (Adobe Campaign, Acoustic, Dotdigital, Klaviyo); **30 graded exercises** with solutions | 30/30 solutions verified |
| [Python](labs/python) | Resilient API client, PII hashing, **Meta CAPI + Google Ads** conversions, signed webhooks, pandas RFM, FX portfolio | 21 tests |
| [JavaScript](labs/javascript) | GA4 data layer + validator, fetch client, Web Crypto hashing, Node webhook server, SPA page views | 7 tests |
| [APIs](labs/apis) | Postman collection: pagination, rate limits, idempotency, webhooks, CAPI, Google Ads, Shopify, Stripe, market data | 25 Newman assertions |
| [**Postman expert**](labs/postman-expert) | **New:** OpenAPI 3.1 contract → generated collection with a coverage gate; OAuth2 token cache + self-healing 401; ETags, If-Match, JSON Merge Patch; problem+json; async polling loop; data-driven CSV; Spectral governance; Newman + Postman CLI in CI; Postman API publishing | 187 Newman assertions + 16 tests |
| [JSON](labs/json) | JSON Schema contracts + breaking-change check, money/ID/timestamp pitfalls, mapping, Merge Patch vs JSON Patch, NDJSON bulk, signatures, jq, DuckDB/SQL Server JSON; **top-10 SA Q&A** | 30 tests |
| [**Databricks**](labs/databricks) | **New:** medallion on Delta (quarantine, dedupe, RFM, consent-safe audience), MERGE + CDF, consent SCD2, time travel, liquid clustering, Unity Catalog grants/row filter/mask, Spark Declarative Pipelines with AUTO CDC, MLflow propensity model, SQL Statement Execution + Jobs API clients (Python + JS), bundle + Free Edition notebooks; **top-20 SA Q&A** | 21 tests + 8 JS tests |
| [Adtech](labs/adtech) | **New:** OpenRTB 2.6 + Prebid buckets + toy DSP, **UID2** encrypted token API, **CM360** Floodlight + offline conversions, **DV360** v4 line items, **Amazon Ads** v3 reports + **AMC** SQL with aggregation thresholds, **TikTok** Events API + dedupe, **LiveRamp**-style partner IDs + clean-room lift; **top-10 SA Q&A** | 34 tests |

## Runnable demos
| Demo | What it proves | Status |
|---|---|---|
| [`demos/martech-mcp-server`](demos/martech-mcp-server) | MCP server design: task-shaped tools, read-only default, human approval, consent-aware, privacy-safe; stdio + Streamable HTTP; 8 tests | ✅ Built |
| [`demos/datalayer-consent-demo`](demos/datalayer-consent-demo) | GA4 e-commerce data layer, Consent Mode v2 sequencing, transaction_id + event_id dedupe, hashed PII gated by consent | ✅ Built |
| `demos/composable-cdp-abandoned-basket` | Segment → BigQuery → dbt → Hightouch → Klaviyo | 📝 Spec in `skills/03` |
| `demos/headless-commerce-journey` | Shopify Storefront API + webhooks + Playwright synthetic → Datadog | 📝 Spec in `skills/07` |
| `demos/checkout-reliability-observability` | Synthetic + RUM + OTel + SLO → PagerDuty/Slack → ServiceNow; Datadog MCP | 📝 Spec in `skills/10` |
| `demos/propensity-model-to-activation` | MLflow on Databricks Free Edition → audience activation | ✅ Built as [labs/databricks](labs/databricks) D5 |
| …plus ~12 more lab specs | See each skills file's "Category lab" | 📝 |

## Skills guides (refresh bullets · lab · GitHub demo · top-10 Q&A per vendor)
| # | Category | Vendors / skills |
|---|---|---|
| 01 | [CMS](skills/01-cms.md) | Optimizely, AEM, Contentful, Sitecore (SitecoreAI), WordPress, Drupal, Joomla, Storyblok |
| 02 | [Experimentation](skills/02-experimentation.md) | Optimizely, Adobe Target, VWO, AB Tasty, Maxymiser (legacy) |
| 03 | [CDP & data](skills/03-cdp-data.md) | AEP/RTCDP, Segment, Hightouch, Data 360, Tealium, mParticle, Bloomreach, Treasure Data, Amperity, Optimove |
| 04 | [Analytics & tagging](skills/04-analytics-tagging.md) | Adobe Analytics, CJA, GA4, Amplitude, Mixpanel, Heap, FullStory, Chartbeat, Conviva, AEP Tags, Tealium iQ, GTM, Ensighten, Commanders Act, Qubit Opentag |
| 05 | [Advertising & measurement](skills/05-advertising-measurement.md) | Meta (Ads Manager, Pixel, CAPI, catalogues), Google Ads, Enhanced Conversions, Merchant Center, Consent Mode v2, Google Ads API, Microsoft Ads |
| 06 | [BI](skills/06-bi.md) | Looker, Power BI, Tableau, QlikView |
| 07 | [Commerce](skills/07-commerce.md) | Adobe Commerce, Shopify, BigCommerce, WooCommerce, SFCC, HCL Commerce |
| 08 | [CRM](skills/08-crm.md) | Salesforce, HubSpot, Dynamics 365, SugarCRM, Creatio, Insightly |
| 09 | [Engagement & messaging](skills/09-engagement-messaging.md) | Attentive, Braze, Twilio, Klaviyo, Mailchimp, Adobe Campaign, AJO, Marketo, Zendesk, ServiceNow |
| 10 | [Monitoring & observability](skills/10-monitoring-observability.md) | RapidSpike, Datadog, New Relic, Dynatrace, mPulse, PagerDuty, Opsgenie, Slack/Teams webhooks |
| 11 | [Development](skills/11-development.md) | Django, Flask, FastAPI, Node.js, React, Next.js, jQuery, HTML5, CSS3, Tailwind, Bootstrap, PHP, ASP.NET, GitHub, Cursor |
| 12 | [Data & cloud](skills/12-data-cloud.md) | AWS, Azure, GCP, IBM Cloud |
| 13 | [AI & ML (CV)](skills/13-ai-ml-cv.md) | TensorFlow, PyTorch, scikit-learn, Keras, XGBoost, Databricks, OpenAI, UiPath |
| 14 | [**New AI skills**](skills/14-ai-mcp-llm-new.md) | MCP, LLM APIs, prompt/context engineering, RAG, agents, evals, AI governance, low-code agents, agentic commerce |
| 15 | [Delivery & productivity](skills/15-delivery-productivity.md) | PRINCE2, Agile, Scrum, Waterfall, Jira, Workfront, Confluence, Monday, ClickUp, Trello, Airtable, M365, Copilot, Teams, Slack |
| 16 | [SEO & social](skills/16-seo-social.md) | Semrush, Ahrefs, Screaming Frog, Sprinklr, Brandwatch, Meltwater |
| 17 | [**Recommended additions**](skills/17-recommended-additions.md) | TypeScript, GraphQL, Snowflake, dbt, Docker, Terraform, Kafka, OTel, Playwright, CMPs/TCF, clean rooms, retail media, CIAM, Stripe, edge, Contentsquare, Fivetran/RudderStack, Claude platform, cloud agent platforms, C4/Mermaid, cloud cert |
| 18 | [**Adtech platforms (gap-fill)**](skills/18-adtech-platforms.md) | Programmatic foundations (OpenRTB, Prebid, sellers.json, TCF), The Trade Desk (Kokai, UID2/EUID), DV360, Campaign Manager 360, Amazon Ads, Amazon Marketing Cloud, TikTok Events API, LiveRamp |
| 19 | [**Postman (expert track)**](skills/19-postman.md) | Postman 12 (Native Git, Collection v3, Postman CLI, Agent Mode, MCP), 10-day sprint, proof-of-expertise checklist, interoperability map, top-20 Q&A |

*Core SQL, Python, JavaScript, API, Postman, JSON, adtech and Databricks skills have their own hands-on track in [`labs/`](labs/), so the skills guides don't repeat them.*

## Repo layout
```
├── ARCHITECTURE.md      reference architecture + demo stories
├── ROADMAP.md           12-week plan
├── VENDOR-STATUS.md     rebrands / sunsets with sources
├── qa-flashcards.csv    all Q&As for spaced repetition
├── skills/              19 category guides
├── labs/                SQL · Python · JavaScript · APIs · Postman expert · JSON · Adtech · Databricks (shared data + mock API)
├── demos/               runnable demos (+ specs to build)
├── docs/                legacy migration playbooks
├── templates/           lab README template
└── .github/workflows/   CI (tests for labs and demos)
```

## Licence
MIT for code. Written content © Phil Carpenter, shared under CC BY 4.0.
