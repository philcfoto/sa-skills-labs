# Lab 11 · Edge experimentation on Cloudflare Workers, Vercel and Netlify (skill 16)

> Shows one platform-neutral edge function (A/B bucketing, geo personalisation, bot filtering, consent-aware cookies) deployed three ways with thin adapters.

## The customer problem
Client-side A/B tests flicker and hurt Core Web Vitals. The brand wants server-side assignment without rebuilding its stack, and needs it to respect consent and keep synthetic monitors on a stable baseline.

## Architecture
```mermaid
flowchart LR
  U[Visitor] --> E{Edge function}
  E -->|bot / monitor| C[control]
  E -->|cookie or SHA-256 bucket| V[variant]
  E -->|consent_analytics=granted| CK[Set-Cookie vid + assignment]
  E -->|country header| G[x-geo-banner]
  V --> O[Origin: /variants/urgency/]
  subgraph Adapters
    CF[Cloudflare Worker<br/>request.cf.country]
    VC[Vercel middleware<br/>x-middleware-rewrite]
    NF[Netlify Edge<br/>context.rewrite]
  end
```

## What this proves
- **Edge runtimes:** only Web-standard APIs (Request/Response/URL/crypto.subtle), so the same core runs on Workers, Vercel Edge, Netlify (Deno) and Node
- Deterministic, sticky **hash bucketing** (≈50/50 checked over 2,000 visitors) with no storage
- **Consent-aware:** no cookies without analytics consent
- **Bots and synthetic monitors** always get control
- **Preview deployments:** `?variant=` override for stakeholder QA
- A real bug the tests caught: HTTP header values must be ByteStrings, so the `€` banner is URI-encoded

## Run it
```bash
cd labs/additions/11-edge-experimentation && npm test        # 9 tests
npx wrangler dev                                              # Cloudflare (set ORIGIN in wrangler.toml)
# Vercel: copy src/vercel-middleware.js to middleware.js, deploy public/ → each PR gets a preview URL
# Netlify: copy src/netlify-edge.js to netlify/edge-functions/experiment.js, `netlify deploy`
```

## Production considerations
| Area | What I'd do for real |
|---|---|
| Caching | `Vary: Cookie` or cache keys that include the variant; avoid caching Set-Cookie responses |
| Analytics | Push the assignment into the data layer so GA4/Contentsquare can split by variant |
| Limits | CPU-time caps and no full Node APIs on some runtimes; keep logic small |
| Cost | Per-request pricing; budget alerts |

## Interview talking points
- "Edge assignment removes flicker and keeps tests out of the critical rendering path."
- "Synthetic monitors are pinned to control so availability alerts don't depend on experiment traffic."
