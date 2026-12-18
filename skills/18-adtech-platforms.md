# 18 · Adtech Platforms (gap-fill)

**Gap this closes:** The CV and [05 · Advertising & Measurement](05-advertising-measurement.md) cover the *walled-garden buying* side: Meta, Google Ads, Merchant Center, Consent Mode v2 and Microsoft Ads. What was missing is the **programmatic and data-collaboration stack**: DSPs, the enterprise ad server, retail media clean rooms, the second big social conversion API, and identity. Those are the platforms adtech and retail media SA roles ask about.

> **Hands-on lab:** [`labs/adtech`](../labs/adtech) (6 modules, 34 tests, runs in CI). This file is the refresh guide and Q&A; the lab is the proof.

## Why these five (research, Dec 2026)
| # | Platform | Evidence it belongs in a top 5 | Lab |
|---|---|---|---|
| 1 | **The Trade Desk** | Largest independent DSP. DV360, TTD and Amazon held over 90% of DSP spend in Q1 2026 (vs 70% in 2022), per Guideline data reported by PPC Land. TTD created UID2 and runs OpenPath | A1, A2 |
| 2 | **Google DV360 + Campaign Manager 360** | DV360 has the largest DSP share in most estimates; CM360 is the ad server most enterprise advertisers use to count across DSPs and publishers | A3 |
| 3 | **Amazon Ads + AMC** | Amazon DSP went from under 10% to nearly 20% share in about 15 months (Guideline); AMC is free to eligible advertisers and is the clean room retail and CPG brands meet first | A4 |
| 4 | **TikTok for Business** | The largest social ad platform not already covered; Events API 2.0 is the same server-side pattern as Meta CAPI with different rules | A5 |
| 5 | **LiveRamp** | The default identity (RampID, ATS) and clean-room layer; Publicis completed its $2.2bn acquisition on 2 Nov 2026 under an FTC neutrality order | A6 |
| + | **Programmatic foundations** (OpenRTB, Prebid, sellers.json, TCF/GPP) | Not a vendor, but every DSP/SSP conversation assumes it | A1 |

**Runners-up** (worth a read, not a lab yet): **LinkedIn Ads** (Conversions API, B2B), **Pinterest and Snap** conversion APIs, **Yahoo DSP** and **StackAdapt** (the other DSPs on agency rosters), **Criteo** (retail media), **Magnite / PubMatic / Index Exchange** (SSPs), **Google Ad Manager** (publisher ad server). Microsoft has exited the standalone DSP market (Microsoft Invest, formerly Xandr) and now partners with Amazon DSP.

## How a Solutions Architect talks about this category
- **Two sides of one auction.** Publishers sell through Prebid and SSPs; advertisers buy through DSPs. OpenRTB is the shared language, and identity, consent and supply-chain data ride inside the bid request.
- **Signals in, outcomes out.** DSPs and social platforms optimise only as well as the IDs and conversions you send them, the same lesson as Meta CAPI, applied to TTD (UID2), TikTok (Events API) and CM360 (offline conversions).
- **Count once, reconcile everywhere.** The ad server (CM360) is the neutral counter; DSPs and platforms will differ. Agree tolerances and a billing source up front.
- **Collaborate without copying.** Clean rooms (AMC, LiveRamp, Ads Data Hub, Snowflake) replace file swaps. Hashed email is pseudonymous, not anonymous.
- **Prove incrementality.** Retail media and DSP sellers all claim ROAS; holdouts, geo tests and MMM decide what was actually caused.

## Category lab: "Programmatic signal and measurement loop"
1. **Bid request:** build an OpenRTB 2.6 request with a UID2 token, TCF consent and an schain; check the schain against sellers.json; run a DSP with caps, pacing and bid shading (A1, A2).
2. **Count:** generate Floodlight counter/sales tags; upload offline conversions to CM360 v5; create a DV360 line item that passes the EU political ads check (A3).
3. **Retail media:** pull Amazon Sponsored Products reports asynchronously; run AMC-style SQL and watch the aggregation threshold suppress detailed rows (A4).
4. **Social:** fan one purchase out to Meta, TikTok and Google behind a single consent gate; simulate TikTok de-duplication (A5).
5. **Collaborate:** show why hashed emails leak, use partner-encoded IDs, and measure lift in a clean room with thresholds and noise (A6).
- **GitHub demo:** [`labs/adtech`](../labs/adtech); next step is a Postman folder against the TikTok and Amazon sandboxes.

