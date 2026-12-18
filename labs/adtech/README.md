# Adtech Lab: DSPs, ad servers, retail media, social signals and clean rooms

> Shows how an advertiser's first-party data and conversions move through the **programmatic stack** (Prebid/OpenRTB → The Trade Desk / DV360 / Amazon DSP → Campaign Manager 360) and back out to **TikTok, Meta and Google**, with identity (UID2, RampID-style IDs) and **clean rooms** (AMC, LiveRamp, Ads Data Hub) doing the matching without sharing raw customer data.

The repo's [advertising guide](../../skills/05-advertising-measurement.md) and [Python lab](../python) already cover Meta (Pixel, CAPI, catalogues), Google Ads, Merchant Center, Consent Mode v2 and Microsoft Ads. This lab fills the gaps: the five adtech platforms that came up most often in the research behind [`skills/18-adtech-platforms.md`](../../skills/18-adtech-platforms.md) but weren't yet in the repo.

| # | Platform | Why it's in the top 5 |
|---|---|---|
| 1 | **The Trade Desk** (Kokai, UID2/EUID, OpenPath) | Largest independent DSP; created UID2, the open-source ID most open-web buyers now ask about |
| 2 | **Google Marketing Platform** (DV360 + Campaign Manager 360) | DV360 has the largest DSP share in most 2026 estimates; CM360 is the enterprise ad server and conversion source of truth |
| 3 | **Amazon Ads** (Sponsored Ads, Amazon DSP, AMC) | Fastest-growing major DSP; AMC is the clean room most retail and CPG brands meet first |
| 4 | **TikTok for Business** (Pixel + Events API 2.0) | Biggest social ad platform not yet covered; same CAPI pattern as Meta, different details |
| 5 | **LiveRamp** (RampID, ATS, Clean Room) | Default identity and data-collaboration layer; owned by Publicis since Nov 2026 |

Everything uses **synthetic data** and no network calls. Field names follow each vendor's public docs (linked at the bottom). Where a module is a **concept model** rather than a vendor's real algorithm (the RampID-style IDs, the clean-room engine), it says so in the code.

## The customer problem
A UK retailer runs prospecting on The Trade Desk and DV360, retail media on Amazon, social on Meta and TikTok, and uses CM360 to count it all. Finance doesn't trust any platform's numbers. CM360 and the DSPs disagree on impressions. TikTok reports fewer purchases than Meta for the same orders. The Amazon team says AMC "returns nothing" for the postcode report the CMO asked for. And a publisher partner has proposed "just swapping hashed emails". Each of these is a design question an SA should be able to answer in discovery.

## Architecture
```mermaid
flowchart LR
  subgraph Sell side
    PG[Publisher page<br/>Prebid.js] -->|OpenRTB 2.6<br/>eids, TCF, schain| SSP[SSP / exchange]
    ATS[Login → UID2 token<br/>or RampID envelope] --> PG
  end
  subgraph Buy side
    SSP --> TTD[The Trade Desk]
    SSP --> DV[DV360]
    SSP --> ADSP[Amazon DSP]
    TTD & DV & ADSP -->|first-price bid| SSP
    SSP -->|hb_pb bucket| GAM[Ad server decision]
  end
  GAM --> CM[CM360 ad tag<br/>+ Floodlight]
  SHOP[Checkout] -->|Floodlight sales tag<br/>ord = order ID| CM
  SHOP -->|one canonical purchase| FAN{Consent-gated<br/>fan-out}
  FAN --> META[Meta CAPI]
  FAN --> TT[TikTok Events API]
  FAN --> GADS[Google Ads EC]
  CRM[(CRM offline sales)] -->|batchinsert<br/>1 identifier, ordinal| CM
  CRM -->|hashed, partner-encoded| CR[Clean room<br/>LiveRamp / AMC / ADH]
  ADSP --> AMC[(AMC: aggregates only)]
  CR --> LIFT[Exposed vs holdout lift]
```

