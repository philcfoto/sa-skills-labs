# Lab 02 · GraphQL storefront with calculated query cost (skill 2)

> Shows how headless commerce and CMS APIs (Shopify, Contentful, AEM, Optimizely Graph) use GraphQL, and how they protect themselves with query-cost rate limiting.

## The customer problem
A headless storefront needs product, variant and collection data in one round trip, on mobile networks. REST means over-fetching or chains of calls. GraphQL fixes that but makes rate limiting harder, because one query can be very cheap or very expensive.

## Architecture
```mermaid
flowchart LR
  FE[Next.js storefront] -->|POST /graphql + X-Client-Id| P[parse → validate]
  P --> C[cost calculator<br/>first × child cost]
  C -->|> 1000| R1[MAX_COST_EXCEEDED]
  C --> B[leaky bucket<br/>1000 pts, +50/s]
  B -->|empty| R2[429 THROTTLED]
  B --> E[execute resolvers] --> X[data + extensions.cost]
```

## What this proves
- SDL schema: connections, `pageInfo`/cursors, input types, mutation payloads with `userErrors` (the Shopify pattern)
- Query vs mutation; over/under-fetching demonstrated in tests
- **Calculated cost** (connections multiply by `first`) and a **leaky-bucket throttle** returned in `extensions.cost`, the same model as Shopify's Admin/Storefront APIs
- Introspection disabled in production mode

## Run it
```bash
cd labs/additions/02-graphql-commerce
npm test                                    # tsc + 8 tests
npm start                                   # http://localhost:4000/graphql
curl -s localhost:4000/graphql -H 'content-type: application/json' \
  -d '{"query":"{ collection(handle:\"outerwear\") { products(first:2) { nodes { title variants(first:1){ nodes { price { amount } } } } } } }"}' | jq
```

## Production considerations
| Area | What I'd do for real |
|---|---|
| Security | Persisted queries / allowlist; depth limits; auth per client |
| Scale | DataLoader batching to avoid N+1; CDN caching of public queries |
| Operations | Log query cost per client; alert on clients hitting throttle |

## Interview talking points
- "Shopify charges by calculated cost, not request count, so I design queries with small `first` values and paginate."
- "Mutations return `userErrors` with HTTP 200, so integrations must check the payload, not just the status code."
