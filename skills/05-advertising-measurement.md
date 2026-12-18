# 05 · Advertising & Measurement

**CV line:** Meta (Ads Manager, Business portfolio, Events Manager, Meta Pixel, Conversions API with deduplication and Event Match Quality, Commerce Manager catalogues, Advantage+ catalogue ads); Google (Google Ads Search, Shopping, Performance Max; conversion tracking and Enhanced Conversions; Google Merchant Center; Consent Mode v2; Google Ads API); Microsoft Ads

> **Adtech gap-fill:** DSPs (The Trade Desk, DV360, Amazon DSP), Campaign Manager 360, AMC, TikTok Events API and LiveRamp are in [18 · Adtech Platforms](18-adtech-platforms.md) with a runnable lab in [`labs/adtech`](../labs/adtech).

> **Overlap note:** Meta CAPI and Google Ads conversion labs are already planned in your **Meta CAPI lab** work. This file **reuses** those labs, adds the surrounding platform knowledge (catalogues, campaign types, consent, measurement) and gives the Q&A. API mechanics are not repeated.

## How a Solutions Architect talks about this category
- **Signal quality is the product.** With third-party cookies gone, ITP and consent, ad platforms optimise only as well as the first-party signals you send them (CAPI, Enhanced Conversions, offline conversions).
- **Browser + server, deduplicated:** Pixel/gtag fires client-side; CAPI/server sends the same event with the same `event_id`/`transaction_id`; the platform deduplicates.
- **Catalogue-driven commerce ads:** product feed quality (IDs, GTINs, availability, price) drives Shopping/PMax/Advantage+ catalogue ads.
- **Consent is a gate and a signal:** Consent Mode v2, Meta's Limited Data Use, TCF strings.
- **Measurement triangle:** platform attribution vs analytics attribution vs incrementality (lift tests, MMM, e.g. Google Meridian or Meta Robyn, both open source).

## Category lab: "Full-funnel signal pipeline"
Extends `demos/datalayer-consent-demo`:
1. **Feed:** Generate a product feed (CSV/XML) from the demo catalogue → upload to **Google Merchant Center** (free) and a **Meta Commerce Manager catalogue** (free).
2. **Signals:** Pixel + CAPI (from your existing lab) with `event_id` dedupe; gtag + **Enhanced Conversions** (hashed email) with `transaction_id`.
3. **Consent:** Consent Mode v2 states visible in the inspector; show the difference in what's sent.
4. **Measure:** A notebook running **Meridian or Robyn** on synthetic spend/revenue data to explain MMM vs last-click.
- **GitHub demo:** `demos/ad-signal-pipeline/`: feed generator, dedupe diagram, EMQ checklist, MMM notebook.

---

## Meta Ads Manager & Business portfolio
**Refresh:** Business portfolio (formerly Business Manager): assets (ad accounts, Pages, pixels/datasets, catalogues), people and partner access, system users for APIs; Ads Manager hierarchy (campaign → ad set → ad); objectives (ODAX: Awareness, Traffic, Engagement, Leads, App promotion, Sales); Advantage+ automation; Meta Ads MCP server (open beta).
**Lab:** Set up a sandbox Business portfolio and ad account; create a draft Sales campaign (no spend) linked to the catalogue and dataset; document the permission model.
**GitHub demo:** `meta-business-setup-checklist.md`.

**Top 10 Q&A**
1. **What is a Business portfolio?** The container (formerly Business Manager) that owns ad accounts, Pages, datasets and catalogues, and manages people/partner access.
2. **Campaign vs ad set vs ad?** Campaign sets the objective. Ad set sets audience, budget, schedule and placement. Ad holds the creative.
3. **What are ODAX objectives?** The six simplified outcome-based objectives (Awareness, Traffic, Engagement, Leads, App promotion, Sales).
4. **What is Advantage+?** Meta's AI automation suite: Advantage+ sales/shopping campaigns, audience, placements, creative.
5. **System users?** Non-human users in the Business portfolio for API tokens (e.g. CAPI server integrations).
6. **Partner access?** Agencies get access to specific assets without owning them.
7. **Budget optimisation?** Campaign-level (Advantage campaign budget) vs ad set budgets.
8. **Attribution settings?** For example 7-day click / 1-day view; affects reported conversions and optimisation.
9. **What is a dataset?** Meta's unified container for Pixel, CAPI, offline and app events (Events Manager).
10. **How do AI agents interact now?** Meta's MCP server (open beta) lets AI assistants read and edit campaigns. Governance and human review matter.