## Labs
| Lab | File | What it proves |
|---|---|---|
| A1 | [`openrtb.py`](src/openrtb.py) | Builds and validates an **OpenRTB 2.6** bid request: identity in `user.eids`, TCF consent, `regs.gpp`, `source.schain` checked against **sellers.json**. A toy DSP with targeting, **frequency caps**, budget pacing and **first-price bid shading**; a first-price auction; **Prebid `hb_pb` price buckets** (low / medium / high / dense), which round down |
| A2 | [`uid2.py`](src/uid2.py) | **UID2/EUID** normalisation (Gmail-only dot and `+` rules, E.164 phones) checked against the **published test vectors**; the real **v2 AES-256-GCM request envelope** (version byte, IV, timestamp, nonce, tag) and response decryption; replay and 60-second staleness rejection; opt-out test address; token refresh lifecycle |
| A3 | [`gmp.py`](src/gmp.py) | **CM360** Floodlight counter vs sales tags (`ord` as cache-buster vs order-ID de-dupe, `u` variables); **API v5 offline conversions** (`batchinsert` with exactly one identifier, `ordinal`, UTC `timestampMicros`, `encryptionInfo`, per-row errors); **DV360 API v4** line item with the **EU political ads declaration** (inherited from the advertiser), micros, flights, frequency caps; ad server vs DSP discrepancy check |
| A4 | [`amazon_ads.py`](src/amazon_ads.py) | **Amazon Ads Reporting API v3**: async create → poll with capped back-off → gzip download, 31-day limit, ACOS/ROAS, re-pulling the attribution window. **AMC in DuckDB**: path-to-conversion SQL, new-to-brand, a **100-user aggregation threshold** that suppresses detailed rows, a filtered-row summary, and the **2,000-user minimum** for rule-based audiences |
| A5 | [`tiktok.py`](src/tiktok.py) | **TikTok Events API 2.0** payload (`event_source`, pixel code, `CompletePayment`, hashed email/phone/external_id, `ttclid`, `_ttp`), batching, test event codes; a **dedup simulator** (first event kept, cross-channel copies merged, 48-hour window); **one purchase fanned out to Meta, TikTok and Google** to show the differences (event names, `+` in phone hashes, timestamp formats) behind one consent gate |
| A6 | [`cleanroom.py`](src/cleanroom.py) | Why **SHA-256 emails are re-identifiable** (dictionary attack); **partner-encoded IDs** (the RampID principle: same person, different ID per partner, translation only via the provider); a **clean room** with a query allow-list, minimum-people suppression and **Laplace noise**; **closed-loop lift** (exposed vs randomised holdout) |

## Run
From the repo root:
```bash
pip install -r labs/adtech/requirements.txt
pytest labs/adtech -q                    # 34 tests

python labs/adtech/src/openrtb.py        # bid request → DSP → auction → hb_pb
python labs/adtech/src/uid2.py           # UID2 hashes, encrypted token/generate round trip
python labs/adtech/src/gmp.py            # Floodlight URLs, CM360 batchinsert, discrepancy check
python labs/adtech/src/amazon_ads.py     # AMC path to conversion + threshold suppression
python labs/adtech/src/tiktok.py         # one purchase → Meta / TikTok / Google, dedupe
python labs/adtech/src/cleanroom.py      # re-identification, partner IDs, clean-room lift
```

