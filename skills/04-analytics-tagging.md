# 04 · Analytics & Tagging

**CV line:** Adobe Analytics, Adobe CJA, Google Analytics 4, Amplitude, Mixpanel, Heap, FullStory, Chartbeat, Conviva; Adobe Experience Platform Tags (Launch), Tealium iQ, Google Tag Manager, Ensighten, Tag Commander, Qubit Opentag

## How a Solutions Architect talks about this category
- **Measurement plan first:** business questions → KPIs → events/dimensions → data layer → tags. Write it as a **Solution Design Reference (SDR)** or tracking plan.
- **Data layer as the contract** between developers and marketing. It should be vendor-neutral (e.g. a W3C CEDDL-style object or a GTM `dataLayer` push model).
- **Client-side vs server-side tagging** (GTM server-side, Tealium EventStream, Adobe Event Forwarding, Commanders Act server-side). This matters for privacy, performance, ad blockers and ITP cookie limits.
- **Consent first:** tags fire only after a CMP signal (Consent Mode v2, TCF 2.2, Adobe consent).
- **Analytics types:** marketing/web (GA4, Adobe Analytics), product (Amplitude, Mixpanel, Heap), experience/session replay (FullStory, Contentsquare), media/editorial (Chartbeat), video QoE (Conviva), and cross-channel/warehouse (CJA).

| Vendor | Free/hands-on route | Priority |
|---|---|---|
| Google Analytics 4 + BigQuery export | Free; GA4 demo account | ★★★ |
| Google Tag Manager (web + server-side) | Free; server container on Cloud Run | ★★★ |
| Amplitude | Free Starter plan | ★★★ |
| Mixpanel | Free plan | ★★ |
| Adobe Analytics / CJA | Certified (CJA); no free tier | ★★ |
| AEP Tags (Launch) | Needs Adobe org; docs | ★★ |
| Heap (now part of Contentsquare) | Free plan (check) | ★★ |
| FullStory | Trial | ★★ |
| Tealium iQ | Trial on request | ★★ |
| Chartbeat / Conviva | Docs | ★ |
| Ensighten (now **CHEQ Manage**) | Docs | ★ |
| Tag Commander (**Commanders Act**) | Docs (classic TagCommander docs marked deprecated in favour of the unified platform) | ★ |
| Qubit Opentag | **Legacy**: Qubit acquired by Coveo (2021) | ★ |

## Category lab (flagship): "Data layer → consent → GA4 + server-side GTM → BigQuery"
Uses the runnable demo in **`demos/datalayer-consent-demo/`** (included in this repo):
1. A demo storefront page pushes **GA4 e-commerce events** (`view_item`, `add_to_cart`, `begin_checkout`, `purchase`) to `dataLayer`.
2. A simple consent banner sets **Google Consent Mode v2** defaults (`ad_storage`, `analytics_storage`, `ad_user_data`, `ad_personalization` = denied) and updates on accept.
3. A live inspector panel shows every push and the consent state, which is ideal for screen-recording.
4. Extend it: connect your own GTM web container → GA4, then a **server-side GTM** container (Cloud Run) → GA4 + Meta CAPI (reuse your CAPI lab), then export GA4 → BigQuery and query funnels.
- **Shows:** measurement design, consent, client/server tagging, warehouse analysis, CAPI deduplication (`event_id`).

---

## Adobe Analytics
**Refresh:** Report suites, eVars (conversion variables, allocation/expiration), props (traffic), events (success), classifications, processing rules, marketing channels, Analysis Workspace, calculated metrics, segments, data feeds, Data Warehouse, API 2.0, Web SDK → Edge → Analytics (XDM mapping), Analytics source connector to AEP.
**Lab:** Write an SDR (spreadsheet) for the demo storefront: eVars/props/events with allocation and expiry, plus the XDM field mapping for Web SDK.
**GitHub demo:** `adobe-analytics-sdr-template`: SDR + XDM mapping + Workspace project screenshot (sanitised).

