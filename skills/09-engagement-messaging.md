# 09 · Engagement & Messaging (incl. service desks)

**CV line:** Attentive (SMS, RCS, email, push), Braze, Twilio, Klaviyo, Mailchimp, Adobe Campaign, Journey Optimizer, Marketo Engage, Zendesk, ServiceNow

## How a Solutions Architect talks about this category
- **Triggered vs batch:** real-time event-triggered journeys (basket abandon, back-in-stock) vs scheduled campaigns.
- **Data in:** profile attributes + events (SDK, API, CDP sync, e-commerce integration) and **consent per channel** (email opt-in, SMS TCPA/PECR, push permission).
- **Deliverability & compliance:** SPF/DKIM/DMARC, BIMI, Google/Yahoo bulk-sender rules (one-click unsubscribe), SMS sender types (10DLC, short code, alphanumeric in UK), RCS verified senders.
- **Measurement:** holdouts/control groups for incrementality, attribution windows, revenue per recipient.
- **AI + MCP:** Attentive, Klaviyo and others now expose MCP servers and AI agents. Your Attentive MCP advisory work is a differentiator.

| Platform | Free hands-on route | Priority |
|---|---|---|
| Klaviyo | **Free plan** + developer docs + official MCP | ★★★ |
| Twilio | **Free trial credit** (SMS, Verify, SendGrid) | ★★★ |
| Mailchimp | Free plan / Mandrill concepts | ★★ |
| Braze | No free tier; docs, Braze Learning | ★★ |
| Attentive | Your direct experience; public developer docs | ★★ (write-ups) |
| Adobe Journey Optimizer / Campaign | Certified (AJO); docs | ★★ |
| Marketo Engage | Docs, Adobe Experience League | ★ |
| Zendesk | Trial | ★★ |
| ServiceNow | **Free Personal Developer Instance (PDI)** | ★★ |

## Category lab: "Abandoned-basket journey, multichannel, measured"
1. **Trigger:** Shopify `checkouts/update` webhook (commerce lab) or demo-site event → **Klaviyo** (Track API `Started Checkout`) and/or Braze-style payload.
2. **Journey:** Klaviyo flow: wait 1h → email (dynamic product block) → wait 23h → SMS (Twilio trial number, or Klaviyo SMS where available) with consent checks; 10% holdout.
3. **Service tie-in:** if a reply contains "help", create a **Zendesk** ticket via API (or a ServiceNow incident on a PDI).
4. **AI:** use the **Klaviyo MCP server** from Claude to report flow performance and draft a variant subject line. Human approves before anything goes live (mirrors the Attentive pattern you advised on).
- **GitHub demo:** `demos/abandoned-basket-multichannel/`.

---

## Attentive (SMS, RCS, email, push)
**Refresh (recent role):** Two-tap sign-up units, subscriber consent (TCPA, UK PECR), journeys (welcome, browse/cart abandonment, post-purchase), segments, AI Pro / Attentive AI, RCS, email, push, REST & GraphQL APIs, webhooks, custom events/attributes API, integrations (Shopify, Salesforce Commerce, CDPs), **Attentive MCP server** (OAuth, read-only default, human review before sends).
**Lab:** Write the public-safe "Attentive integration patterns" piece: custom events API → journey trigger; webhook → CDP; MCP vs API decision tree (from your CV positioning). No customer data.
**GitHub demo:** `attentive-integration-patterns.md` (thought-leadership, sanitised).

**Top 10 Q&A**
1. **What is Attentive?** An AI-powered conversational commerce platform for SMS, RCS, email and push, serving 8,000+ brands.
2. **How does SMS consent work in the US?** Express written consent under TCPA, typically via a double opt-in flow (two-tap: keyword pre-filled text), with STOP/HELP handling.
3. **And in the UK?** PECR soft opt-in (existing customers, similar products) or explicit consent, plus GDPR. Sender ID rules differ.
4. **What is RCS?** Rich Communication Services: branded, verified, rich-media messaging in native SMS apps, with fallback to SMS.
5. **Custom Events API use?** Send non-native events (e.g. loyalty tier change, back-in-stock) to trigger journeys and segments.
6. **MCP vs REST API?** MCP is for agent-driven, cross-tool analysis and creation with human review. REST/GraphQL/webhooks are for deterministic system-to-system integration.
7. **Why read-only by default for MCP?** Safety: agents can analyse and draft, but live sends need explicit human approval and scopes.
8. **Key journeys?** Welcome, browse abandonment, cart abandonment, post-purchase/replenishment, winback.
9. **How do you measure SMS impact?** Attributed revenue (click/view windows) plus holdout tests for incrementality.
10. **Integration with CDPs?** Audience syncs in (Segment, mParticle, AEP destinations) and events out via webhooks/data exports to the warehouse.

