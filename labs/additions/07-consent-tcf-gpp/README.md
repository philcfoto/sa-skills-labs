# Lab 07 · Consent: IAB TCF 2.2, GPP and Google Consent Mode v2 (skill 11)

> Shows what a CMP (OneTrust, Didomi, Usercentrics, Cookiebot) actually produces and how tags consume it: TC strings encoded bit by bit, GPP headers decoded, `__tcfapi` events, and the mapping to Consent Mode v2.

## The customer problem
The brand's CMP says "consent collected", but ads and analytics tags still fire before the user chooses, or don't fire after they accept. Nobody can read the TC string to debug it, and US state privacy signals (GPP, GPC) are ignored.

## Architecture
```mermaid
sequenceDiagram
  participant Page
  participant gtag as gtag / GTM
  participant CMP as CMP (__tcfapi / __gpp)
  participant Vendor
  Page->>gtag: consent default (all denied, wait_for_update)
  Page->>CMP: load; queued __tcfapi calls replayed
  CMP-->>Vendor: addEventListener → cmpuishown
  Note over CMP: user saves → TC string (+ GPP string)
  CMP-->>gtag: consent update (mapped from purposes 1, 3, 4, 7)
  CMP-->>Vendor: useractioncomplete + TC data
  Vendor->>Vendor: hasConsent(vendorId, purposeId)?
```

## What this proves
- **TCF 2.2 TC string:** encode and decode the core segment (36-bit deciseconds, 6-bit letters, purpose and vendor bitfields, range-encoded vendor sections)
- **GPP:** header decoding with **Fibonacci-coded** section IDs, verified against IAB's reference headers (`DBABMA`, `DBACNY`); routing of `tcfeuv2` / `uspv1` sections; US Privacy opt-out
- **`__tcfapi` stub:** `ping`, `getTCData`, `addEventListener` lifecycle, queued-call replay
- **Consent Mode v2 mapping** (`ad_storage`, `ad_user_data`, `ad_personalization`, `analytics_storage`) plus **Global Privacy Control**
- Pairs with [`demos/datalayer-consent-demo`](../../../demos/datalayer-consent-demo)

## Run it
```bash
cd labs/additions/07-consent-tcf-gpp && npm test     # 6 tests, no dependencies
node -e 'import("./src/tcString.js").then(m=>console.log(m.decodeTCString(process.argv[1])))' "<paste a TC string from your site's euconsent-v2 cookie>"
```

## Production considerations
| Area | What I'd do for real |
|---|---|
| CMP choice | Google-certified CMP for EEA/UK ads; GPP support for US states |
| Tagging | Consent defaults set before GTM loads; tags gated on consent checks; server-side forwarding respects the same signals |
| QA | Playwright test (lab 06 pattern) asserting no ad requests before consent |
| Governance | Log consent records with version, timestamp and policy version |

## Interview talking points
- "The TC string is a bitfield: purposes, vendors and legal bases. I can decode it to show exactly why a vendor isn't firing."
- "Consent Mode v2 needs `ad_user_data` and `ad_personalization`, not just `ad_storage`; missing them breaks remarketing and conversion modelling in the EEA."