**Top 10 Q&A**
1. **eVar vs prop?** eVars persist and attribute conversions (with allocation and expiration). Props are hit-level traffic variables with no persistence.
2. **What is allocation?** How credit is assigned when an eVar has multiple values before a success event: most recent, original, or linear.
3. **What are classifications?** Lookup metadata uploaded against a variable value (e.g. campaign code → channel, creative).
4. **Processing rules vs VISTA?** Processing rules are UI-configured transformations at collection. VISTA rules are server-side custom rules set up by Adobe.
5. **How does Web SDK send to Analytics?** XDM payload → Edge Network → datastream with Analytics service → automatic mapping (or `data.__adobe.analytics`).
6. **Analysis Workspace?** A drag-and-drop analysis canvas with freeform tables, flow, fallout, cohort and attribution panels.
7. **Data feeds vs Data Warehouse?** Feeds are raw hit-level exports. DW provides custom scheduled reports with segments.
8. **How do you migrate AA → CJA?** Through the Analytics source connector or Web SDK into AEP datasets, then CJA connections and data views. Re-map eVars to XDM fields and rebuild projects.
9. **Marketing channel processing?** Rules that classify each hit into channels (first/last touch) at processing time.
10. **Common data-quality issues?** Double-counted page views, missing purchase IDs (duplicate orders), and broken eVar persistence after redesigns.

## Adobe Customer Journey Analytics (CJA)
**Refresh (certified):** Connections (AEP datasets: event, profile, lookup, summary), person ID stitching (field-based and graph-based), data views (components, derived fields, session settings), Workspace, cross-channel journeys (web + call centre + POS), Guided Analysis, Content Analytics, AI Assistant.
**Lab:** Document a cross-channel use case (web → call centre) as a connection + data view design with stitched IDs and a derived "channel path" field.
**GitHub demo:** `cja-cross-channel-design`: design doc + diagram.

**Top 10 Q&A**
1. **CJA vs Adobe Analytics?** CJA analyses any AEP dataset across channels using person-based IDs. AA is web/app-focused with report-suite processing.
2. **What is a connection?** It links AEP datasets into CJA, defining the person ID per dataset.
3. **What is a data view?** A configurable lens on a connection: components, attribution/persistence settings, sessions, derived fields. Retroactive, with no reprocessing.
4. **What is stitching?** Re-keying anonymous device IDs to a person ID after login: field-based (from the same dataset) or graph-based (identity graph).
5. **Derived fields?** Rule-built dimensions/metrics created at report time (e.g. case-when channel logic, URL parsing).
6. **Why is retroactivity important?** You can change attribution or sessionisation without re-implementing tracking.
7. **What datasets fit CJA?** Web/app events, CRM profiles, call-centre logs, POS transactions, survey data.
8. **How do you handle lookup data?** Lookup datasets keyed on a dimension (e.g. product SKU → category).
9. **What is a summary dataset?** Pre-aggregated data (e.g. ad spend by day/campaign) joined for ROI analysis.
10. **Licensing basis?** Rows of data and add-ons (e.g. Content Analytics, B2B).

## Google Analytics 4 (GA4)
**Refresh:** Event-based model, recommended e-commerce events, custom dimensions/metrics, key events (conversions), data streams, Measurement Protocol, Consent Mode v2 behavioural/conversion modelling, BigQuery export (daily + streaming), Explorations, audiences to Google Ads, data retention, attribution models (data-driven), GA4 MCP server (official, read-only).
**Lab:** The flagship category lab, plus five BigQuery SQL queries on the public GA4 e-commerce sample dataset (`bigquery-public-data.ga4_obfuscated_sample_ecommerce`): funnel, cohort retention, top products, channel revenue, session counts.
**GitHub demo:** `ga4-bigquery-cookbook`: annotated SQL. Note the SQL is the vehicle; the value is GA4 schema knowledge (event_params UNNEST).

