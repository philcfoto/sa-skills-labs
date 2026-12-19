# 12-week refresher roadmap

**Assumption:** ~10–12 hours per week alongside a job search. The roadmap is ordered by **interview value per hour**: the most-asked, most demo-able skills first, and legacy tools last (read-only).

Each week has four parts:
- **Read:** the skills file sections (refresh bullets + top-10 Q&A)
- **Build:** the lab, published to GitHub with a README, diagram and screenshot/GIF
- **Say:** record a 2–3 minute walkthrough (Loom or similar), the asset you send to recruiters
- **Recall:** review that week's Q&As with `qa-flashcards.csv` (import to Anki or Quizlet)

| Week | Theme | Build (public repo output) | Skills files |
|---|---|---|---|
| 1 | **Repo live + AI/MCP** | Publish this repo; run, extend and record `demos/martech-mcp-server`; connect Klaviyo or HubSpot official MCP to Claude | 14 (A–C), VENDOR-STATUS |
| 2 | **Data layer + consent** | Publish `demos/datalayer-consent-demo`; add your GTM web container + GA4 | 04 (GA4, GTM), 05 (Consent Mode) |
| 3 | **Server-side + ad signals** | sGTM on Cloud Run → GA4 + Meta CAPI dedupe; Enhanced Conversions; Merchant Center feed | 05, 04 (sGTM), 12 (GCP) |
| 4 | **Analytics depth** | GA4 → BigQuery cookbook; Amplitude free plan funnel/retention; Adobe SDR + CJA design doc | 04 |
| 5 | **Composable CDP** | Segment → BigQuery → dbt → Hightouch abandoned-basket audience; AEP/Data 360 contrast diagram | 03, 17 (dbt, Snowflake) |
| 6 | **Identity & ML** | Splink identity-resolution notebook; RFM + XGBoost propensity in Databricks Free Edition → activation | 03 (Amperity), 13 |
| 7 | **Commerce** | Shopify dev store + headless Next.js + webhooks; Shopify Dev MCP in Cursor/Claude | 07, 11 |
| 8 | **Messaging** | Klaviyo flow + Twilio SMS + Zendesk ticket; Attentive integration-patterns write-up | 09 |
| 9 | **Observability** | Playwright synthetic + RUM + OTel → New Relic/Datadog; SLO alert → PagerDuty → Slack/Teams → ServiceNow; Datadog MCP | 10, 17 (OTel, Playwright) |
| 10 | **CMS + experimentation** | Headless CMS bake-off (Contentful/Storyblok/WordPress); GrowthBook server-side test + stats notebook | 01, 02 |
| 11 | **CRM + BI + agents** | Lead-to-revenue loop (HubSpot/Salesforce DE); BI bake-off; campaign-analyst agent with human approval | 08, 06, 14 (E–F) |
| 12 | **Cloud + delivery + polish** | Multicloud webhook-to-warehouse (Terraform); discovery-to-SOW kit; agentic commerce position paper; pin top 6 repos | 12, 15, 14 (I), 16 |

## Bonus track: adtech platforms (skills 18)
Slot in after week 3 if you're applying to adtech, retail media or agency-side SA roles. **Read** [18 · Adtech Platforms](skills/18-adtech-platforms.md); **build/extend** [`labs/adtech`](labs/adtech) (run the six modules, then add a Postman folder against the TikTok Events API and Amazon Ads sandboxes); **say** a 3-minute walkthrough of "one purchase, three platforms" (A5) and "why AMC returned nothing" (A4); **recall** the 90 adtech flashcards.

## Bonus track: Postman expert (skills 19)
A 10-day sprint you can run in parallel with weeks 1–3. **Read** [19 · Postman](skills/19-postman.md); **build** [`labs/postman-expert`](labs/postman-expert) (contract-first collection, CI, governance, Postman API publishing to a public workspace); **say** a 5-minute "spec → collection → break it → CI catches it" walkthrough; **recall** the 20 Postman flashcards; claim the free Postman API Fundamentals Student Expert badge.

## Light-touch / legacy (read the Q&A only)
Maxymiser, Qubit Opentag, Joomla, QlikView (know the Qlik Sense path), HCL Commerce, Insightly, SugarCRM, Creatio, Opsgenie, Chartbeat, Conviva, Treasure Data, Optimove, Sprinklr/Brandwatch/Meltwater.

## Portfolio "front door" (pin these six on GitHub)
1. `martech-mcp-server` (AI/MCP)
2. `datalayer-consent-demo` + sGTM/CAPI extension (tagging, privacy, ads)
3. `composable-cdp-abandoned-basket` (CDP, warehouse, activation)
4. `headless-commerce-journey` (commerce, webhooks, synthetic monitoring)
5. `checkout-reliability-observability` (observability, alerting, ITSM)
6. `propensity-model-to-activation` (ML → marketing outcome)

## Definition of done for every lab
- [ ] README: problem → architecture diagram (Mermaid) → how to run → what it proves → talking points
- [ ] No secrets committed (`.env.example` only); synthetic or public data only
- [ ] A screenshot or GIF; a 2–3 minute video link
- [ ] One "what I'd do in production" section (security, scale, cost, governance)
- [ ] Linked from the root README table