## Meta Events Manager, Pixel & Conversions API
**Refresh (lab exists):** Datasets; Pixel standard events; CAPI server events; **deduplication** via `event_name` + `event_id` (or `fbp`/`external_id` fallback); **Event Match Quality (EMQ)** from customer information parameters (hashed `em`, `ph`, `fn`, `ln`, `external_id`, `fbc`, `fbp`, IP, UA); Test Events tool; diagnostics; CAPI Gateway / partner integrations; Limited Data Use.
**Lab:** Reuse the **Meta CAPI lab** with a Postman collection plus the server leg in sGTM.
**GitHub demo:** `meta-capi-lab` (link from this repo).

**Top 10 Q&A**
1. **Why use CAPI alongside Pixel?** To recover signal lost to browsers, ad blockers and ITP, and to send server/offline events, which improves optimisation and measurement.
2. **How does deduplication work?** Send the same event from Pixel and CAPI with a matching `event_name` and `event_id`; Meta keeps one, within a dedupe window.
3. **What is Event Match Quality?** A 0–10 score of how well event customer data matches Meta users. More (correctly hashed) identifiers mean a higher score.
4. **Which parameters must be hashed?** PII such as email, phone, names, city and DOB: SHA-256 after normalisation. `fbp`, `fbc`, IP and user agent are not hashed.
5. **What are `fbp` and `fbc`?** First-party cookies: browser ID and click ID (from `fbclid`). Pass them in CAPI for better matching.
6. **What is `action_source`?** Where the conversion happened (website, app, physical_store, system_generated…). It's required.
7. **How do you test?** Test Events tool with `test_event_code`, then diagnostics and the dedupe overview.
8. **CAPI Gateway?** A Meta-provided, cloud-hosted server-side setup for non-developers.
9. **Limited Data Use?** A flag (`data_processing_options`) for US state privacy laws restricting data use.
10. **Common failures?** Mismatched event_ids, double hashing, missing `event_source_url` and IP/UA, wrong timestamp format, and events older than allowed windows.

## Meta Commerce Manager catalogues & Advantage+ catalogue ads
**Refresh:** Catalogue setup (data feed, Catalog Batch API, partner platforms such as Shopify), required fields (id, title, description, availability, condition, price, link, image_link, brand), product sets, catalogue–dataset linking (content_ids must match), diagnostics; Advantage+ catalogue ads (formerly dynamic ads) for retargeting and broad audiences.
**Lab:** Feed upload + product sets + verify Pixel `content_ids` match catalogue IDs.
**GitHub demo:** Feed generator in `ad-signal-pipeline`.

**Top 10 Q&A**
1. **What is a catalogue?** A product (or hotel/flight/vehicle) inventory used for dynamic ads and shops.
2. **Why must `content_ids` match?** Advantage+ catalogue ads link user events to products by ID. A mismatch breaks retargeting.
3. **Feed update methods?** Scheduled feed fetch, Catalog Batch API, partner integrations.
4. **Product sets?** Filtered subsets (e.g. "Women's shoes > £50") for targeting specific products.
5. **What are Advantage+ catalogue ads?** Automatically personalised ads showing relevant catalogue products to each person.
6. **Retargeting vs broad audience?** Retargeting uses past viewers/carters. Broad finds new people likely interested in catalogue items.
7. **Common diagnostics?** Missing images, price/currency mismatches, availability errors, unlinked datasets.
8. **Localisation?** Country/language feeds or overrides.
9. **Shops link?** Catalogues power Facebook/Instagram Shops.
10. **Batch API vs feed?** Batch API suits frequent incremental updates (price/stock). Feeds suit full refreshes.

## Google Ads (Search, Shopping, Performance Max)
**Refresh:** Account structure; Search (keywords, match types, RSAs); Shopping (feed-driven, Merchant Center link); **Performance Max** (all-channel, asset groups, audience signals, listing groups); Demand Gen; Smart Bidding (tCPA, tROAS, max conversions/value); conversion goals; Google Ads MCP server (read-only).
**Lab:** Test account (Google Ads API test accounts are free); build a campaign structure via UI or API, and write a PMax "asset group design" doc.
**GitHub demo:** `google-ads-account-blueprint.md`.

