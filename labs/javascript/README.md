# JavaScript Lab: browser and Node skills for martech integrations

Five modules with **no dependencies**, which run in modern browsers and Node 18+. Seven tests run with Node's built-in test runner.

| Lab | File | What it proves |
|---|---|---|
| J1 | [`datalayer.js`](src/datalayer.js) | GA4 e-commerce event builders + a validator for the classic bugs (missing currency, value ≠ items, no `transaction_id`, non-GA4 item keys, floating-point totals) |
| J2 | [`apiClient.js`](src/apiClient.js) | `fetch` client: timeouts (`AbortSignal.timeout`), retries + `Retry-After`, async-generator cursor pagination, idempotency keys |
| J3 | [`hashing.js`](src/hashing.js) | Web Crypto SHA-256 + normalisation for Enhanced Conversions `user_data`; gives the same hashes as the Python lab |
| J4 | [`webhookServer.js`](src/webhookServer.js) | `node:http` receiver: HMAC over the raw body, `timingSafeEqual`, replay window, dedupe, ack-then-process |
| J5 | [`spaTracking.js`](src/spaTracking.js) | Virtual `page_view` for single-page apps by patching `history.pushState`/`replaceState` + `popstate`, the same job as GTM's History Change trigger |

## Run
```bash
cd labs/javascript
npm test                     # 7 tests, nothing to install
npm run webhooks             # receiver on :8091
# with the mock API running (see labs/python/README.md):
npm run client
```

## Use in the browser
```html
<script type="module">
  import { push, toItem } from './src/datalayer.js';
  window.dataLayer = window.dataLayer || [];
  push('add_to_cart', { items: [toItem({ id: 'SKU-1', name: 'Trail Boot', price: 89 })] });
</script>
```
For the full consent-aware version, see `demos/datalayer-consent-demo`.