---

## Programmatic foundations: OpenRTB, Prebid, sellers.json, TCF
**Refresh:** OpenRTB 2.6 objects (`imp`, `site`/`app`, `device`, `user.eids`, `regs`, `source.schain`); first-price auctions (`at=1`) and bid shading; **Prebid.js** (open-source header bidding; v10 shipped July 2025; v11 removed Protected Audience and video ad-pod support and blocks undisclosed browser storage by default) and **Prebid Server**; price granularity and `hb_pb`; ads.txt / app-ads.txt, sellers.json and the SupplyChain object; IAB TCF v2.2 strings and GPP; PMPs and programmatic guaranteed deals; supply-path optimisation. Microsoft shut down the free hosted Prebid Cache on 30 April 2026, so video setups needed a new cache.
**Lab:** A1 in [`labs/adtech`](../labs/adtech): request builder and validator, sellers.json check, toy DSP, auction, price buckets.
**GitHub demo:** `labs/adtech/src/openrtb.py`.

**Top 10 Q&A**
1. **What is OpenRTB?** The IAB Tech Lab's JSON protocol for real-time bidding between exchanges/SSPs and DSPs: a BidRequest describing the impression, user, device and context, and a BidResponse with prices and creatives.
2. **What is header bidding?** Asking several exchanges for bids in parallel before the ad server call, so the ad server compares real bids instead of a waterfall. Prebid.js is the dominant open-source implementation.
3. **Client-side vs server-side header bidding?** Client-side runs the auction in the browser (more cookie matching, slower pages). Prebid Server runs it on a server: faster pages and works in apps and CTV, but with weaker user matching.
4. **What are `hb_pb` and price granularity?** Prebid rounds the winning CPM down into a bucket (e.g. $0.10 steps to $20 for "medium") and passes it as a key-value; the ad server needs a matching line item for each bucket.
5. **What does `user.eids` carry?** Extended IDs from identity providers (UID2, RampID, ID5, SharedID…), each with a `source` domain and one or more `uids`.
6. **What are ads.txt, sellers.json and schain?** ads.txt lists who may sell a publisher's inventory; sellers.json lists each exchange's sellers and whether they're publishers or intermediaries; the schain object records every hop in the bid request. Together they let buyers verify a supply path.
7. **What is supply-path optimisation (SPO)?** Buyers cutting the number of exchanges and resellers they buy through, to reduce fees and duplicate auctions. OpenPath (TTD) and Amazon's direct publisher deals are examples.
8. **PMP vs programmatic guaranteed?** A PMP is an invitation-only auction with a deal ID and floor. Programmatic guaranteed is a fixed price and fixed volume bought through the DSP, like a direct buy without insertion orders.
9. **How does consent travel in a bid request?** `regs.gdpr` plus the TCF string in `user.consent` (OpenRTB 2.6), and/or `regs.gpp` with `gpp_sid` for the Global Privacy Platform. With no valid consent, EU buyers typically don't bid or bid contextually.
10. **Why does a DSP not bid on traffic you expected it to?** Common causes: no ID or consent, wrong sizes or formats, floors above its bids, an incomplete schain or an unauthorised seller, frequency caps or budget pacing, and blocked domains or brand-safety categories.

## The Trade Desk (Kokai, UID2/EUID, OpenPath)
**Refresh:** Largest independent DSP. **Kokai** (launched 2023, built on the **Koa** AI from 2018) replaced Solimar, and by February 2026 almost all clients were on it; the **Kokai Zuma** release (Aug 2026) added agentic automation of campaign changes. Hierarchy: partner → advertiser → campaign → ad group. Inventory across open web, CTV, audio and retail data partners; **OpenPath** (direct publisher integration); **Ventura** (TV operating system and, from Feb 2026, the Ventura Ecosystem with V and Nexxen); **Deal Desk**; **OpenTTD** (Mar 2026), one API portal for UID2, EUID, OpenPass, OpenAds and OpenPath. Commercial context: agency audits and fee pressure in 2026 (Publicis advised against TTD in March, resolved by mid-June; Dentsu and WPP left OpenPath in February) while Amazon DSP competes on price.
**Lab:** A1 (DSP mechanics) and A2 (UID2 token generation with the real v2 envelope).
**GitHub demo:** `labs/adtech/src/uid2.py`.