### What you'll see
```text
winner uk-uid2-retarget at $3.57 CPM -> hb_pb=3.50
same request with no UID2: {'line_item': 'broad-reach'}
JaneSaoirse+Work@gmail.com     -> janesaoirse@gmail.com    -> ku4mBX7Z3qJTXWyLFB1INzkyR2WZGW4ANSJUiW21iI8=
replaying the same request body: replayed nonce
rejected: exactly one identifier is required, got ['dclid', 'gclid']
  DSP + Sponsored Products   users= 1446  conv_rate=20.33%
  DSP only                   users= 1878  conv_rate=6.98%
Postcode x device: 9 rows returned, 126 suppressed (<100 users)
phone hash differs between Meta and Google: 033134b911b1 vs a8acc3a90a7b
re-identified from 'anonymous' hashes: 5 of 5
lift: {'campaign': 'Tiny_Test_Campaign', 'suppressed': True}
```
Two findings worth discussing in an interview:
- **The AMC path table isn't proof of incrementality.** People who see both DSP and Sponsored Products ads are already better prospects (selection bias). Use a holdout, as A6 does, or AMC's own lift studies before claiming "DSP + SP triples conversion".
- **The same phone number hashes differently for Meta and Google** (Meta wants digits with the country code, Google wants E.164 with the `+`). TikTok and UID2 also want E.164. A shared "hash once, send everywhere" helper silently breaks matching for at least one platform.