**Top 10 Q&A**
1. **What is Performance Max?** A goal-based campaign type that uses AI to serve across Search, Shopping, YouTube, Display, Discover, Gmail and Maps from one campaign.
2. **Asset groups?** Collections of creatives (text, images, video) plus audience signals and listing groups.
3. **Audience signals?** Hints (customer lists, interests) to speed PMax learning; not hard targeting.
4. **Shopping vs PMax?** Standard Shopping gives more control over products and queries. PMax extends reach with less transparency.
5. **Match types?** Broad, phrase, exact. Broad plus Smart Bidding is Google's recommended default.
6. **Smart Bidding strategies?** Target CPA, Target ROAS, Maximise conversions/value, using auction-time signals.
7. **Conversion goals?** Account-level vs campaign-specific primary goals that drive bidding.
8. **Brand protection in PMax?** Brand exclusions, negative keyword lists (now supported), and search themes.
9. **How do you report PMax insights?** Insights tab, channel performance reporting, search term insights, asset reporting.
10. **What is Demand Gen?** Visual campaigns across YouTube, Discover and Gmail for mid-funnel demand.

## Google conversion tracking & Enhanced Conversions
**Refresh:** Google tag (gtag.js)/GTM conversion tags, conversion actions, `transaction_id` for dedupe, conversion value rules, **Enhanced Conversions for web** (hashed first-party data with conversions) and **for leads** (offline lead matching), offline conversion imports (GCLID/GBRAID/WBRAID), Consent Mode v2 modelling, Data Manager API.
**Lab:** Reuse the planned Google Ads conversions lab; add Enhanced Conversions via the GTM user-provided data variable.
**GitHub demo:** `google-enhanced-conversions-lab`.

**Top 10 Q&A**
1. **What are Enhanced Conversions?** Sending hashed first-party data (email, phone, address) with conversions so Google can match more of them to signed-in users.
2. **EC for web vs EC for leads?** Web supplements online conversion tags. Leads matches offline sales to online leads via hashed data.
3. **How is data hashed?** SHA-256 after normalisation (lower-case, trimmed); gtag can hash automatically.
4. **Why `transaction_id`?** To deduplicate repeated conversion fires (e.g. a thank-you page reload).
5. **What are GCLID/GBRAID/WBRAID?** Click identifiers; GBRAID/WBRAID handle iOS privacy constraints.
6. **Offline conversion import?** Uploading CRM outcomes keyed by click ID or hashed identifiers via UI, API or Data Manager.
7. **Conversion modelling?** Under Consent Mode, Google models conversions lost to consent denial.
8. **Conversion value rules?** Adjust values by audience, location or device for bidding.
9. **How do you validate?** Tag Assistant, conversion diagnostics, EC diagnostics (match rate).
10. **Common errors?** Firing on page view instead of confirmation, missing values/currency, duplicate tags (GA4 import + Ads tag both primary).

## Google Merchant Center
**Refresh:** Product data spec (id, title, description, link, image_link, availability, price, brand, gtin/mpn, condition), feeds (file, scheduled fetch, Content API → **Merchant API**), supplemental feeds, feed rules, diagnostics/disapprovals, free listings, local inventory, Merchant Center Next.
**Lab:** Upload the generated feed, fix diagnostics, add a supplemental feed for custom labels (margin buckets).
**GitHub demo:** Feed generator + `feed-optimisation-checklist.md`.

**Top 10 Q&A**
1. **Role of Merchant Center?** The hub for product data powering Shopping ads, PMax listing groups and free listings.
2. **Required attributes?** id, title, description, link, image_link, availability, price, plus brand/GTIN where applicable.
3. **Why are GTINs important?** They match products to Google's catalogue, improving eligibility and performance.
4. **Supplemental feeds?** Extra attributes layered onto the primary feed (custom labels, promotions).
5. **Custom labels?** User-defined values (margin, seasonality, best-sellers) for campaign segmentation.
6. **Feed rules?** Transformations applied in Merchant Center (e.g. append brand to titles).
7. **Common disapprovals?** Price mismatch with landing page, missing shipping, image issues, policy violations.
8. **Content API vs Merchant API?** Merchant API is the newer successor to the Content API for Shopping.
9. **Free listings?** Organic product listings on Google surfaces.
10. **Local inventory ads?** In-store availability via local product inventory feeds.

