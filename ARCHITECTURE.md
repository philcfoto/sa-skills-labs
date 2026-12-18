# What a Solutions Architect can do with this stack

This page connects the CV's tools into one **reference architecture** and a set of **demo stories**. Use it to open interviews ("here's how I think about a composable customer-experience stack") and to choose which lab to show.

## 1. Reference architecture: composable customer-experience stack

```mermaid
flowchart TB
  subgraph Experience["Experience layer"]
    WEB["Web / app front end<br/>Next.js · React · Hydrogen"]
    CMS["CMS<br/>Contentful · Storyblok · AEM · SitecoreAI · Optimizely · WordPress/Drupal"]
    COM["Commerce<br/>Shopify · Adobe Commerce · SFCC · BigCommerce · WooCommerce"]
    EXP["Experimentation & personalisation<br/>Optimizely · Adobe Target · VWO · AB Tasty"]
  end

  subgraph Collect["Collection & consent"]
    CMP["CMP + Consent Mode v2 / TCF"]
    DL["Data layer (contract)"]
    TMS["Tag management<br/>GTM (+server-side) · Tealium iQ · AEP Tags · Commanders Act · CHEQ/Ensighten"]
  end

  subgraph Data["Data & identity"]
    CDP["Packaged CDP<br/>AEP/RTCDP · Data 360 · Tealium · mParticle · Bloomreach · Treasure Data · Amperity"]
    WH["Warehouse / lakehouse<br/>BigQuery · Snowflake · Databricks"]
    RETL["Composable activation<br/>Segment · Hightouch"]
  end

  subgraph Activate["Activation & engagement"]
    MSG["Messaging<br/>Attentive · Braze · Klaviyo · AJO · Campaign · Marketo · Twilio · Mailchimp"]
    ADS["Ads & measurement<br/>Meta (Pixel+CAPI) · Google Ads (EC, Merchant Center) · Microsoft Ads"]
    CRM["CRM & service<br/>Salesforce · HubSpot · Dynamics · Zendesk · ServiceNow"]
  end

  subgraph Insight["Insight"]
    ANA["Analytics<br/>GA4 · Adobe Analytics/CJA · Amplitude · Mixpanel · Heap/Contentsquare · FullStory"]
    BI["BI<br/>Looker · Power BI · Tableau · Qlik"]
    OBS["Observability<br/>Datadog · New Relic · Dynatrace · RapidSpike · mPulse → PagerDuty/Slack/Teams"]
  end

  subgraph AI["AI & agents"]
    MCP["MCP servers<br/>(vendor + custom)"]
    AG["Agents / LLMs<br/>Claude · OpenAI · Gemini · Agentforce · Adobe agents · Optimizely agent platform"]
  end

  CMS --> WEB
  COM --> WEB
  EXP --> WEB
  WEB --> CMP --> DL --> TMS
  TMS --> CDP
  COM -- webhooks --> CDP
  CDP <--> WH --> RETL
  Data --> Activate
  Collect --> Insight
  Activate --> Insight
  AG --> MCP
  MCP -. "scoped, audited tool access" .-> Data
  MCP -.-> Activate
  MCP -.-> Insight
```

**How to talk through it (2 minutes):**
1. **The data layer and consent are the foundation.** Every downstream tool inherits their quality.
2. **Identity** decides whether you can personalise: deterministic (login, hashed email) first, probabilistic only where it's justified.
3. **Packaged vs composable** is a business decision (team skills, warehouse maturity, latency needs), not a religious one.
4. **Signals to ad platforms** (CAPI, Enhanced Conversions) are now a core ROI lever.
5. **Observability on revenue journeys** turns technical health into commercial language.
6. **Agents arrive through MCP.** The SA designs permissions, approvals and governance across them.

## 2. Ten demo stories (each maps to a lab)

| # | Story (customer problem) | What you show | Lab |
|---|---|---|---|
| 1 | "Our tracking breaks every redesign and we're not sure we're GDPR-compliant." | Data layer contract + Consent Mode v2 + server-side tagging | `demos/datalayer-consent-demo` (built) |
| 2 | "Meta and Google say conversions are down since iOS changes." | Pixel + CAPI dedupe, EMQ, Enhanced Conversions, feed quality | `skills/05` + your CAPI lab |
| 3 | "We abandon 70% of baskets and our SMS/email feels generic." | Webhook → CDP → consented multichannel journey with holdout | `skills/09` lab |
| 4 | "Should we buy a CDP or use our warehouse?" | Packaged (AEP/Data 360) vs composable (Segment/dbt/Hightouch) side by side | `skills/03` lab |
| 5 | "Our customer data is full of duplicates." | Deterministic vs probabilistic identity resolution with match metrics | `skills/03` (Amperity section) |
| 6 | "We want to move to headless without losing SEO." | Headless CMS bake-off + redirect map crawl | `skills/01` + `skills/16` labs |
| 7 | "Checkout failed for 2 hours on Black Friday and nobody knew." | Synthetic + RUM + OTel + SLO alerts → PagerDuty/Slack → ServiceNow | `skills/10` lab |
| 8 | "Marketing wants AI, IT is worried about risk." | MCP server with read-only defaults, approvals, audit; vendor MCPs compared | `demos/martech-mcp-server` (built) |
| 9 | "Which customers will churn, and what do we do about it?" | Propensity model → explainability → audience activation | `skills/13` lab |
| 10 | "Are AI shopping agents a threat or an opportunity?" | Agentic commerce readiness: catalogue, MCP, security, measurement | `skills/14` §I |

## 3. The SA toolkit beyond technology
- **Discovery:** current state → pain → desired outcomes → success metrics → constraints (security, legal, budget, team).
- **Solution design:** context diagram, data flow, identity map, consent map, integration catalogue, NFRs.
- **Commercials:** SOW (scope, assumptions, out-of-scope, timeline, roles, cost), ROI model.
- **Storytelling:** demo the outcome first, then the architecture, then the risk mitigations.
- **Handover:** solution design doc + RAID log + acceptance criteria to delivery.

See `skills/15-delivery-productivity.md` for the discovery-to-SOW kit.
