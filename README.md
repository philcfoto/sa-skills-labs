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
| 🃏 **[qa-flashcards.csv](qa-flashcards.csv)** | **1,485 Q&As** (138 vendors × 10, plus 21 recommended additions × 5) ready to import to Anki/Quizlet |

## Core skills labs: SQL · Python · JavaScript · APIs
All four share one synthetic ESP dataset and a local mock API, and all run in CI. See **[labs/README.md](labs/README.md)**.

| Track | Highlights | Checks |
|---|---|---|
| [SQL](labs/sql) | SQL Server 2022 in Docker; ESP schema (Adobe Campaign, Acoustic, Dotdigital, Klaviyo); **30 graded exercises** with solutions | 30/30 solutions verified |
| [Python](labs/python) | Resilient API client, PII hashing, **Meta CAPI + Google Ads** conversions, signed webhooks, pandas RFM, FX portfolio | 21 tests |
| [JavaScript](labs/javascript) | GA4 data layer + validator, fetch client, Web Crypto hashing, Node webhook server, SPA page views | 7 tests |
| [APIs](labs/apis) | Postman collection: pagination, rate limits, idempotency, webhooks, CAPI, Google Ads, Shopify, Stripe, market data | 25 Newman assertions |

## Recommended-additions labs: 13 labs for the 22 skills in `skills/17`
TypeScript, GraphQL, Snowflake, BigQuery, dbt, Docker, Terraform, Kafka, OpenTelemetry, Playwright, TCF/GPP consent, clean rooms, retail media, OAuth/PKCE, Stripe, edge compute, Claude platform, cloud agent platforms and C4. All run offline and in CI. See **[labs/additions/README.md](labs/additions/README.md)**.

| Lab | Highlights | Checks |
|---|---|---|
| [01 TypeScript MCP server](labs/additions/01-typescript-mcp-server) | zod schemas, typed domain, read-only default, human approval token | `tsc --strict` + 7 tests |
| [02 GraphQL storefront](labs/additions/02-graphql-commerce) | Shopify-style calculated query cost + leaky-bucket throttle, cursor pagination, `userErrors` | 8 tests |
| [03 Composable CDP](labs/additions/03-composable-cdp-dbt) | dbt on DuckDB/Snowflake/BigQuery, semantic layer, GA4 export + BigQuery ML, Snowflake sharing, diff-based reverse ETL | `dbt build` 38/38 + 7 tests |
| [04 Webhook pipeline](labs/additions/04-docker-terraform-webhooks) | Docker locally, Terraform module on AWS (API GW → Lambda → SQS+DLQ → S3) | 6 tests + `terraform validate` |
| [05 Kafka / Redpanda](labs/additions/05-kafka-event-streaming) | murmur2 partitioner (Kafka test vectors), schema registry compatibility, consumer groups, DLQ, replay | 5 tests |
| [06 Checkout reliability](labs/additions/06-otel-playwright-checkout) | OpenTelemetry spans/metrics + Collector tail sampling; Playwright journey with tag QA | 5 tests + 6 browser checks |
| [07 Consent](labs/additions/07-consent-tcf-gpp) | TCF 2.2 TC string codec, GPP header (IAB vectors), `__tcfapi`, Consent Mode v2 + GPC | 6 tests |
| [08 Clean room + retail media](labs/additions/08-clean-room-retail-media) | Templates, k-thresholds, differential privacy, audit; lift and ROAS vs iROAS | 7 tests |
| [09 OAuth 2.1 + PKCE](labs/additions/09-ciam-oauth-pkce) | Mock CIAM + MCP resource server: RFC 9728 discovery, audience binding, refresh-token reuse detection | 8 tests |
| [10 Stripe payments](labs/additions/10-stripe-payments) | Idempotency keys, webhook signatures (cross-checked with the Stripe SDK), 3DS/refund state machine | 6 tests |
| [11 Edge experimentation](labs/additions/11-edge-experimentation) | One core on Cloudflare Workers, Vercel and Netlify; consent-aware sticky bucketing | 9 tests |
| [12 Claude agent + Skills](labs/additions/12-claude-agent-skills) | Messages API tool loop, Agent SDK, Agent Skill, CLAUDE.md, evals; Bedrock/Vertex portable | 7 tests |
| [13 Architecture as code](labs/additions/13-architecture-as-code) | C4 in Structurizr DSL + Mermaid sequence/flow/state diagrams | 3 lint checks |
| [Write-ups](labs/additions/14-writeups) | Contentsquare, Fivetran/dbt/RudderStack, cloud agent platforms, AWS SA cert plan | — |

## Runnable demos
| Demo | What it proves | Status |
|---|---|---|
| [`demos/martech-mcp-server`](demos/martech-mcp-server) | MCP server design: task-shaped tools, read-only default, human approval, consent-aware, privacy-safe; stdio + Streamable HTTP; 8 tests | ✅ Built |
| [`demos/datalayer-consent-demo`](demos/datalayer-consent-demo) | GA4 e-commerce data layer, Consent Mode v2 sequencing, transaction_id + event_id dedupe, hashed PII gated by consent | ✅ Built |
| `demos/composable-cdp-abandoned-basket` | Segment → BigQuery → dbt → Hightouch → Klaviyo | 📝 Spec in `skills/03` |
| `demos/headless-commerce-journey` | Shopify Storefront API + webhooks + Playwright synthetic → Datadog | 📝 Spec in `skills/07` |
| `demos/checkout-reliability-observability` | Synthetic + RUM + OTel + SLO → PagerDuty/Slack → ServiceNow; Datadog MCP | 📝 Spec in `skills/10` |
| `demos/propensity-model-to-activation` | XGBoost/MLflow on Databricks Free Edition → audience activation | 📝 Spec in `skills/13` |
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
| 17 | [**Recommended additions**](skills/17-recommended-additions.md) ([labs](labs/additions)) | TypeScript, GraphQL, Snowflake, dbt, Docker, Terraform, Kafka, OTel, Playwright, CMPs/TCF, clean rooms, retail media, CIAM, Stripe, edge, Contentsquare, Fivetran/RudderStack, Claude platform, cloud agent platforms, C4/Mermaid, cloud cert |

*Core SQL, Python, JavaScript and API skills have their own hands-on track in [`labs/`](labs/), so the skills guides don't repeat them.*

## Repo layout
```
├── ARCHITECTURE.md      reference architecture + demo stories
├── ROADMAP.md           12-week plan
├── VENDOR-STATUS.md     rebrands / sunsets with sources
├── qa-flashcards.csv    all Q&As for spaced repetition
├── skills/              17 category guides
├── labs/                SQL · Python · JavaScript · APIs (shared data + mock API)
│   └── additions/       13 labs + write-ups for the skills/17 recommended additions
├── demos/               runnable demos (+ specs to build)
├── docs/                legacy migration playbooks
├── templates/           lab README template
└── .github/workflows/   CI (tests for labs and demos)
```

## Licence
MIT for code. Written content © Phil Carpenter, shared under CC BY 4.0.