**Top 10 Q&A**
1. **UA vs GA4 data model?** UA was session/hit-based with categories/actions/labels. GA4 is event-based with parameters, and everything is an event.
2. **Recommended vs custom events?** Recommended events (e.g. `purchase`, `add_to_cart`) unlock built-in reports. Custom events cover unique needs.
3. **What is Consent Mode v2?** Signals (`ad_storage`, `analytics_storage`, `ad_user_data`, `ad_personalization`) that adjust Google tag behaviour. In basic mode no tags load until consent; advanced mode sends cookieless pings for modelling. Required for EEA ads features.
4. **What's the Measurement Protocol?** A server-to-server API to send events to GA4 (e.g. offline conversions, refunds), using `api_secret`.
5. **Why export to BigQuery?** Raw event-level data, no sampling or thresholds, joins with CRM/cost data, and long retention.
6. **How do key events differ from conversions?** "Key events" is GA4's term for important events. "Conversions" are the subset shared to Google Ads for bidding.
7. **What is data thresholding?** GA4 hides rows when Google Signals is on and user counts are low, to protect privacy.
8. **How do you do cross-domain tracking?** Configure domains in the data stream so `_gl` linker parameters carry the client ID.
9. **Attribution in GA4?** Data-driven attribution by default; last-click is available. Lookback windows are configurable.
10. **Common GA4 implementation errors?** Duplicate purchases (no `transaction_id` dedupe), missing `currency`, not clearing `ecommerce` objects in dataLayer, and consent mis-sequencing.

## Amplitude
**Refresh:** Event taxonomy, user/event properties, Data (tracking plan / governance), charts (segmentation, funnels, retention, journeys), cohorts, Experiment (flags + A/B), Session Replay, Guides & Surveys, CDP/Audiences, warehouse-native mode, AI agents, official MCP server.
**Lab:** Free plan; instrument the demo app with the Browser SDK (`track`, `identify`), build a funnel and retention chart, create a cohort and run an Amplitude Experiment flag.
**GitHub demo:** `amplitude-product-analytics-demo`: taxonomy doc, SDK code, chart screenshots.

**Top 10 Q&A**
1. **Product analytics vs web analytics?** Product analytics focuses on user behaviour over time (retention, feature adoption) at user level. Web analytics focuses on acquisition and sessions.
2. **What is a tracking plan in Amplitude?** A governed list of events and properties (Amplitude Data) with validation and blocking.
3. **User properties vs event properties?** User properties describe the user (plan, country). Event properties describe the action (item, price).
4. **Retention chart types?** N-day, unbounded (rolling) and bracket retention.
5. **What is a behavioural cohort?** Users grouped by actions (e.g. did X 3+ times in 7 days), usable across charts and syncs.
6. **Amplitude Experiment?** Feature flags and experiments sharing the same event data, so analysis is integrated.
7. **Warehouse-native Amplitude?** Querying data in Snowflake/BigQuery directly without ingesting.
8. **Identity merging?** Device ID ↔ user ID merge on `setUserId`; avoid generic user IDs to prevent overmerge.
9. **Session Replay's value?** It links quantitative drop-offs to qualitative replays.
10. **Competitors?** Mixpanel, Heap (Contentsquare), PostHog, Pendo.

## Mixpanel
**Refresh:** Events and properties, Insights/Funnels/Flows/Retention reports, cohorts, Lexicon (data dictionary), group analytics (B2B), Warehouse Connectors, Session Replay, Spark AI / MCP.
**Lab:** Free plan; send events via the JS SDK and the Import API, build a funnel with a breakdown, define Lexicon descriptions.
**GitHub demo:** Comparison notes alongside Amplitude.

