# 17 · Recommended additions: products, languages and skills to add

These are the gaps most often seen in 2026 martech/CX Solutions Architect job specs that aren't on the CV yet. Each one is **exercised by a runnable lab in [`labs/additions`](../labs/additions)**, so you learn it in context rather than in isolation. Q&As here are top-5 starters; expand any you adopt to a full 10.

| # | Skill / product | Why it matters for an SA | Where it's practised | Effort |
|---|---|---|---|---|
| 1 | **TypeScript** | Most SDKs, Next.js and MCP servers are TS-first; reading types speeds integration work | [Lab 01](../labs/additions/01-typescript-mcp-server) | Low (you know JS) |
| 2 | **GraphQL** | Shopify, Contentful, AEM, Optimizely Graph, Attentive, Commerce APIs | [Lab 02](../labs/additions/02-graphql-commerce) | Low |
| 3 | **Snowflake** | The warehouse behind many composable CDPs, zero-copy (Data 360), Attentive data-warehouse integrations | [Lab 03](../labs/additions/03-composable-cdp-dbt) (`snowflake/`) | Medium |
| 4 | **BigQuery** (beyond SQL) | GA4 export, sGTM, Ads Data Hub, BigQuery ML | [Lab 03](../labs/additions/03-composable-cdp-dbt) (`bigquery/`) | Low |
| 5 | **dbt** | Modelling standard for warehouse-native marketing data; semantic layer | [Lab 03](../labs/additions/03-composable-cdp-dbt) (`dbt/`) | Medium |
| 6 | **Docker** | Every local lab (WordPress, Magento, n8n, GrowthBook) and deployable demo | [Lab 04](../labs/additions/04-docker-terraform-webhooks) + compose stacks in 05, 06 | Low |
| 7 | **Terraform** (IaC) | Credible cloud architecture; repeatable demos | [Lab 04](../labs/additions/04-docker-terraform-webhooks) (`terraform/`) | Medium |
| 8 | **Kafka / event streaming** | Real-time CDP/event architectures; Confluent common in enterprise | [Lab 05](../labs/additions/05-kafka-event-streaming) | Medium |
| 9 | **OpenTelemetry** | Vendor-neutral observability standard | [Lab 06](../labs/additions/06-otel-playwright-checkout) | Low |
| 10 | **Playwright** | Synthetic journeys and testing (modern RapidSpike-style scripting) | [Lab 06](../labs/additions/06-otel-playwright-checkout/synthetic) | Low |
| 11 | **Consent Management Platforms** (OneTrust, Didomi, Usercentrics, Cookiebot) + **IAB TCF 2.2 / GPP** | Privacy is in every martech architecture | [Lab 07](../labs/additions/07-consent-tcf-gpp) + datalayer-consent-demo | Low |
| 12 | **Data clean rooms** (Snowflake/AWS Clean Rooms, Ads Data Hub, LiveRamp, InfoSum) | Retail media and privacy-safe collaboration | [Lab 08](../labs/additions/08-clean-room-retail-media) | Low |
| 13 | **Retail media networks** (Criteo, Amazon Ads, Citrus/Epsilon, Rokt) | High-growth commerce media category; ties to Rokt/mParticle | [Lab 08](../labs/additions/08-clean-room-retail-media) (iROAS) | Low |
| 14 | **Customer identity (CIAM)**: Auth0/Okta, Entra External ID, OAuth/OIDC | Identity is the backbone of personalisation and MCP auth | [Lab 09](../labs/additions/09-ciam-oauth-pkce) | Medium |
| 15 | **Stripe / payments APIs** | Checkout, subscriptions, agentic payments; superb docs for labs | [Lab 10](../labs/additions/10-stripe-payments) | Low |
| 16 | **Vercel / Netlify / Cloudflare Workers** | Edge rendering, edge experimentation, hosting demos | [Lab 11](../labs/additions/11-edge-experimentation) | Low |
| 17 | **Contentsquare** | Experience analytics leader (owns Heap, Hotjar) | [Write-up](../labs/additions/14-writeups/contentsquare-experience-analytics.md) | Low |
| 18 | **Census/Fivetran, RudderStack** | Composable CDP alternatives you'll be compared with | [Lab 03](../labs/additions/03-composable-cdp-dbt) + [write-up](../labs/additions/14-writeups/composable-ingestion-fivetran-rudderstack.md) | Low |
| 19 | **Claude (Anthropic) platform**: API, Claude Code, Agent SDK, Skills | Increasingly the agentic AI default; MCP originated at Anthropic | [Lab 12](../labs/additions/12-claude-agent-skills) | Low |
| 20 | **Google Gemini / Vertex AI Agent Builder; Amazon Bedrock AgentCore** | Cloud-hosted agent platforms that customers already have | [Lab 12](../labs/additions/12-claude-agent-skills) + [write-up](../labs/additions/14-writeups/cloud-agent-platforms.md) | Medium |
| 21 | **Architecture diagramming as code** (Mermaid, C4 model, Structurizr) | Every demo README needs clear diagrams | [Lab 13](../labs/additions/13-architecture-as-code) | Low |
| 22 | **AWS Solutions Architect – Associate** or **Google Professional Cloud Architect** cert | Frequent filter in SA job specs | [8-week plan](../labs/additions/14-writeups/cloud-cert-study-plan.md) | Medium-High |