**Top 10 Q&A**
1. **What is Kokai?** The Trade Desk's current buying platform, which spreads its Koa AI through planning, bidding and measurement. It replaced Solimar.
2. **How does TTD differ from DV360 and Amazon DSP?** It's independent: no owned media (no YouTube, no Amazon retail), so its pitch is objectivity across the open internet and CTV. DV360 brings YouTube and Google data; Amazon brings shopper data, Prime Video and lower fees.
3. **What is UID2?** An open-source identifier built from a normalised, hashed email or phone, turned by UID2 operators into encrypted, rotating tokens. Participants must honour a global opt-out. TTD created it; IAB Tech Lab hosts the code and docs.
4. **UID2 vs EUID?** EUID is the European version, with its own operators, consent requirements (TCF) and opt-out, for EEA and UK traffic.
5. **How does a publisher integrate UID2?** After login or consent, the server calls `POST /v2/token/generate` with an encrypted envelope (API key plus client secret; never from the browser), stores the token, refreshes it on schedule, and passes it to Prebid's user ID module so it appears in `user.eids`.
6. **What is OpenPath?** TTD's direct integration with publishers, bypassing SSPs, for a cleaner and cheaper supply path, especially in CTV.
7. **What is Ventura?** TTD's TV operating system for smart-TV makers, pitched as a more transparent alternative to platform-owned TV OSes. It extended into a partner ecosystem in 2026.
8. **What does the TTD API cover?** REST APIs for campaign and ad group management, reporting, audiences and data, plus the OpenTTD portal for identity and inventory products. Agencies use them to automate trafficking and pull performance into warehouses.
9. **What is Koa doing to bids?** Predicting the value of each impression for the goal (CPA, ROAS, reach) and adjusting bids within the advertiser's guardrails; the 2026 releases added optimisation modes and agent-driven changes.
10. **What would you ask a client moving budget from TTD to Amazon DSP?** Which KPI and measurement design decides it (incrementality, not last touch); identity coverage (UID2 vs Amazon logins); CTV supply overlap; fees versus outcomes; and whether retail data is needed outside Amazon.

## Google Display & Video 360
**Refresh:** Google Marketing Platform DSP. Hierarchy: partner → advertiser → campaign → insertion order → line item (→ ad group for YouTube). Inventory: Google Ad Manager, third-party exchanges, YouTube & partners, CTV; Marketplace deals; Floodlight/CM360 for conversions; audiences from Google, first-party lists and partners. **API v4** (GA March 2025; v3 sunset 7 Oct 2025) and **Structured Data Files (SDF)** for bulk changes. Since **8 Sept 2025** every new line item must declare whether it contains **EU political ads** (or inherit a "does not contain" declaration from the advertiser). From **23 Feb 2026** targeting at campaign and IO level was retired; assign targeting to line items. YouTube & Partners line items can't be created through the API.
**Lab:** A3 builds a v4 `lineItems.create` body and checks it.
**GitHub demo:** `labs/adtech/src/gmp.py`.

**Top 10 Q&A**
1. **What is DV360?** Google's enterprise DSP for display, video, YouTube, audio and CTV, part of Google Marketing Platform with CM360, Search Ads 360 and GA4.
2. **DV360 vs Google Ads for YouTube?** Google Ads is self-serve, auction-only. DV360 adds programmatic guaranteed and reservation deals, third-party inventory, cross-exchange frequency management and agency-scale controls.
3. **What's the object hierarchy?** Partner → advertiser → campaign → insertion order (budget and pacing) → line item (bidding and targeting) → creatives.
4. **API or SDF?** The API for programmatic create/read/update and automation; SDF (CSV) for bulk edits of thousands of entities. Many teams use both.
5. **What changed in the EU political ads rules?** Since September 2025 uploads fail unless each new line item (or its advertiser) declares whether it serves EU political ads, following Google's decision to stop serving them in the EU.
6. **How do you manage frequency across DSP and YouTube?** DV360 frequency caps at IO and line item level, which can span YouTube and the open web for signed-in and cookie-based users. That cross-inventory capping is one of DV360's selling points.
7. **What are Marketplace and deals?** DV360's deal inventory: open auction, private auction (PMP), preferred deals and programmatic guaranteed, negotiated with publishers or curated packages.
8. **How does DV360 get conversions?** Floodlight activities (usually via CM360), GA4 key events where linked, and offline conversions uploaded to CM360.
9. **How do you handle API versioning?** Track the deprecation schedule, test against new versions early, and pin client-library versions. DV360 v3 sunset seven months after v4 went GA.
10. **What is Ads Data Hub?** Google's BigQuery-based clean room for analysing Google campaign data (YouTube, DV360, CM360) with your own data, subject to aggregation and privacy checks (about 50 users per row with difference checks, lower with noise).

