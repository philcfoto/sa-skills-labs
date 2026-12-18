# 03 · CDP & Customer Data

**CV line:** Adobe Experience Platform, Bloomreach, Treasure Data, Tealium, Twilio Segment, Salesforce Data Cloud (now **Data 360**), Optimove, ROKT (mParticle), Amperity, Hightouch

## How a Solutions Architect talks about this category
Five capabilities, and every CDP mixes them differently:
1. **Collect**: SDKs, server events, batch/warehouse ingestion.
2. **Unify**: identity resolution (deterministic and/or probabilistic), a profile store.
3. **Segment**: real-time (streaming/edge) vs batch audiences, computed traits.
4. **Activate**: destinations (ads, ESP, personalisation), reverse ETL.
5. **Govern**: consent, data usage labels, data residency, deletion (GDPR right to erasure).

**Packaged CDP vs composable CDP.** Packaged CDPs (AEP, Data 360, Treasure Data, Bloomreach, Tealium AudienceStream, mParticle) keep their own profile store. Composable CDPs (Hightouch; Segment's warehouse-native features) use the customer's warehouse (Snowflake, BigQuery, Databricks) as the source of truth. Be ready to argue both sides.

| Vendor | Type | Free/hands-on route | Priority |
|---|---|---|---|
| Twilio Segment | Event pipeline + CDP | Free plan | ★★★ |
| Hightouch | Composable CDP / reverse ETL | Free tier | ★★★ |
| Adobe Experience Platform / RTCDP | Packaged enterprise CDP | Certified already; docs, Postman collections | ★★★ |
| Salesforce Data 360 | Packaged, zero-copy | Trailhead playgrounds / Data 360 Trailhead modules | ★★ |
| Tealium (iQ + EventStream + AudienceStream) | TMS-rooted CDP | Trial on request; docs | ★★ |
| mParticle by Rokt | Mobile-first CDP | Docs, open-source SDKs | ★★ |
| Bloomreach Engagement | CDP + marketing automation | Crash course done; academy | ★★ |
| Treasure Data | Enterprise CDP (AI-heavy) | Docs; trial on request | ★ |
| Amperity | Identity-first CDP (lakehouse) | Docs, Amperity Academy | ★ |
| Optimove | CRM marketing / customer-led | Docs | ★ |

> **2026 status:** Salesforce **Data Cloud → Data 360** (Dreamforce, Oct 2025). **Rokt acquired mParticle** (Jan 2025, US$300M), now "mParticle by Rokt". Sitecore and Adobe both now embed CDP inside AI-branded suites.

## Category lab: "Composable vs packaged, one retail scenario"
**Scenario:** Shopper browses → adds to basket → abandons → receives a personalised SMS/email → buys.
1. **Collect:** Fire `Product Viewed`, `Product Added`, `Checkout Started`, `Order Completed` (Segment spec) from the data layer demo site into **Segment (free)**.
2. **Warehouse:** Send to BigQuery (free sandbox) or DuckDB locally. Build `customers`, `events` and `abandoned_baskets` models (dbt core).
3. **Identity:** Write a simple deterministic identity-stitching model (anonymous_id ↔ user_id ↔ email hash).
4. **Activate:** Use **Hightouch (free)** to sync the `abandoned_baskets` audience to a Klaviyo/Braze/Mailchimp list or a Google Sheet.
5. **Contrast:** Write the AEP/Data 360 equivalent architecture as a diagram (schema → identity graph → segment → destination).
- **GitHub demo:** `demos/composable-cdp-abandoned-basket/`: dbt project, Segment tracking plan (JSON), Hightouch model SQL, architecture diagrams, and a 3-minute Loom-style walkthrough script.

---

## Adobe Experience Platform (AEP) & Real-Time CDP
**Refresh (you're certified):** XDM schemas and field groups, datasets, batch/streaming ingestion, Identity Service (namespaces, identity graph), Real-Time Customer Profile (merge policies), Segmentation Service (batch/streaming/edge), Destinations, Query Service, Data Governance (DULE labels, consent), Data Distiller, CJA, AI Assistant, Agent Orchestrator; now under CX Enterprise.
**Lab:** Recreate a Postman collection (Adobe publishes official ones) that walks schema → dataset → streaming ingest → profile lookup, run against a documented mock or sandbox. Annotate each call.
**GitHub demo:** `aep-api-walkthrough`: Postman collection, environment template (no secrets) and a sequence diagram.

**Top 10 Q&A**
1. **What is XDM?** Experience Data Model, Adobe's standard JSON schema framework (classes: Profile, ExperienceEvent; plus field groups) for consistent data across apps.
2. **How does identity resolution work?** Identity Service links identities across namespaces (ECID, email, CRM ID) into an identity graph. Graph linking rules control collapsing.
3. **What's a merge policy?** Rules for which dataset wins when profile fragments conflict (timestamp-ordered or dataset precedence).
4. **Batch vs streaming vs edge segmentation?** Batch is evaluated every ~24h. Streaming is evaluated within minutes on incoming events. Edge is evaluated on the Edge Network for same-page personalisation.
5. **What are DULE labels?** Data usage labels on fields and datasets that, with marketing actions, block policy-violating activations.
6. **How is consent enforced?** Through Consent field groups in the profile (e.g. Adobe consent standard), checked at segmentation/activation, and via Web SDK `setConsent`.
7. **What is Query Service?** A SQL interface (PostgreSQL-compatible) over data lake datasets. Data Distiller adds scheduled SQL and derived datasets.
8. **Authentication for APIs?** An OAuth Server-to-Server credential in Adobe Developer Console → access token + API key + org ID + sandbox header.
9. **How does RTCDP activate to Meta/Google?** Via streaming destination connectors, using hashed identifiers and consent filters.
10. **What's new with CX Enterprise?** Agents (AI Assistant, Agent Orchestrator) and MCP endpoints sit on top of AEP. The data foundation remains AEP.

## Twilio Segment
**Refresh:** Sources (analytics.js, mobile, server), the **Segment Spec** (track/identify/page/group), Tracking Plans and Protocols, Destinations (cloud mode vs device mode), Functions, Unify (profiles, identity rules), Engage (audiences, journeys), Reverse ETL, Linked Audiences (warehouse-native).
**Lab:** Free workspace; implement analytics.js on the demo site, create a Tracking Plan, block a non-conforming event, and route to a webhook destination (e.g. webhook.site) and BigQuery.
**GitHub demo:** `segment-tracking-plan-demo`: tracking plan JSON, Protocols violation screenshot and a Source Function example.

**Top 10 Q&A**
1. **Segment's core value?** Collect once, send everywhere: one SDK and a standard event spec feeding hundreds of destinations.
2. **track vs identify vs page vs group?** `track` records actions. `identify` ties traits to a user. `page` records page views. `group` links users to accounts (B2B).
3. **Cloud-mode vs device-mode destinations?** Cloud mode sends from Segment's servers (lighter page). Device mode loads the vendor SDK in the browser/app (needed for some features).
4. **What is Protocols?** Tracking Plan enforcement: it validates events and can block or flag violations.
5. **What are Functions?** Custom JavaScript sources/destinations/insert functions running in Segment for transformation.
6. **How does Unify resolve identity?** Deterministic, using identity rules with priorities and limits on external IDs (user_id, email, anonymous_id).
7. **What is Engage?** Audiences and computed traits on unified profiles, synced to destinations, plus journeys.
8. **What is Reverse ETL in Segment?** Syncing warehouse models back out to destinations, so Segment acts as a composable activation layer.
9. **Consent handling?** Consent Management integrations that filter destinations by consent category per event.
10. **Pricing driver?** MTUs (monthly tracked users) and API calls by tier.

## Hightouch
**Refresh:** Reverse ETL (models → syncs → destinations), Customer Studio (marketer audiences on the warehouse), identity resolution, Match Booster, Events (collection), AI Decisioning, warehouse-native positioning.
**Lab:** Free tier: connect BigQuery/Snowflake trial (or Postgres), build a SQL model `high_value_lapsed_customers`, sync it to a Google Sheet or HubSpot free, and schedule it.
**GitHub demo:** Part of the composable CDP lab.

**Top 10 Q&A**
1. **What is reverse ETL?** Moving modelled data from the warehouse into operational tools (CRM, ESP, ads), the opposite of ETL.
2. **What is a composable CDP?** CDP capabilities built on the customer's own warehouse instead of a separate copy of the data.
3. **Why do data teams like it?** One source of truth, SQL/dbt-native, no duplicate data store, and governance stays in the warehouse.
4. **What is Customer Studio?** A no-code audience builder for marketers over warehouse data.
5. **How are syncs configured?** Model (SQL or dbt) → destination → field mapping → sync mode (upsert/mirror) → schedule/trigger.
6. **Identity resolution in Hightouch?** Rules-based stitching run in the warehouse, outputting a resolved ID table.
7. **What is AI Decisioning?** Reinforcement-learning agents that choose message, timing and channel per customer.
8. **When is composable not the answer?** When there's no mature warehouse or data team, or a strict real-time sub-second need.
9. **Security model?** Data stays in the warehouse. Hightouch queries it and pushes only the needed fields.
10. **Competitors?** Census (now part of Fivetran), Segment Reverse ETL, RudderStack, and packaged CDPs.

## Salesforce Data 360 (formerly Data Cloud)
**Refresh:** Data streams, Data Lake Objects (DLO) → Data Model Objects (DMO), identity resolution rulesets, Unified Individual, calculated insights, segments and activation, **Zero Copy** (Snowflake, Databricks, BigQuery), data actions → Flow, grounding for Agentforce.
**Lab:** Complete the Data 360 Trailhead modules; build a diagram mapping a Shopify/Commerce event stream to DMOs and an identity ruleset; write calculated-insight SQL for LTV.
**GitHub demo:** `data360-mapping-blueprint`: DLO→DMO mapping sheet + ruleset rationale.

**Top 10 Q&A**
1. **What is Data 360?** Salesforce's real-time data platform/CDP (renamed from Data Cloud, Oct 2025) that unifies data and grounds Agentforce.
2. **DLO vs DMO?** DLOs hold ingested source data. DMOs are the harmonised canonical model (Customer 360 Data Model) that data is mapped into.
3. **How does identity resolution work?** Match rules (exact/fuzzy on name, email, phone…) and reconciliation rules create Unified Individual profiles.
4. **What is Zero Copy?** Querying or sharing data with Snowflake/Databricks/BigQuery without physically moving it.
5. **What are calculated insights?** SQL-defined metrics (e.g. LTV, RFM) computed on profiles for segmentation and personalisation.
6. **How is it activated?** Segments → activation targets (Marketing Cloud, ads platforms, cloud storage), plus data actions triggering Flows.
7. **How does it support Agentforce?** By supplying trusted, unified context (structured and unstructured) for grounding agent responses.
8. **Pricing model?** Consumption-based credits.
9. **When to choose it?** For a Salesforce-centric estate (Sales/Service/Marketing Cloud) wanting unified profiles in CRM workflows.
10. **Common pitfall?** Under-planned data model mapping and identity rules, leading to over/under-merged profiles.

## Tealium (AudienceStream / EventStream / iQ)
**Refresh:** iQ Tag Management (client-side), **EventStream** (server-side event hub, connectors), **AudienceStream** (visitor profiles, attributes, badges, audiences), Tealium Functions, DataAccess (EventStore/AudienceStore), Tealium Moments API (real-time profile lookups), consent integrations.
**Lab:** Using Tealium docs, design a universal data object (UDO) and an AudienceStream attribute/badge model for "high-intent visitor". Implement the UDO on the demo site.
**GitHub demo:** `tealium-udo-and-audience-design`: UDO spec, attribute catalogue, diagrams.

**Top 10 Q&A**
1. **How is Tealium's CDP different?** It grew from tag management, so it has strong real-time collection and server-side activation with vendor-neutral connectors.
2. **What is the UDO (utag_data)?** Tealium's data layer object holding page/user/event data for tags and rules.
3. **EventStream vs AudienceStream?** EventStream routes raw events server-side. AudienceStream builds visitor profiles and audiences from those events.
4. **Attributes and badges?** Attributes are profile properties (counters, dates, strings). Badges are boolean labels assigned by rules (e.g. "Frequent Buyer").
5. **What is visitor stitching?** Merging visitor profiles via a chosen identifier (e.g. hashed email) across devices.
6. **Connectors?** Prebuilt server-side integrations to ads, ESP, analytics and warehouses, triggered by audience enter/exit or events.
7. **What's Moments API?** Low-latency profile lookup for real-time personalisation decisions.
8. **Consent?** Consent Integrations / Consent Manager gate tags and connectors by category.
9. **Why server-side matters?** Better performance, resilience to ad blockers/ITP, data control and fewer third-party scripts.
10. **Competitors?** Segment, mParticle, Adobe (Tags + RTCDP) and GTM server-side + warehouse.

## mParticle by Rokt
**Refresh:** Mobile-first SDKs (iOS/Android/web), data planning (Data Master), IDSync (identity), Audiences, Calculated Attributes, Predictions/Cortex, data forwarding (kits vs server-to-server), warehouse sync; owned by Rokt since 2025.
**Lab:** Using open-source SDKs/docs, design an IDSync strategy for a retail app (login, logout, guest checkout). Diagram and document it.
**GitHub demo:** `mparticle-idsync-strategy`: identity strategy doc + sequence diagrams.

**Top 10 Q&A**
1. **mParticle's strength?** Mobile app data collection at scale, strong data quality controls and identity (IDSync).
2. **Who owns it now?** Rokt, after a US$300M acquisition in January 2025.
3. **What is IDSync?** A real-time identity API managing identify/login/logout/modify calls to keep user identities consistent across devices.
4. **Identity strategies?** Profile conversion, default, unique-ID: choose based on how anonymous and known users merge.
5. **Kits vs S2S forwarding?** Kits embed partner SDKs in the app. S2S forwards from mParticle's servers.
6. **Data planning?** Data plans define expected events and attributes; non-conforming data can be blocked.
7. **Calculated attributes?** Real-time computed traits (e.g. total spend last 30 days).
8. **Why did Rokt buy it?** To combine checkout-moment relevance with real-time customer profiles across the journey.
9. **Typical customers?** Large consumer apps: media, retail, travel, fintech.
10. **Competitors?** Segment, Tealium, Amplitude CDP, RudderStack.

## Bloomreach (Engagement / Discovery / Content)
**Refresh:** **Engagement** (CDP + omnichannel marketing automation: email, SMS, web layers, scenarios, predictions), **Discovery** (AI product search & merchandising), **Content** (headless CMS), Loomi AI agents, Clarity conversational shopping.
**Lab:** Using your Bloomreach crash course, document a scenario (journey) for basket abandonment with A/B split and predictive "likelihood to purchase".
**GitHub demo:** `bloomreach-scenario-design`: scenario screenshots/diagram and event schema.

**Top 10 Q&A**
1. **Bloomreach Engagement in one line?** A commerce-focused CDP with built-in marketing execution (email, SMS, web, push).
2. **What are scenarios?** Visual journey workflows triggered by events/segments with conditions, waits and actions.
3. **Customer IDs?** Hard IDs (registered) and soft IDs (cookie); profiles merge on hard ID match.
4. **Predictions?** Built-in ML models for purchase propensity, churn and send-time optimisation.
5. **Discovery's value?** AI search and merchandising tuned to revenue, with product recommendations.
6. **What is Loomi?** Bloomreach's AI layer: agents for marketing, search and conversational commerce.
7. **Data in?** JS SDK, mobile SDKs, API and imports (CSV/integrations such as Shopify, Salesforce Commerce).
8. **Why retailers pick it?** Speed to value: CDP plus activation in one tool, with commerce-native features.
9. **Weaknesses to probe?** Complex B2B data models and extensive non-commerce use cases.
10. **Competitors?** Klaviyo (mid-market), Braze, Salesforce Marketing Cloud, Insider.

## Treasure Data
**Refresh:** Enterprise CDP built on a big-data platform: Integration Hub (connectors), parent segments and audience studio, Unification (identity), Workflows (Digdag), predictive scoring, AI agents/AI Agent Foundry, strong in Japan, US and EU enterprise.
**Lab:** Doc-based; design a parent segment and a Digdag workflow (YAML) for nightly unification + export.
**GitHub demo:** `treasuredata-workflow-example`: annotated Digdag YAML + architecture diagram.

**Top 10 Q&A**
1. **Treasure Data's positioning?** An enterprise "intelligent CDP" with flexible schema, high scale and AI-driven activation.
2. **What's a parent segment?** The unified master audience table (customers + attributes + behaviours) from which segments are built.
3. **How is unification done?** ID unification workflows using keys (email, cookie, device) to build canonical IDs.
4. **Workflows?** Digdag-based orchestration (YAML) for SQL, Python and connectors.
5. **Query engines?** Presto/Trino and Hive over Treasure Data storage.
6. **Integrations?** Hundreds of connectors: ad platforms, CRMs, warehouses, cloud storage.
7. **AI capabilities?** Predictive scoring, next-best-action and AI agents for marketers.
8. **Typical customers?** Large global consumer brands (auto, CPG, retail).
9. **Governance?** Policy-based permissions, consent attributes and regional hosting.
10. **When to propose it?** For complex multi-brand, multi-region data needing flexibility beyond suite CDPs.

## Amperity
**Refresh:** Identity-first CDP: AI-based identity resolution (Stitch), lakehouse architecture (Databricks/Delta sharing), Amp IDs, segments and campaigns, predictive CLV, retail/hospitality focus.
**Lab:** Write an identity-resolution comparison in Python/SQL: deterministic rules vs fuzzy matching (e.g. `splink` open-source probabilistic linkage) on a synthetic customer file with typos.
**GitHub demo:** `identity-resolution-deterministic-vs-probabilistic`: notebook using Splink, with match-quality metrics. **This is a strong portfolio piece.**

**Top 10 Q&A**
1. **Amperity's differentiator?** ML identity resolution that handles messy offline and online data (typos, moves, household).
2. **What is Stitch?** Amperity's process that clusters records into Amperity IDs using ML pairwise scoring.
3. **Deterministic vs probabilistic matching?** Deterministic matches exact keys. Probabilistic scores likelihood across multiple fuzzy fields.
4. **Lakehouse angle?** Built on open formats, sharing data with Databricks/Snowflake without copying.
5. **Who uses it?** Retail, hospitality and restaurants with heavy loyalty/POS data.
6. **Predictive features?** CLV, churn propensity and product affinity.
7. **Activation?** Segments to ESPs, ad platforms and clienteling tools.
8. **How do you measure ID resolution quality?** Precision and recall on labelled pairs, overmerge/undermerge rates, cluster size distribution.
9. **Governance?** PII handling, consent attributes and deletion workflows.
10. **When is it a better fit than AEP?** For offline-heavy retail where identity quality matters most and an Adobe stack isn't a given.

## Optimove
**Refresh:** Customer-led marketing platform: customer modelling and micro-segmentation, campaign orchestration (Optimove Journeys), self-optimising campaigns, Optimail/Opti-X personalisation, strong in gaming/iGaming and retail.
**Lab:** Build an RFM segmentation in SQL/Python on synthetic orders and map segments to a campaign calendar (how Optimove frames "customer-led" planning).
**GitHub demo:** `rfm-segmentation-notebook`: reusable for CDP and CRM conversations.

**Top 10 Q&A**
1. **Optimove's positioning?** A "customer-led" CRM marketing platform using AI to orchestrate campaigns across the lifecycle.
2. **What is micro-segmentation?** Automatically dividing customers into many dynamic segments by lifecycle stage and behaviour.
3. **Self-optimising campaigns?** Automated multi-variant tests that allocate customers to best-performing treatments over time.
4. **Core verticals?** iGaming, retail, e-commerce, financial services.
5. **Data model?** Customer and transactional data from the warehouse feeds daily modelling; real-time events trigger journeys.
6. **Channels?** Email, SMS, push, in-app, web, plus integrations.
7. **Measurement?** Control groups per campaign for incremental uplift.
8. **How is it different from a CDP?** Its emphasis is campaign orchestration and measurement over data unification and activation.
9. **What is RFM?** Recency, frequency, monetary: a classic segmentation framework underpinning lifecycle marketing.
10. **Competitors?** Braze, Bloomreach, Insider, Salesforce Marketing Cloud.