---

### TypeScript
1. **Why TS over JS?** Static types catch errors early and document APIs. SDK autocomplete makes integration faster.
2. **Interface vs type?** Both define shapes. Interfaces are extendable and mergeable. Types handle unions/intersections.
3. **What is `zod`?** Runtime schema validation that pairs with TS types (common in MCP servers for tool input schemas).
4. **Generics?** Reusable typed functions/components (e.g. `ApiResponse<T>`).
5. **tsconfig `strict`?** Enables strict checks. Always on for new projects.

### GraphQL
1. **Query vs mutation vs subscription?** Read, write, and real-time updates.
2. **Why use GraphQL in commerce/CMS?** Fetch exactly the fields needed across nested resources in one request.
3. **Over-fetching vs under-fetching?** The REST problems GraphQL solves.
4. **Rate limiting in GraphQL?** Query cost/complexity analysis (e.g. Shopify's calculated cost).
5. **Introspection?** Schema self-description that powers tooling (GraphiQL), often disabled in production.

### Snowflake
1. **Architecture?** Separated storage and compute (virtual warehouses) with a cloud services layer.
2. **Why martech uses it?** Composable CDP foundation, data sharing/marketplace, native apps, clean rooms.
3. **Secure data sharing?** Live, zero-copy sharing across accounts.
4. **Snowpark?** Python/Java/Scala DataFrame processing inside Snowflake.
5. **Cortex AI?** In-Snowflake LLM functions, search and agents.

### dbt
1. **What is dbt?** A SQL-based transformation framework: models, tests, docs, lineage, run in the warehouse.
2. **Staging → intermediate → marts?** The layered modelling convention.
3. **Tests?** `unique`, `not_null`, `relationships`, `accepted_values` + custom tests.
4. **Incremental models?** Process only new or changed rows.
5. **Semantic layer?** Centrally defined metrics queried by BI and AI tools.

### Docker
1. **Image vs container?** An image is the packaged template. A container is a running instance.
2. **Dockerfile best practices?** Small base images, multi-stage builds, no secrets in layers.
3. **docker compose?** Multi-container local stacks (app + DB + cache).
4. **Volumes?** Persist data beyond container life.
5. **Why SAs care?** Reproducible demos and environments that reviewers can run in one command.

### Terraform
1. **What is IaC?** Defining infrastructure declaratively in version-controlled code.
2. **Plan vs apply?** Preview changes, then execute.
3. **State?** Terraform's record of managed resources. Store it remotely and locked.
4. **Modules?** Reusable infrastructure components.
5. **Providers?** Plugins for clouds and SaaS (including Datadog, PagerDuty, GitHub).

### Kafka / event streaming
1. **Topic, partition, consumer group?** Ordered logs split for scale, consumed in parallel by groups.
2. **Why streaming in martech?** Real-time personalisation, fraud, inventory, triggered messaging.
3. **Kafka vs queue?** Kafka retains and replays events. Queues typically delete on consume.
4. **Schema registry?** Enforces event schemas (Avro/Protobuf/JSON).
5. **Managed options?** Confluent Cloud, AWS MSK, Azure Event Hubs (Kafka API), IBM Event Streams.

### OpenTelemetry
1. **What is OTel?** A CNCF standard for traces, metrics and logs: APIs, SDKs, the Collector and OTLP.
2. **Why vendor-neutral?** Instrument once, send to any backend (Datadog, New Relic, Grafana, Dynatrace).
3. **Collector?** Receives, processes and exports telemetry (pipelines).
4. **Context propagation?** W3C trace context headers link spans across services.
5. **Semantic conventions?** Standard attribute names, including GenAI conventions for LLM calls.

### Playwright
1. **What is it?** Microsoft's cross-browser automation and testing framework.
2. **Why over Selenium?** Auto-waiting, fast parallel runs, built-in tracing, multiple browsers.
3. **Synthetic monitoring use?** Scripted journeys run on a schedule, with timings and screenshots on failure.
4. **Network interception?** Assert analytics/tag requests fire with correct payloads (great for tag QA).
5. **Codegen?** Record interactions into scripts.

### Consent Management Platforms & TCF
1. **What does a CMP do?** Collects, stores and signals consent choices to tags and vendors.
2. **IAB TCF 2.2?** The ad-tech framework transmitting consent via a TC string to registered vendors.
3. **GPP?** IAB's Global Privacy Platform covering multiple jurisdictions (incl. US states).
4. **Google-certified CMP?** Required for serving ads in the EEA/UK with Google products.
5. **Integration pattern?** CMP → Consent Mode / TMS consent checks → server-side forwarding respects consent.

### Data clean rooms
1. **What is a clean room?** A privacy-safe environment where parties join data without exposing raw records.
2. **Use cases?** Retail media measurement, audience overlap, closed-loop attribution.
3. **Vendors?** Snowflake, AWS Clean Rooms, Google Ads Data Hub, LiveRamp, InfoSum, Habu (LiveRamp).
4. **Privacy controls?** Aggregation thresholds, differential privacy, query restrictions.
5. **SA role?** Design data contracts, identity keys (hashed email, RampID) and governance.

### Retail media
1. **What is retail media?** Retailers selling ads on their sites and apps and offsite using first-party shopper data.
2. **Why growing?** Closed-loop measurement and loss of third-party cookies.
3. **Onsite vs offsite?** Sponsored products and display on the retailer's site, vs extending audiences to external channels.
4. **Tech players?** Criteo, Amazon Ads, Citrus Ad (Epsilon), Pacvue, Rokt (checkout moment).
5. **Data architecture?** CDP/clean room + ad server + measurement with incrementality.

### CIAM / OAuth / OIDC
1. **OAuth vs OIDC?** OAuth is delegated authorisation (access tokens). OIDC adds authentication (ID tokens).
2. **Authorization Code + PKCE?** The recommended flow for public clients, including MCP clients.
3. **Scopes?** Granular permissions requested by the client.
4. **Token types?** Access token (short-lived), refresh token, ID token (JWT).
5. **CIAM role in martech?** Login identity drives deterministic identity resolution and consent records.

### Stripe
1. **Payment Intents?** Stateful object managing a payment through authentication (SCA/3DS) to capture.
2. **Checkout vs Elements?** Hosted page vs embeddable UI components (both reduce PCI scope).
3. **Webhooks?** Events like `payment_intent.succeeded`. Verify signatures.
4. **Billing?** Subscriptions, invoices, usage-based pricing.
5. **Agentic payments?** Stripe's agent toolkit/MCP and tokenised agent payment credentials for agentic commerce.

### Vercel / Netlify / Cloudflare Workers
1. **What's edge compute?** Running code at CDN locations close to users.
2. **Edge use cases?** A/B bucketing, geo-personalisation, auth checks, bot filtering, sGTM-like proxies.
3. **Preview deployments?** Every PR gets a URL, great for stakeholder demos.
4. **Limits?** Runtime constraints (no full Node APIs on some edge runtimes, CPU time caps).
5. **Cost model?** Usage-based (requests, bandwidth, compute).

### Contentsquare
1. **What is it?** A digital experience analytics platform (zone-based heatmaps, journey analysis, session replay, VoC).
2. **What does it own?** Hotjar and Heap.
3. **Differentiator?** Quantified UX impact on revenue at element/zone level.
4. **AI?** AI agents and analysis features, including LLM traffic and conversation intelligence.
5. **Competitors?** FullStory, Quantum Metric, Glassbox.

### Census/Fivetran & RudderStack
1. **Fivetran?** Managed ELT connectors into warehouses. It acquired Census (reverse ETL) to cover both directions.
2. **RudderStack?** A warehouse-first, developer-oriented event pipeline/CDP (Segment alternative).
3. **ELT vs ETL?** Load raw data first, transform in the warehouse (dbt).
4. **When RudderStack over Segment?** Cost at scale, self-host options, warehouse-first teams.
5. **SA framing?** Composable stacks mix and match: ingestion (Fivetran), events (RudderStack/Segment), modelling (dbt), activation (Hightouch/Census).

### Claude platform (Anthropic)
1. **API essentials?** Messages API, tool use, structured outputs, prompt caching, batch, extended thinking, vision/PDF.
2. **Claude Code?** An agentic coding tool in the terminal/IDE with MCP and project instructions (CLAUDE.md).
3. **Agent SDK?** The harness behind Claude Code, for building custom agents.
4. **Agent Skills?** Packaged instructions/scripts Claude loads on demand.
5. **Where it's hosted?** Anthropic API, Amazon Bedrock, Google Vertex AI, Microsoft Foundry.

### Cloud agent platforms (Vertex AI Agent Builder, Bedrock AgentCore)
1. **Why they matter?** Enterprises often build agents inside their existing cloud for governance and data gravity.
2. **AgentCore?** AWS's runtime, memory, identity, gateway and observability services for agents (supports MCP).
3. **Vertex AI Agent Builder?** Google's agent development (ADK), engine and tooling.
4. **Common capabilities?** Managed runtimes, tool gateways, identity, evaluation, tracing.
5. **SA angle?** Position vendor MCP servers as tools these platforms can consume.

### Diagrams as code (Mermaid / C4)
1. **C4 levels?** Context, containers, components, code.
2. **Why as code?** Versioned, reviewable, renders on GitHub (Mermaid natively).
3. **Sequence diagrams?** Best for API/webhook/auth flows.
4. **Tools?** Mermaid, PlantUML, Structurizr, draw.io (diagrams.net).
5. **Tip?** One diagram per question you're answering; label data, protocols and auth on arrows.

### Cloud architecture certification
1. **Which one?** AWS SA Associate (most demand) or Google Professional Cloud Architect (strong GA4/BigQuery synergy).
2. **Effort?** ~6–10 weeks part-time with labs.
3. **Value?** CV filter plus credible architecture vocabulary.
4. **Prep resources?** Official skill builders, practice exams, hands-on labs (this repo's multicloud lab).
5. **Pairing?** Combine with a public architecture portfolio; certificates alone carry less weight.