**Top 10 Q&A**
1. **Mixpanel's sweet spot?** Self-serve product analytics for product and growth teams, fast to answer questions.
2. **What is Lexicon?** Mixpanel's data dictionary for documenting and hiding events/properties.
3. **Funnels: conversion window?** The time allowed between steps. Ordering can be strict or any order.
4. **What are Flows?** Path analysis showing what users do before/after an event.
5. **Group analytics?** Analysis at account/company level for B2B SaaS.
6. **Warehouse Connectors?** Sync data from BigQuery/Snowflake/Databricks into Mixpanel on a schedule.
7. **Identity management?** Simplified ID merge linking `$device_id` and `$user_id`.
8. **Pricing driver?** Event volume.
9. **Data residency?** EU and India data centres are available.
10. **Mixpanel vs GA4?** Mixpanel is user-centric product analysis. GA4 is marketing/acquisition with Google Ads integration.

## Heap (part of Contentsquare)
**Refresh:** **Autocapture** (retroactive analysis without upfront tagging), defined events, Journeys, Effort Analysis, session replay, heatmaps; Contentsquare acquired Heap (completed Dec 2023) and integrated it into Contentsquare Product Analytics.
**Lab:** Free plan (if available) or Contentsquare docs: compare autocapture vs explicit tracking on the demo site; write the pros/cons.
**GitHub demo:** `autocapture-vs-tracking-plan.md` essay; good discussion material.

**Top 10 Q&A**
1. **Heap's key idea?** Autocapture all interactions, then define events retroactively, so there's no "we forgot to tag it".
2. **What happened to Heap?** Contentsquare acquired it (deal completed Dec 2023); its features now sit in Contentsquare's Product Analytics.
3. **Defined events?** Virtual events built by labelling captured interactions (CSS selectors, page views).
4. **Downsides of autocapture?** Brittle selectors after redesigns, data volume, PII capture risk, and weaker semantic meaning.
5. **When is a tracking plan still needed?** For business-critical events (purchase, signup) that need stable server-side truth.
6. **Session replay link?** Jump from a funnel drop-off to the replays of those users.
7. **Heap Connect?** Exports to warehouses for SQL analysis.
8. **Privacy controls?** Redaction of text/inputs and IP masking.
9. **Who buys Heap/Contentsquare?** Digital product, UX and e-commerce teams.
10. **How to position vs Amplitude?** Heap is speed-to-insight via autocapture. Amplitude leads on governed taxonomy and experimentation depth.

## FullStory
**Refresh:** Session replay, autocapture, frustration signals (rage clicks, dead clicks, error clicks), funnels, conversions, StoryAI, data direct to warehouse, privacy-by-default masking, mobile SDKs.
**Lab:** Trial; record sessions on the demo site, create a "rage click on checkout" segment and a conversion analysis.
**GitHub demo:** `fullstory-friction-analysis.md` with anonymised screenshots.

**Top 10 Q&A**
1. **What does FullStory do?** Digital experience analytics: replay and quantitative analysis of every interaction.
2. **What are frustration signals?** Rage clicks, dead clicks, error clicks and thrashed cursor, which flag UX friction.
3. **Private by default?** Text is masked by default. Elements can be excluded (`fs-exclude`) or unmasked deliberately.
4. **How do engineers use it?** To reproduce bugs: console errors and network logs alongside the replay.
5. **Data export?** Data Direct to Snowflake/BigQuery for joins with business data.
6. **Identify users?** `FS.identify` (or the newer API) with an internal ID; avoid raw PII.
7. **How does it help CRO?** It quantifies friction impact on conversion and prioritises fixes.
8. **Mobile support?** iOS/Android/React Native/Flutter SDKs.
9. **Performance concerns?** The script is async, with sampling and exclusions to manage volume.
10. **Competitors?** Contentsquare (with Hotjar/Heap), Quantum Metric, LogRocket, Microsoft Clarity (free).

## Chartbeat
**Refresh:** Real-time editorial analytics for publishers: concurrents, engaged time, recirculation, headline testing, historical dashboards, loyalty metrics.
**Lab:** Doc-based; design an editorial KPI dashboard spec (engaged minutes, recirculation, loyal visitors) and how to replicate it in GA4/Looker Studio.
**GitHub demo:** `publisher-kpi-spec.md`.