## Braze
**Refresh:** Users (external_id, aliases), custom attributes/events, purchases, Canvas (journeys), campaigns, Content Cards, in-app messages, push, email, SMS/WhatsApp; Liquid personalisation; Connected Content; Currents (event streaming out); Cloud Data Ingestion (warehouse sync in); `/users/track` REST API; BrazeAI; check whether an official Braze MCP server is available.
**Lab:** Doc-based; build a `/users/track` payload library + a Canvas design for basket abandonment with Liquid and Connected Content; mock endpoint with Postman.
**GitHub demo:** `braze-payloads-and-canvas-design`.

**Top 10 Q&A**
1. **Braze's strength?** Real-time, cross-channel customer engagement at scale, especially mobile apps.
2. **What is Canvas?** Braze's journey orchestration tool with branching, delays, experiments and action-based entry.
3. **`/users/track`?** The main REST endpoint to send attributes, events and purchases for users.
4. **external_id vs user alias?** external_id is the known user ID. Aliases identify anonymous or alternative IDs, merged later.
5. **Connected Content?** Liquid tag that fetches external API data at send time for personalisation.
6. **Currents?** Streams engagement events (sends, opens, clicks) out to warehouses and analytics tools.
7. **Cloud Data Ingestion?** Syncs user data from Snowflake/BigQuery/Redshift/Databricks into Braze.
8. **Content Cards?** Persistent in-app/web feed messages, unlike transient in-app messages.
9. **Liquid?** Templating language for dynamic content, conditionals and filters in messages.
10. **Data point pricing?** Braze charges for data points (attribute updates), so design efficient attribute strategies.

## Twilio
**Refresh:** Programmable Messaging (SMS/MMS/WhatsApp/RCS), Messaging Services and sender pools, 10DLC registration, short codes, alphanumeric sender IDs (UK), **Verify** (OTP), Voice/Studio (flows), Conversations, SendGrid (email), Segment (CDP), webhooks (status callbacks, signature validation), Twilio Engage.
**Lab:** Trial: send an SMS via API, configure a status callback webhook, inbound SMS → keyword reply (STOP/HELP handled), Verify OTP flow.
**GitHub demo:** `twilio-sms-webhooks-demo`: inbound/outbound + signature validation + compliance notes.

**Top 10 Q&A**
1. **What does Twilio provide?** Communications APIs: SMS, voice, WhatsApp, email (SendGrid), verification, plus a CDP (Segment).
2. **What is 10DLC?** US 10-digit long code A2P messaging requiring brand and campaign registration.
3. **Short code vs long code vs alphanumeric?** Short codes give high throughput and are pre-approved. Long codes are cheaper and conversational. Alphanumeric sender IDs show a brand name (one-way, country rules apply).
4. **Messaging Services?** Sender pools with features like sticky sender, geo-match and scaling.
5. **How do webhooks work?** Twilio POSTs inbound messages and status updates to your URL. Validate `X-Twilio-Signature`.
6. **Opt-out handling?** Advanced Opt-Out with STOP/START/HELP keywords managed per Messaging Service.
7. **Twilio Verify?** A managed OTP service across SMS, voice, email, WhatsApp and TOTP with fraud guard.
8. **Studio?** Visual flow builder for IVR and messaging logic.
9. **SendGrid role?** Transactional and marketing email API with deliverability tools.
10. **Typical SA concern?** Throughput limits, carrier filtering, international regulations and cost per segment.

## Klaviyo
**Refresh:** Profiles, events/metrics, lists vs segments, flows (triggered), campaigns, Shopify-native integration, predictive analytics (CLV, churn), SMS (and WhatsApp/RCS where available), forms, reviews, Klaviyo CDP; APIs (revision-dated REST; private keys, OAuth), webhooks, catalogue sync; **official Klaviyo MCP server** (GA).
**Lab:** Free account; Create Event API (`Started Checkout`) from the demo site; build the flow; connect the Klaviyo MCP server to Claude and ask performance questions.
**GitHub demo:** Core of `abandoned-basket-multichannel`.

**Top 10 Q&A**
1. **Klaviyo's positioning?** B2C marketing automation and CDP for e-commerce, with deep Shopify integration.
2. **Lists vs segments?** Lists are static opt-in containers. Segments are dynamic, rule-based audiences that update in real time.
3. **Flows vs campaigns?** Flows are triggered automations. Campaigns are scheduled one-off sends.
4. **How are events sent?** Via Client/Server Create Event APIs or integrations; events become metrics.
5. **API versioning?** Date-based revisions sent in the `revision` header.
6. **Predictive analytics?** Predicted CLV, churn risk, next order date and gender (for eligible accounts).
7. **SMS compliance?** Consent capture via forms, quiet hours, country rules, STOP handling.
8. **Klaviyo CDP?** Unified profiles, data transforms and warehouse sync features.
9. **Klaviyo MCP server?** An official server for analytics, campaigns, profiles and segments via AI clients.
10. **Pricing basis?** Active profiles (email) and SMS credits.