## Google Campaign Manager 360
**Refresh:** The enterprise ad server: trafficking (advertisers, campaigns, placements, ads, creatives), third-party ad tags served into DSPs and publishers, **Floodlight** conversion tags (counter vs sales, `ord`, custom `u` variables), verification, path-to-conversion and attribution reporting, and Data Transfer files. **API v5** (released Sept 2025; v4 sunset 26 Feb 2026) requires the `euPoliticalAdsDeclaration` on new campaigns. **Offline conversions** go in through `conversions.batchinsert` with a Floodlight activity, configuration, `ordinal`, `timestampMicros` and exactly one identifier (gclid, dclid, matchId, encrypted user ID, mobile device ID…); verify in a Floodlight report within 28 days.
**Lab:** A3: Floodlight URLs, batchinsert body, per-row error handling, discrepancy check.
**GitHub demo:** `labs/adtech/src/gmp.py`.

**Top 10 Q&A**
1. **Why use an ad server when DSPs report too?** One neutral count of impressions, clicks and conversions across every DSP, publisher and channel, with de-duplicated attribution. It's often the billing and verification source.
2. **What is Floodlight?** CM360's conversion tracking. A configuration holds activities (counter or sales), and tags fire via gtag.js, GTM or server-side.
3. **Counter vs sales tags?** Counter tags count visits or actions (standard, unique or per session). Sales tags carry revenue and quantity, and the order ID in `ord` de-duplicates repeat fires.
4. **What are `u` variables?** Custom Floodlight variables (u1, u2…) for things like product category or new vs returning customer, usable in reports and audiences.
5. **How do offline conversions work?** Map a CRM or POS sale to an identifier CM360 knows (click ID, match ID or encrypted user ID), then `batchinsert` it against a dedicated offline Floodlight activity with a unique `ordinal` for de-duplication.
6. **What does `ordinal` do?** It de-duplicates: same activity, identifier and ordinal means the same conversion. Use the order or transaction ID.
7. **What does partial failure look like?** The response has `hasFailures` and a status per conversion, so you retry or fix only the failed rows (e.g. NOT_FOUND for an unknown click).
8. **Why do CM360 and DSP numbers differ?** Different counting points (served vs rendered), invalid-traffic filtering, time zones, latency and trafficking errors. Under about 10% is typical; agree tolerance and billing source.
9. **How does CM360 relate to GA4 and Google Ads?** Floodlight conversions can be shared with DV360, SA360 and Google Ads, and GA4 can be linked for site engagement. Pick primary conversion sources carefully to avoid double counting.
10. **What changed in API v5?** Mainly the EU political ads declaration being required for new campaigns (and when adding placements, ads or creatives to existing ones); v4 stopped working on 26 Feb 2026.

## Amazon Ads (Sponsored Ads and Amazon DSP)
**Refresh:** **Sponsored Products, Sponsored Brands, Sponsored Display, Sponsored TV** (search and onsite retail media) and **Amazon DSP** (Amazon O&O such as Prime Video, Twitch and Fire TV, plus third-party exchanges). The DSP has been taking share on price (reported 0% fee on programmatic guaranteed deals for Amazon-owned media and 1% on open web) and on shopper signals. Ads API: Login with Amazon OAuth, profiles (marketplace + advertiser) in the `Amazon-Advertising-API-Scope` header, regional endpoints (NA, EU, FE). **Reporting v3** is asynchronous (create → poll → download gzipped JSON, up to 31 days per request), and attributed sales keep updating for the attribution window. On the sell side, Amazon Publisher Services opened a Prebid adapter in beta in January 2026.
**Lab:** A4: v3 report lifecycle with back-off, ACOS/ROAS, re-pull window.
**GitHub demo:** `labs/adtech/src/amazon_ads.py`.