**Top 10 Q&A**
1. **Who uses Chartbeat?** News and media publishers' editorial teams.
2. **What is engaged time?** Time a reader is actively engaged (scrolling, moving, typing), measured via pings, rather than raw session length.
3. **Concurrents?** Number of people on a page/site right now.
4. **Headline testing?** A/B testing headlines for engagement in real time.
5. **Recirculation?** The share of readers who go on to another article, measuring content stickiness.
6. **Loyalty segments?** New, returning and loyal readers by visit frequency.
7. **How does it complement GA4?** GA4 handles marketing and conversion. Chartbeat handles newsroom decisions in real time.
8. **Implementation?** JS tag with page metadata (sections, authors).
9. **Subscriptions angle?** It identifies the content that drives conversion to paywall/subscription.
10. **Competitors?** Parse.ly (WordPress VIP), Marfeel.

## Conviva
**Refresh:** Streaming video and app experience analytics: quality of experience (QoE) metrics (video start failures, rebuffering ratio, bitrate), engagement, AI alerting, census-level data, now broader "digital experience" analytics.
**Lab:** Doc-based; write a QoE monitoring blueprint linking Conviva-style metrics to Datadog/observability alerts (ties to your monitoring background).
**GitHub demo:** `video-qoe-monitoring-blueprint.md`.

**Top 10 Q&A**
1. **What is Conviva?** Analytics for streaming quality and engagement across devices.
2. **Key QoE metrics?** Video start time, video start failures, exits before start, rebuffering ratio, average bitrate.
3. **Why it matters commercially?** Poor QoE drives churn and lowers ad revenue.
4. **Census vs sample?** Conviva measures every session (census) for granular diagnosis.
5. **Root-cause dimensions?** CDN, ISP, device, player version, geography.
6. **Integration?** SDKs in video players (web, mobile, CTV).
7. **Ad insights?** Ad QoE and ad delivery metrics alongside content.
8. **Alerting?** AI anomaly detection with real-time alerts.
9. **Link to observability?** It complements backend APM by showing client-side experience.
10. **Customers?** Major streaming services, sports and broadcasters.

## Adobe Experience Platform Tags (formerly Launch / DTM)
**Refresh:** Properties, extensions (Core, Web SDK, Analytics, Target), data elements, rules (events/conditions/actions), libraries and publishing flow (dev/stage/prod), environments, **Event Forwarding** (server-side), Reactor API, debugging with AEP Debugger.
**Lab:** Design a rules/data elements map for the demo storefront and a Reactor API script that lists rules (doc-based if no org).
**GitHub demo:** `aep-tags-implementation-guide`: naming conventions, rule matrix, publishing workflow.

**Top 10 Q&A**
1. **Data element vs rule?** Data elements are reusable variables (from dataLayer, cookies, DOM). Rules define when/what fires (event → conditions → actions).
2. **Extensions?** Packages adding capabilities (e.g. Web SDK, Analytics, third-party pixels).
3. **Publishing flow?** Build a library → dev → submit → stage → approve → prod, with environment embed codes.
4. **What is Event Forwarding?** Server-side forwarding of Edge Network data to third parties without client-side tags.
5. **How do you debug?** AEP Debugger, Assurance (Griffon) for edge events, browser console `_satellite` logs.
6. **Rule ordering?** Rule order values and "wait to run next action" settings manage sequencing.
7. **Consent integration?** Web SDK `setConsent` and rule conditions on the consent state from the CMP.
8. **Reactor API use?** Automating property management, audits and CI/CD of tag configs.
9. **Migration from DTM/legacy AppMeasurement?** Inventory, rebuild in Tags, move to Web SDK, then validate parity.
10. **Best-practice naming?** Prefixes by type/vendor (e.g. `DE | page.category`, `RULE | Analytics | Page View`).