## Mailchimp
**Refresh:** Audiences (single-audience best practice), tags, groups, segments, merge fields, Customer Journeys, campaigns, transactional email (Mandrill), e-commerce integrations, Marketing API v3 (datacentre-prefixed URLs), webhooks, owned by Intuit.
**Lab:** Free plan: add members with tags via API, create a segment, trigger a journey by tag.
**GitHub demo:** Small API script in the messaging comparison.

**Top 10 Q&A**
1. **Mailchimp's market?** SMBs needing easy email marketing and basic automation.
2. **Audience best practice?** One audience, segmented by tags/groups, to avoid duplicate billing and fragmentation.
3. **Tags vs groups vs segments?** Tags are internal labels. Groups are subscriber-selected interests. Segments are filters combining conditions.
4. **Customer Journeys?** Automation builder with triggers, conditions and actions.
5. **Mandrill?** Transactional email add-on (API/SMTP).
6. **API base URL?** Includes the datacentre prefix (e.g. `us21.api.mailchimp.com`).
7. **Webhooks?** Notify on subscribe, unsubscribe, profile update and cleaned events.
8. **E-commerce features?** Store connections, product recommendations, abandoned cart automations.
9. **Pricing?** Contacts-based tiers (includes unsubscribed contacts in some plans, so clean lists).
10. **When to migrate off?** Advanced segmentation, SMS/omnichannel or real-time event needs: move to Klaviyo/Braze.

## Adobe Campaign (v8 / Classic)
**Refresh:** Campaign v8 (cloud, Snowflake-backed FDA) vs Classic v7; workflows (targeting, enrichment, segmentation), deliveries, typology rules, data schemas (extending recipient), message centre (transactional), APIs (REST/SOAP), integration with AEP/AJO.
**Lab:** Doc-based; design a campaign workflow (query → enrichment → split → delivery) and a schema extension XML.
**GitHub demo:** `adobe-campaign-workflow-design.md`.

**Top 10 Q&A**
1. **Campaign vs AJO?** Campaign is batch-oriented, workflow-heavy, complex segmentation and direct mail. AJO is real-time, event-triggered journeys on AEP.
2. **What are workflows?** Visual canvases for targeting, data management and deliveries.
3. **Schema extension?** Adding fields/tables to the data model via XML schemas.
4. **Typology rules?** Pre-send rules for control, filtering and pressure (fatigue) management.
5. **Message Center?** Transactional messaging module: real-time events trigger templated messages.
6. **Campaign v8 architecture?** Cloud-hosted with a Snowflake-based database for scale.
7. **APIs?** SOAP (classic) and REST APIs for profiles, transactional messages and workflows.
8. **Integration with AEP?** Audience sharing (RTCDP destinations) and profile/feedback data exchange.
9. **Direct mail?** Native support with extraction files to print providers.
10. **When is Campaign still right?** Complex batch, multi-channel including offline, heavy data management in regulated industries.

## Adobe Journey Optimizer (AJO)
**Refresh (certified):** Journeys (unitary, audience-triggered, business events), events (unitary/business), actions (channels + custom actions), conditions, waits; Offer Decisioning / Decisioning (rankings, rules, caps); content and personalisation editor; experimentation; channels (email, SMS, push, in-app, web, code-based); orchestrated campaigns; AI features; journey reporting in CJA.
**Lab:** Write a journey spec with a custom action calling your demo endpoint (webhook) and a decision policy.
**GitHub demo:** `ajo-journey-spec`: JSON event schema + journey diagram + custom action config.

**Top 10 Q&A**
1. **Unitary vs audience journeys?** Unitary are triggered per individual event in real time. Audience journeys run on segments/audiences (batch or streaming).
2. **Business events?** Non-profile events (e.g. product back in stock) that fan out to qualifying profiles.
3. **Custom actions?** Outbound API calls from a journey to third-party systems.
4. **Decisioning?** Selecting the best offer/content using eligibility rules, ranking (formula/AI) and capping.
5. **Journey guardrails?** Throughput caps, re-entrance settings, wait limits and timeout handling.
6. **Experimentation in AJO?** Content experiments (A/B) with statistical reporting.
7. **Personalisation editor?** Uses profile, context and decision data with Handlebars-style expressions.
8. **Data dependencies?** Everything is based on AEP profiles/events, so schemas and identity must be solid.
9. **AJO vs Campaign?** Real-time, event-driven and API-first vs batch, workflow-driven.
10. **Reporting?** Built-in journey and message reports, plus CJA for cross-channel analysis.