**Top 10 Q&A**
1. **Sponsored Products vs Amazon DSP?** Sponsored Products are cost-per-click keyword/product ads in Amazon search and detail pages. The DSP buys display, video and CTV programmatically on and off Amazon, usually CPM, with Amazon audiences.
2. **What are ACOS and ROAS?** ACOS = ad spend ÷ attributed sales; ROAS = sales ÷ spend (the inverse). Neither shows incrementality or profit.
3. **Why do Amazon numbers change after the fact?** Attribution windows (up to 14 days for most Sponsored Ads, depending on ad type and seller vs vendor) mean later purchases are credited back to earlier clicks, so pipelines must re-pull recent days.
4. **How does Reporting v3 work?** POST a report definition (ad product, report type, columns, group-by, time unit), poll its status until COMPLETED, then download the file. It can take minutes to hours.
5. **What is a profile in the Ads API?** The advertiser-in-a-marketplace context passed in the scope header. Every call is scoped to one profile.
6. **Why is Amazon DSP gaining share?** Lower fees, unique logged-in shopper data and closed-loop sales measurement, Prime Video and other owned CTV, and partnerships (Roku, Microsoft's exit from DSP).
7. **What is new-to-brand?** Purchases from customers who haven't bought the brand on Amazon in the previous 12 months. It's used to argue for acquisition value.
8. **How do brands use Amazon data off Amazon?** Amazon DSP audiences on third-party inventory, AMC audiences, and clean-room collaborations. Raw shopper data never leaves Amazon.
9. **Sponsored TV?** Self-serve CTV ads on Amazon properties (Fire TV, Twitch, Prime Video placements) for Sponsored Ads advertisers, with no minimum spend.
10. **What would you build for a brand's Amazon reporting?** A scheduled v3 report pipeline into the warehouse with re-pulls for the attribution window, joined to Seller/Vendor Central sales and margin, plus AMC for path and incrementality questions.

## Amazon Marketing Cloud (AMC)
**Refresh:** A clean room built on **AWS Clean Rooms**. Advertisers write SQL over pseudonymous Amazon Ads events (DSP impressions, Sponsored Ads traffic, conversions, with up to 25 months of history) plus their own uploaded first-party data, and get **aggregated, anonymised outputs only**. **Aggregation thresholds** suppress rows representing too few users (practitioners usually cite about 100). **Audiences:** rule-based audiences need at least 2,000 user IDs; lookalikes 500–500,000. **APIs:** reporting (scheduled queries), audience management, signal ingestion. AMC is free to eligible advertisers, and Amazon made its paid-feature signals free to query from 2 June to 31 Dec 2026 (third-party signals such as Experian still need a subscription).
**Lab:** A4: AMC-shaped tables in DuckDB, path-to-conversion, new-to-brand, threshold suppression with a filtered-row summary, audience minimum.
**GitHub demo:** `labs/adtech/src/amazon_ads.py`.

**Top 10 Q&A**
1. **What is AMC?** Amazon's clean room for advertisers: SQL over event-level, pseudonymous ad and conversion data, returning only aggregates.
2. **How does it protect privacy?** Aggregation thresholds, no export of user-level rows, pseudonymous IDs, and limits on uploaded data and query patterns.
3. **Why does my query return empty rows?** Each output row must cover enough distinct users. Too many dimensions (postcode × device × day) push rows below the threshold. Roll up dimensions or widen the date range.
4. **Typical AMC analyses?** Path to conversion across DSP and Sponsored Ads, reach and frequency, overlap, time to conversion, new-to-brand, and audience building from behaviour.
5. **Can I upload my own data?** Yes: pseudonymous first-party data (e.g. hashed CRM or offline sales) joined to Amazon signals inside your AMC instance.
6. **How are AMC audiences activated?** Rule-based or lookalike audiences built in AMC are pushed to Amazon DSP (and increasingly Sponsored Ads) for targeting, with minimum sizes.
7. **AMC vs standard Amazon reports?** Standard reports are pre-aggregated, channel by channel. AMC joins channels at user level (inside the room) for custom questions such as overlap and sequencing.
8. **How does AMC compare with Ads Data Hub?** Same idea for different walled gardens: ADH runs on BigQuery over Google data, AMC on AWS Clean Rooms over Amazon data. Both enforce aggregation checks.
9. **Is the path-to-conversion table proof of incrementality?** No. Users exposed to more channels are often better prospects. Use lift studies or holdouts.
10. **How would you productionise AMC?** Version SQL in Git, schedule via the AMC API, land results in the warehouse, monitor for threshold-suppressed outputs, and document the privacy rules for stakeholders.

## TikTok for Business (Pixel and Events API 2.0)
**Refresh:** Ads Manager and Business Center; **TikTok Pixel** plus **Events API 2.0** (server-side; Events API 1.0 was scheduled for sunset by the second half of 2024) at `POST /open_api/v1.3/event/track/` with an Access-Token; `event_source` (web, app, offline, crm) and `event_source_id` (pixel code, app ID, event set ID); standard events (ViewContent, AddToCart, InitiateCheckout, CompletePayment…); matching keys (SHA-256 email, E.164 phone, external_id; `ttclid`, `_ttp`, IP, user agent); **de-duplication** on `event` + `event_id` within 48 hours (first received is kept, cross-channel copies merged); `test_event_code`; Limited Data Use; partner integrations (Shopify, GTM server-side, Segment, Tealium, mParticle, Hightouch).
**Lab:** A5: payload builder, batching, dedup simulator, one purchase fanned out to Meta/TikTok/Google.
**GitHub demo:** `labs/adtech/src/tiktok.py`.

**Top 10 Q&A**
1. **What is the TikTok Events API?** TikTok's server-to-server conversion API, the equivalent of Meta CAPI, for sending web, app, offline and CRM events.
2. **Why use it with the Pixel?** To recover events lost to browsers and blockers, add stronger matching keys, and send offline events. Send both with the same `event_id` so TikTok de-duplicates them.
3. **How does de-duplication work?** Events with the same `event` and `event_id` within 48 hours count once; TikTok keeps the first received and can enrich it with a later copy from the other channel.
4. **Which identifiers improve matching?** `ttclid` (from the ad click URL), the `_ttp` cookie, hashed email, E.164 phone and external ID, plus IP and user agent.
5. **How must data be hashed?** SHA-256 hex of normalised values: lower-cased, trimmed email; phone in E.164 *before* hashing. Don't double-hash.
6. **What is `event_source_id`?** The pixel code for web events, or the app ID / offline event set ID for other sources.
7. **How do you test?** Send a `test_event_code` and watch Test Events in Events Manager, then check diagnostics and the dedup rate.
8. **TikTok vs Meta event names?** Mostly similar, but TikTok's long-standing purchase event is `CompletePayment` where Meta uses `Purchase`. Map them explicitly.
9. **What does a weak setup look like in Events Manager?** Low match keys, high duplicate rates (missing or mismatched `event_id`), late events and missing values or currency. These hurt optimisation the same way low EMQ does on Meta.
10. **How do you do this without hand-coding?** Server-side GTM or a CDP connector (Segment, Tealium, mParticle, Hightouch, Shopify app), keeping consent and normalisation in one place.

## LiveRamp (RampID, ATS, Clean Room)
**Refresh:** Identity graph and data collaboration. **RampID** (pseudonymous, partner-encoded person/household ID), **Authenticated Traffic Solution (ATS)** for publishers (login → RampID envelope → bid request), **Clean Room** (LiveRamp Clean Room, formerly Habu) for overlap, measurement and retail media; the **data marketplace**; connectivity to 500+ technology and data partners and 25,000+ publisher domains. **Ownership:** Publicis agreed to buy LiveRamp in May 2026 (enterprise value about $2.2bn) and completed the deal on 2 Nov 2026 after an FTC consent order requiring neutrality and non-discriminatory access. LiveRamp runs as an independent company under CEO Scott Howe, but WPP and Omnicom signalled they'd wind down use, so expect competitor questions (UID2, ID5, InfoSum, Snowflake/AWS clean rooms).
**Lab:** A6: re-identification of hashed emails, partner-encoded IDs (the RampID principle), clean room with thresholds, noise and lift.
**GitHub demo:** `labs/adtech/src/cleanroom.py`.

**Top 10 Q&A**
1. **What does LiveRamp do?** Resolves identity across a company's and its partners' data (RampID) and lets them collaborate (onboarding, activation, clean rooms, measurement) without sharing raw PII.
2. **What is a RampID?** A pseudonymous identifier for a person or household from LiveRamp's graph, encoded differently for each partner so partners can't join files outside LiveRamp.
3. **What is ATS?** Authenticated Traffic Solution: publishers turn logged-in users' emails into RampID envelopes that ride in bid requests, making cookieless inventory addressable.
4. **What is data onboarding?** Matching offline or CRM records to digital identifiers and delivering them to ad platforms as audiences.
5. **What does the LiveRamp Clean Room do?** Lets brands, retailers and publishers run approved queries (overlap, attribution, reach) across each other's data on pseudonymous keys, with governance controls. It's also used by retail media networks for closed-loop measurement.
6. **Why does the Publicis acquisition matter?** LiveRamp's value was neutrality. Now an agency group owns it, so an FTC order requires neutral, non-discriminatory access, and rival agencies are reviewing alternatives. Expect procurement questions about data access and conflicts.
7. **RampID vs UID2?** RampID is proprietary and partner-encoded, with its own graph; UID2 is an open standard with one shared token space and a global opt-out. Many sellers pass both.
8. **Is a hashed email anonymous?** No. Anyone holding the email can recompute the hash, so it is personal data under GDPR. Partner encoding, tokens and clean rooms add protection.
9. **How do clean rooms prevent leakage?** Query allow-lists, minimum aggregation thresholds, no row-level export, audit logs, and sometimes differential-privacy noise against repeated or differencing queries.
10. **When would you not recommend LiveRamp?** When the client's data already sits in Snowflake/AWS/Databricks with a partner on the same platform (native clean rooms may suffice), when UID2 coverage is enough, or when neutrality concerns after the acquisition are a blocker.

---

## Sources
- DSP market share and concentration: [PPC Land, May 2026](https://ppc.land/amazon-google-and-meta-are-eating-the-ad-market-and-the-data-proves-it/); [eMarketer programmatic FAQ](https://www.emarketer.com/insights/programmatic-digital-display-ad-spending/); [Forrester](https://www.forrester.com/blogs/the-next-wave-dsps-become-omnichannel-ad-platforms/)
- The Trade Desk: [Kokai Zuma release](https://investors.thetradedesk.com/news-and-events/news/news-details/2026/The-Trade-Desk-Introduces-Kokai-Zuma-the-Latest-Release-of-Kokai/default.aspx); [Ventura Ecosystem](https://investors.thetradedesk.com/news-and-events/news/news-details/2026/The-Trade-Desk-Introduces-the-Ventura-Ecosystem-to-Advance-the-Future-of-CTV-Advertising-V-and-Nexxen-Join-as-the-First-Collaborators/default.aspx); [PPC Land on Kokai](https://ppc.land/kokai/) and [OpenTTD](https://ppc.land/the-trade-desk-opens-its-ecosystem-to-everyone-with-openttd/)
- UID2: [normalisation](https://unifiedid.com/docs/getting-started/gs-normalization-encoding), [encryption](https://unifiedid.com/docs/getting-started/gs-encryption-decryption), [token generate](https://unifiedid.com/docs/endpoints/post-token-generate)
- DV360: [v3 deprecation](https://developers.google.com/ads/blog/posts/2025/04/deprecation-of-display-video-360-api-v3), [EU political ads](https://developers.google.com/ads/blog/posts/2025/08/changes-for-supporting-european-union), [deprecations](https://developers.google.com/display-video/api/deprecations)
- CM360: [v4 sunset](https://developers.google.com/ads/blog/posts/2026/01/campaign-manager-360-api-v4-sunset), [v5 release](https://developers.google.com/ads/blog/posts/2025/09/announcing-v5-release-and-changes-for), [offline conversions](https://developers.google.com/doubleclick-advertisers/guides/conversions_upload)
- Amazon: [AMC product page](https://advertising.amazon.com/en-gb/solutions/products/amazon-marketing-cloud); [AMC audiences help](https://advertising.amazon.in/help/GCJ3WYYTCFVNGZQY); [PPC Land on AMC](https://ppc.land/amc/)
- Ads Data Hub: [privacy checks](https://developers.google.com/ads-data-hub/guides/privacy-checks)
- TikTok: [event deduplication](https://ads.tiktok.com/help/article/event-deduplication); [Tealium connector (v1.3 endpoint)](https://docs.tealium.com/server-side-connectors/tiktok-events-connector/)
- LiveRamp/Publicis: [MediaPost](https://www.mediapost.com/publications/article/419178/publicis-completes-liveramp-acquisition.html); [Marketing Dive](https://marketingdive.com/news/as-publicis-closes-liveramp-deal-some-brands-say-theyre-jumping-ship/873561); [The Drum](https://www.thedrum.com/news/publicis-closes-2-2bn-liveramp-deal-betting-neutral-tech-can-still-be-a-competitive-advantage)
- Prebid: [PPC Land on Prebid](https://ppc.land/prebid/); [Prebid 10 notes](https://docs.prebid.org/dev-docs/pb10-notes.html)