## Tealium iQ Tag Management
**Refresh:** Profiles, UDO (utag_data), data layer variables, load rules, tags, extensions (JS, lookup tables, set data values), publishing environments, Tealium Consent, link to EventStream/AudienceStream.
**Lab:** Map the demo storefront data layer to a UDO and write load rules + extensions (pseudo-config) for GA4 and Meta Pixel.
**GitHub demo:** Combined with the Tealium CDP design.

**Top 10 Q&A**
1. **What is utag.js?** Tealium's main loader that evaluates load rules and loads tags.
2. **Load rules?** Conditions determining when a tag loads (page type, consent, environment).
3. **Extensions?** Logic for transforming data or behaviour; scoped to all tags, specific tags or pre-loader.
4. **utag.view vs utag.link?** `view` tracks page views (or SPA virtual views). `link` tracks events/interactions.
5. **Publishing?** Versions publish to dev/qa/prod environments.
6. **SPA support?** Disable auto-view and call `utag.view` on route changes.
7. **How do you audit tags?** Tealium Tools, Web Companion, and third-party scanners (ObservePoint).
8. **Consent?** Consent Manager or a CMP integration controlling tag categories.
9. **Why enterprises choose it?** Vendor neutrality, governance, a large tag marketplace, and the server-side path.
10. **Tealium vs GTM?** Tealium offers enterprise governance, support and a unified CDP. GTM is free and Google-centric, with growing server-side capability.

## Google Tag Manager (web + server-side)
**Refresh:** Containers, tags, triggers, variables, `dataLayer` pushes, Preview/Tag Assistant, workspaces/versions, templates (Community Template Gallery), **Consent Mode** settings and consent checks per tag, **server-side GTM** (clients, tags, first-party domain, Cloud Run/Stape hosting), GTM API.
**Lab:** The flagship lab, plus sGTM on Cloud Run sending GA4 and Meta CAPI with event_id deduplication.
**GitHub demo:** `gtm-container-export` (sanitised JSON) + sGTM deployment notes.

**Top 10 Q&A**
1. **Tags, triggers, variables?** Tags are what fires. Triggers are when. Variables supply dynamic values.
2. **Why push to dataLayer instead of scraping the DOM?** It's stable, developer-owned data independent of page layout.
3. **What is server-side GTM?** A container running on your server/cloud that receives events (e.g. from GA4) and forwards them to vendors, with data control and first-party context.
4. **Benefits of sGTM?** Fewer client scripts, better data control/PII stripping, longer first-party cookies, and ad-blocker resilience.
5. **How do clients work in sGTM?** Clients claim incoming requests (e.g. the GA4 client) and parse them into event data for tags.
6. **Consent in GTM?** Consent Initialization trigger, default/update commands, built-in consent checks per tag.
7. **How do you QA?** Preview mode, Tag Assistant, GA4 DebugView, and network inspection.
8. **Workspaces and versions?** Parallel editing with merge, versions for rollback, and environments for staging.
9. **Custom templates?** Sandboxed JS templates with permissions, safer than Custom HTML.
10. **Common anti-patterns?** Masses of Custom HTML tags, no naming conventions, firing on All Pages without consent checks, duplicate GA4 configs.

## Ensighten (now CHEQ Manage)
**Refresh:** Enterprise TMS with strong security/privacy focus: tag governance, client-side data loss prevention (blocking unauthorised data exfiltration), consent, server-side; CHEQ acquired Ensighten in 2022 and markets it as CHEQ Manage.
**Lab:** Write a "tag governance & web skimming" brief connecting Ensighten-style allow-listing with PCI DSS 4.0 6.4.3/11.6.1 (links to your RapidSpike CartShark experience).
**GitHub demo:** `client-side-security-and-tag-governance.md`: a strong differentiator piece.