## Marketo Engage
**Refresh:** Programs (email, engagement/nurture, events, default), smart campaigns (smart list + flow + schedule), lead scoring, tokens, revenue cycle modelling, Salesforce/Dynamics sync, Munchkin tracking, REST API (OAuth client credentials, bulk import/extract), webhooks; Adobe Journey Optimizer B2B Edition context.
**Lab:** Doc-based; design a lead-scoring model + nurture program; sample REST calls (bulk lead import) in Postman format.
**GitHub demo:** `marketo-scoring-nurture-design.md`.

**Top 10 Q&A**
1. **Marketo's sweet spot?** B2B marketing automation: lead management, nurture, scoring and CRM sync.
2. **Smart campaign anatomy?** Smart list (who/trigger), flow (actions), schedule (when/qualification rules).
3. **Trigger vs batch campaigns?** Triggers fire in real time on activity. Batch runs on a schedule against a list.
4. **Lead scoring?** Behavioural + demographic score fields updated by smart campaigns; thresholds drive MQL.
5. **Programs and channels?** Programs group assets and campaigns; channels define progression statuses for reporting.
6. **CRM sync?** Native bidirectional sync with Salesforce/Dynamics.
7. **Munchkin?** Marketo's JS tracking for web activity, linked to known leads after form fill/click.
8. **Tokens?** Reusable variables at program/folder level (`{{my.token}}`).
9. **API limits?** Daily quota and rate limits, so use bulk APIs for volume.
10. **Engagement programs?** Streams of content with cadence for nurture.

## Zendesk
**Refresh:** Tickets, users/organisations, triggers/automations, macros, views, SLAs, Guide (knowledge base), messaging (web/mobile, social), Zendesk AI agents, Sunshine Conversations, Support/Ticketing REST API, webhooks, apps framework.
**Lab:** Trial: create tickets via API from the messaging lab; trigger → webhook to Slack; set an SLA policy.
**GitHub demo:** Service leg of `abandoned-basket-multichannel`.

**Top 10 Q&A**
1. **Triggers vs automations?** Triggers run on ticket create/update events. Automations run on time-based conditions (hourly).
2. **Macros?** Agent-applied templates that update fields and add replies.
3. **What is Zendesk Guide?** Knowledge base / help centre for self-service and AI answers.
4. **AI agents?** Automated resolution bots plus agent copilot features.
5. **APIs?** REST APIs for tickets, users and orgs; webhooks for outbound events.
6. **Omnichannel?** Email, chat/messaging, voice, social in a unified workspace.
7. **SLA policies?** Target response/resolution times by priority and conditions.
8. **Integration with CRM/e-com?** Apps and APIs to show order data in the agent sidebar.
9. **Sunshine Conversations?** A messaging API platform for multichannel conversations.
10. **Zendesk vs ServiceNow?** Zendesk is customer service (B2C/SMB-friendly). ServiceNow is enterprise workflow (ITSM plus CSM).

## ServiceNow
**Refresh:** Now Platform (tables, records, workflows/Flow Designer, IntegrationHub), ITSM (incident, problem, change), CSM, ITOM (event management, discovery), service catalogue, scripting (business rules, client scripts), REST Table API, Scripted REST, MID Server, Now Assist (AI agents), event integration from monitoring tools (Datadog/PagerDuty).
**Lab:** Free PDI: create an incident via Table API from a Datadog/monitoring webhook payload; Flow Designer → Slack notification.
**GitHub demo:** `monitoring-to-servicenow-incident` (ties monitoring + ITSM, very credible for SA roles).

**Top 10 Q&A**
1. **What is the Now Platform?** ServiceNow's single data model and workflow platform underpinning ITSM, CSM, HR and more.
2. **Incident vs problem vs change?** Incident restores service. Problem finds root cause. Change manages controlled modifications.
3. **Table API?** REST CRUD on any table (`/api/now/table/incident`).
4. **Flow Designer & IntegrationHub?** Low-code workflows with spokes (connectors) to external systems.
5. **MID Server?** On-prem agent enabling discovery and integrations behind firewalls.
6. **Business rules vs client scripts?** Server-side logic on DB operations vs browser-side form behaviour.
7. **Event management?** Ingests monitoring alerts (Datadog, etc.), correlates them and creates incidents.
8. **Now Assist?** GenAI summarisation, agentic workflows and AI agents on the platform.
9. **CMDB?** Configuration management database of CIs and relationships, critical for impact analysis.
10. **Free learning route?** Personal Developer Instance + ServiceNow University (formerly Now Learning).