## Google Consent Mode v2
**Refresh:** Parameters (`ad_storage`, `analytics_storage`, `ad_user_data`, `ad_personalization`, plus `functionality_storage`, `personalization_storage`, `security_storage`), **basic vs advanced** implementation, default → update sequencing, region-specific defaults, `url_passthrough`, `ads_data_redaction`, CMP integrations (Google-certified CMPs, TCF), conversion and behavioural modelling.
**Lab:** Implemented in `demos/datalayer-consent-demo` (included).
**GitHub demo:** That demo.

**Top 10 Q&A**
1. **What is Consent Mode v2?** Google's API for passing user consent status to Google tags; v2 added `ad_user_data` and `ad_personalization` (required for EEA/UK).
2. **Basic vs advanced?** Basic blocks Google tags until consent. Advanced loads tags with denied defaults and sends cookieless pings, which enables modelling.
3. **Default vs update?** A `default` command must run before tags fire. `update` runs when the user makes a choice.
4. **Why does sequencing matter?** If tags fire before the default, they may set cookies or send data without consent.
5. **Region-specific defaults?** Set denied defaults only for EEA/UK regions via the `region` parameter.
6. **What does modelling recover?** Estimated conversions and behaviour for non-consenting users, aggregated.
7. **url_passthrough?** Passes ad click info via URL parameters when cookies are denied.
8. **ads_data_redaction?** Redacts ad click identifiers when `ad_storage` is denied.
9. **CMP role?** It collects consent and calls the Consent Mode update (certified CMPs integrate natively).
10. **How do you verify?** Tag Assistant consent tab, network `gcs`/`gcd` parameters, GA4 consent settings.

## Google Ads API
**Refresh (lab exists):** gRPC/REST, client libraries, developer token + OAuth, manager accounts (MCC), GAQL reporting, mutate operations, partial failure, versioning (monthly releases since 2026; **v26 latest major, Oct 2026**), Data Manager API for audiences/conversions.
**Lab:** Your existing Google Ads lab: test account, GAQL report and offline conversion upload.
**GitHub demo:** Link to that lab.

**Top 10 Q&A**
1. **What do you need to start?** A developer token (from a manager account), OAuth client credentials, a refresh token and a customer ID; test accounts for development.
2. **What is GAQL?** Google Ads Query Language: SQL-like queries over resources, segments and metrics.
3. **Mutate operations?** Create/update/remove resources via service mutate calls, with optional partial failure.
4. **Versioning?** Releases are now monthly. Each major version is available for about a year, so plan regular upgrades.
5. **Rate limits?** Based on developer token access level (test, explorer, basic, standard) and operations per day.
6. **Manager accounts?** MCCs manage multiple client accounts via the `login-customer-id` header.
7. **Reporting at scale?** `SearchStream` for large result sets.
8. **Offline conversions via API?** `ConversionUploadService` with GCLID or user identifiers.
9. **Recommendations API?** Fetch and apply Google's optimisation recommendations.
10. **Generative features?** Recent versions add asset generation services (AI text/image assets).

## Microsoft Advertising
**Refresh:** Bing/Microsoft network, Google Ads import, UET tag (Universal Event Tracking) + Consent Mode support, enhanced conversions, Microsoft Merchant Center & Shopping/PMax, LinkedIn profile targeting, Microsoft Advertising API, Copilot in ads.
**Lab:** Set up a UET tag in GTM on the demo site with consent; document Google import mapping.
**GitHub demo:** Add a UET leg to `ad-signal-pipeline`.

**Top 10 Q&A**
1. **Why Microsoft Ads?** Incremental search reach (Bing, Yahoo, AOL, Copilot surfaces), often at lower CPCs, skewing to older, higher-income B2B audiences.
2. **What is UET?** Universal Event Tracking: Microsoft's site tag for conversions and remarketing.
3. **Google import?** Import campaigns from Google Ads with scheduled sync.
4. **LinkedIn targeting?** Target by company, industry and job function (unique to Microsoft).
5. **Shopping on Microsoft?** Microsoft Merchant Center feeds power Shopping and PMax campaigns.
6. **Consent?** UET supports a consent mode (`ad_storage`) for EEA compliance.
7. **Enhanced conversions?** Hashed first-party data via UET to improve matching.
8. **Offline conversions?** Upload via MSCLKID.
9. **Audience Network?** Native ads across Microsoft properties (MSN, Outlook, Edge).
10. **API?** Bing Ads API (SOAP/REST) with SDKs for campaign management and reporting.