**Top 10 Q&A**
1. **Who owns Ensighten?** CHEQ, a go-to-market security company (acquired 2022); the TMS is now branded CHEQ Manage.
2. **Ensighten's differentiator?** Security: tag allow-listing, blocking unknown scripts and data leakage prevention.
3. **What is client-side DLP?** Monitoring and blocking outbound requests carrying sensitive data to unapproved domains.
4. **How does this relate to PCI DSS 4.0?** Req. 6.4.3 requires inventory/authorisation of payment page scripts. Req. 11.6.1 requires tamper detection. Tag governance tools help evidence both.
5. **Privacy features?** Consent management and enforcement across tags.
6. **Server-side?** Server-side tag delivery reduces client exposure.
7. **Typical buyers?** Regulated industries: financial services, healthcare, telco.
8. **How is it deployed?** Bootstrap JS in `<head>`, with spaces/environments for publishing.
9. **Migration considerations?** Rebuild rules and data definitions; review security policies.
10. **Talking point for interviews?** It joins up martech and security, showing you understand risk as well as marketing.

## Tag Commander (Commanders Act)
**Refresh:** French enterprise TMS (TagCommander) with TrustCommander (CMP) and server-side platform (Commanders Act X / serverside), strong in Europe; classic TagCommander docs are now marked deprecated in favour of the unified platform.
**Lab:** Doc-based; map the demo data layer to Commanders Act's `cact('trigger', ...)` server-side event API and a TrustCommander consent category model.
**GitHub demo:** Comparison table of EU TMS/CMP vendors.

**Top 10 Q&A**
1. **Who is Commanders Act?** A French data/tag platform: TagCommander (TMS), TrustCommander (CMP), plus server-side data routing.
2. **Client-side vs server-side TagCommander?** Client-side loads JS tags in the browser. Server-side dispatches events from servers to vendors.
3. **TrustCommander?** Its consent management platform, integrated with tag firing.
4. **Why popular in Europe?** EU hosting, GDPR-centric design and local support.
5. **Event API?** `cact('trigger', 'purchase', {...})` sends events to the server-side platform.
6. **Data layer concept?** Container variables fed from the page's data layer.
7. **What's changing?** Consolidation onto a unified platform; legacy TagCommander docs are flagged deprecated.
8. **Typical customers?** French and EU retail, media and banking.
9. **Integration with GTM?** Server-side integrations and coexistence patterns.
10. **Competitors?** Tealium, GTM, Piano, Didomi (CMP), OneTrust (CMP).

## Qubit Opentag (legacy)
**Refresh:** Opentag was Qubit's free/open TMS (early 2010s, UK). Qubit pivoted to personalisation and was **acquired by Coveo in October 2021**; Opentag is effectively legacy.
**Lab:** None; include in `docs/legacy-migrations.md` (Opentag → GTM/Tealium migration checklist).
**GitHub demo:** Legacy migrations doc.

**Top 10 Q&A**
1. **What was Opentag?** An early open-source/free tag management system from London-based Qubit.
2. **What happened to Qubit?** It pivoted to AI personalisation and was acquired by Coveo in 2021; products became Coveo Merchandising/Experimentation Hubs.
3. **Is Opentag supported?** Treat it as legacy and migrate to a modern TMS.
4. **Migration steps?** Inventory tags and scripts, rebuild in GTM/Tealium with a data layer, run in parallel, then remove.
5. **What did Opentag pioneer?** Free tag management for SMBs, in the same era that tag vendors were pushing the data-layer concept through the W3C Customer Experience Digital Data community group. Verify Qubit's exact role before you quote it.
6. **What is the W3C CEDDL?** A 2013 W3C community spec for a standard `digitalData` object.
7. **Why mention it?** It shows long tag-management history and the evolution to server-side.
8. **Lesson learned?** Tag sprawl and governance issues recur across tools; the process matters more than the tool.
9. **Coveo today?** An AI search, recommendations and personalisation platform.
10. **Interview framing?** "I've implemented tag management since its early days (Opentag, Ensighten, TagCommander) through to server-side GTM and Event Forwarding."