## Discovery questions I ask about an adtech stack
1. Which system is the **source of truth** for impressions and conversions: the ad server (CM360), each platform, or a warehouse/MMM? Who signs off the numbers?
2. Which **identity** do you activate on: UID2/EUID, RampID, ID5, Google PAIR, platform logins? Where is consent captured, and how does it reach the bid request (TCF, GPP)?
3. Are browser and server events **de-duplicated** on the same `event_id` for every platform? What's the order ID strategy?
4. What **offline conversions** exist (stores, call centre, subscriptions), and which identifier links them back: click IDs, hashed PII, match IDs?
5. Which **clean rooms** are already contracted (AMC, ADH, LiveRamp, Snowflake), and what questions must they answer: reach, overlap, attribution, lift?
6. Is any buying **agentic** yet (Kokai's Koa, Meta/Google MCP servers)? What needs human approval?

## Production considerations
| Area | What I'd do for real |
|---|---|
| Security | UID2 key and secret, CM360 service accounts, Amazon LWA refresh tokens and TikTok access tokens all in a secrets manager; generate UID2 tokens server-side only; least-privilege scopes |
| Privacy | One consent decision fans out to every platform; minimum identifiers per destination; never treat hashed email as anonymous; DPIA for clean-room use cases; EUID instead of UID2 in Europe |
| Data quality | Shared normalisation library with per-platform rules and golden test vectors (as in A2 and A5); order ID as `event_id` / `ordinal` everywhere |
| Scale | Queue conversions; batch to each API's limit; per-row error handling (CM360 partial failures); exponential back-off on async reports |
| Measurement | Ad server vs DSP reconciliation with an agreed tolerance; incrementality (holdouts, geo tests, MMM) over platform attribution |
| Operations | Alert on match-rate drops, rising dedupe ratios, AMC queries returning empty, API version sunsets (DV360 v3 sunset Oct 2025, CM360 v4 Feb 2026) |

## Top 10 Solutions Architect questions: Adtech

### Adtech for Solutions Architects
1. **How does a programmatic impression get bought, end to end?** The page loads Prebid, which sends bid requests to SSPs; each SSP sends an OpenRTB request (with device, consent, identity and supply chain) to DSPs such as The Trade Desk, DV360 or Amazon DSP. DSPs bid in under ~300 ms, Prebid passes the winning price to the ad server as a price-bucket key-value, the ad server compares it with direct deals, and the winner's creative renders. The ad server and DSPs then each count the impression, which is why their numbers never match exactly.
2. **Why did the industry move to first-price auctions, and what is bid shading?** Header bidding sends the best bid from each exchange into the ad server at once, so second-price auctions were understating demand and were open to manipulation. With first price you pay what you bid, so DSPs "shade": they bid below their true value but above the floor, based on what has won before.
3. **What is UID2, and how is it different from a hashed email?** UID2 is an open-source ID built from a normalised, hashed email or phone, then salted and encrypted by UID2 operators into tokens that rotate and can be decrypted only by authorised participants. Users can opt out globally. A raw hashed email is a stable value anyone with the email can recreate; UID2 adds governance, rotation and opt-out. EUID is the European version.
4. **How is RampID different from UID2?** RampID is LiveRamp's proprietary, partner-encoded identifier from its identity graph: each partner gets a different encoding of the same person, and translation happens only through LiveRamp. UID2 is an open standard with one shared ID space. Many publishers support both, plus ID5 and others, in Prebid's user ID module.
5. **CM360 and the DSP disagree on impressions by 8%. What do you check?** Whether a gap under about 10% is normal (different counting points, invalid-traffic filtering, time zones, latency). Then check tag implementation and trafficking (wrong placement, duplicate tags), creative load failures, ad blocking, and whether both report in the same time zone and date range. Agree which system is billed on.
6. **What does Floodlight's `ord` parameter do?** On counter tags it's a random number that busts caches so every hit counts. On sales (transactions) tags it carries the order ID, so a reloaded confirmation page is de-duplicated. Getting this wrong double-counts revenue.
7. **What is Amazon Marketing Cloud and what can't it do?** A clean room on AWS Clean Rooms where advertisers run SQL over pseudonymous Amazon ad events (DSP, Sponsored Ads) and conversions, plus their own uploaded data, and get only aggregated results back. Rows under the aggregation threshold are suppressed, so detailed cuts (postcode × device) come back empty. You can build audiences from it (minimum sizes apply), but you can't export user-level data.
8. **Why send TikTok and Meta events server-side if the pixel works?** Browsers, ad blockers and consent tools lose a share of pixel events, and offline or CRM conversions never reach the browser. Server events recover signal and add matching data (hashed email, phone, external ID, click ID). Send both with the same `event_id` so the platform de-duplicates them.
9. **What is a clean room, and when do you recommend one?** A controlled environment where two or more parties join data on pseudonymous keys and get back only approved aggregates (minimum counts, query allow-lists, sometimes differential-privacy noise). Recommend one for retail media measurement, audience overlap, reach and frequency, and closed-loop attribution, when sharing raw customer files isn't acceptable. Don't recommend one where a simple aggregated report would do.
10. **How do you prove a campaign was incremental?** A randomised holdout or ghost-ad test, a geo experiment, or MMM, rather than platform attribution, which credits ads with conversions that would have happened anyway. Compare conversion rates between exposed and holdout groups (A6), report confidence intervals, and use clean rooms when the outcome data sits with another party.

## References
- OpenRTB 2.6 and sellers.json / SupplyChain object: IAB Tech Lab, [iabtechlab.com/standards](https://iabtechlab.com/standards/)
- Prebid.js price granularity: [docs.prebid.org](https://docs.prebid.org/dev-docs/publisher-api-reference/setConfig.html#setConfig-Price-Granularity)
- UID2 normalisation, encryption and endpoints: [unifiedid.com/docs](https://unifiedid.com/docs/getting-started/gs-normalization-encoding)
- CM360 API v5 conversions: [developers.google.com/doubleclick-advertisers/guides/conversions_upload](https://developers.google.com/doubleclick-advertisers/guides/conversions_upload)
- DV360 API v4 and the EU political ads declaration: [developers.google.com/display-video/api](https://developers.google.com/display-video/api/reference/rest/v4/advertisers.lineItems)
- Amazon Ads reporting v3 and AMC: [advertising.amazon.com/API/docs](https://advertising.amazon.com/API/docs/en-us/guides/reporting/v3/overview)
- TikTok Events API and deduplication: [ads.tiktok.com/help/article/event-deduplication](https://ads.tiktok.com/help/article/event-deduplication)
- Ads Data Hub privacy checks: [developers.google.com/ads-data-hub/guides/privacy-checks](https://developers.google.com/ads-data-hub/guides/privacy-checks)
- AWS Clean Rooms aggregation thresholds: [docs.aws.amazon.com/clean-rooms](https://docs.aws.amazon.com/clean-rooms/latest/userguide/custom-min-agg-thresholds.html)
