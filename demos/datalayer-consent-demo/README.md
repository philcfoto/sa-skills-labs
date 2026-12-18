# Data Layer + Consent Mode v2 demo

A single-file demo storefront (fictional brand "Northwind Outfitters") showing what a Solutions Architect should get right before any tag fires.

**Run:** open `index.html` in a browser, or serve it locally with `python -m http.server`. To connect a real GTM web container, add `?gtm=GTM-XXXXXXX` to the URL.

## What it demonstrates
| Concept | Where to look |
|---|---|
| Consent Mode v2 **defaults before tags** (`ad_storage`, `analytics_storage`, `ad_user_data`, `ad_personalization` = denied) | First `<script>` in `<head>` |
| `ads_data_redaction` + `url_passthrough` | Same block |
| Consent **update** from a banner (Accept all / Analytics only / Reject) | Banner → `gtag('consent','update',…)` |
| GA4 e-commerce events: `view_item_list`, `view_item`, `add_to_cart`, `begin_checkout`, `purchase` | Inspector → dataLayer pushes |
| Clearing `ecommerce` (`{ecommerce:null}`) before each push | Inspector |
| `transaction_id` for purchase dedupe (GA4 / Google Ads) | purchase push |
| Shared **`event_id`** across browser + server (Meta CAPI dedupe) | Inspector → Server event tab |
| SHA-256 hashing of normalised email, **only exposed when `ad_user_data` is granted** | Log in (demo) → `login` push |

## Extend it (lab steps)
1. Create a GTM web container: GA4 Configuration (Google tag) + GA4 Event tags using the dataLayer variables; built-in consent checks.
2. Add a **server-side GTM** container on Cloud Run; route GA4 through it and add the Meta CAPI tag using `event_id`.
3. Turn on GA4 → BigQuery export and query the funnel.
4. Add Microsoft UET with consent and a Meta Pixel with matching `eventID`.
5. Record a 2-minute walkthrough: reject → browse → accept → purchase, and show what changes.

![screenshot](screenshot.png)
