# 07 · Commerce

**CV line:** Adobe Commerce (Magento), Shopify, BigCommerce, WooCommerce, Salesforce Commerce Cloud, HCL Commerce

## How a Solutions Architect talks about this category
- **Monolith vs headless vs composable (MACH):** Microservices, API-first, Cloud-native SaaS, Headless.
- **The integration map:** PIM, ERP, OMS, payments/PSP, tax, search/merch, CDP/ESP, analytics/tags, reviews, loyalty.
- **Checkout as the money path:** performance, payment page security (PCI DSS 4.0 6.4.3 / 11.6.1; your RapidSpike/CartShark experience), synthetic monitoring at peak.
- **Agentic commerce:** AI shopping agents buying on users' behalf. Shopify's Storefront/UCP MCP servers and checkout protocols are the new SA topic for 2026.

| Platform | Free hands-on route | Priority |
|---|---|---|
| Shopify | **Free Partner dev stores** | ★★★ |
| WooCommerce | Local Docker (with the WordPress lab) | ★★★ |
| Adobe Commerce / Magento Open Source | Magento Open Source in Docker (e.g. Mark Shust's docker-magento) | ★★ |
| BigCommerce | Sandbox/dev store via partner/trial | ★★ |
| Salesforce Commerce Cloud (B2C) | Trailhead + public SFRA/PWA Kit repos; B2C Commerce MCP / CLI on GitHub | ★★ |
| HCL Commerce | Docs only | ★ |

## Category lab (flagship): "Headless checkout journey + webhooks + monitoring"
1. **Shopify dev store:** seed products; build a tiny headless storefront with the **Storefront API (GraphQL)** in Next.js; cart → checkout URL.
2. **Webhooks:** subscribe to `orders/create` and `checkouts/update` → a small endpoint that forwards events to Segment / Klaviyo / Attentive-style messaging (abandoned checkout).
3. **Monitoring:** a Playwright synthetic test of the journey (home → PDP → add to cart → checkout) on a schedule (GitHub Actions cron), posting timings as Datadog custom metrics (reuse your Datadog skills) and failures to Slack.
4. **Agentic angle:** connect Shopify's **Dev MCP** server to Claude/Cursor to query docs and generate the GraphQL, and document what the Storefront MCP enables for AI shopping agents.
- **GitHub demo:** `demos/headless-commerce-journey/`: the single strongest e-commerce SA portfolio piece (commerce + data + monitoring + AI).

---

## Adobe Commerce (Magento)
**Refresh:** Magento Open Source vs Adobe Commerce (cloud/on-prem), modules/themes, EAV data model, indexers, MSI (inventory), B2B module, REST/GraphQL APIs, PWA Studio vs **Edge Delivery Services storefront** (newer drop-in components), App Builder (out-of-process extensibility), API Mesh, Live Search/Product Recs (Adobe Sensei/AI), AEP connector.
**Lab:** Magento Open Source in Docker with sample data; query products via GraphQL; create a webhook-style observer (or use the Adobe I/O Events concept doc).
**GitHub demo:** `magento-docker-graphql-demo`.

**Top 10 Q&A**
1. **Open Source vs Adobe Commerce?** Open Source is free and self-hosted. Adobe Commerce adds B2B, page builder, staging, cloud hosting, Live Search, support and SLAs.
2. **What is EAV?** Entity-Attribute-Value storage for flexible product attributes; powerful but complex to query.
3. **Why do indexers matter?** They precompute data (prices, catalogue, search) for performance; stale indexes mean wrong storefront data.
4. **Headless options?** GraphQL API with PWA Studio, EDS storefront drop-ins, or a custom React/Next.js front end.
5. **What is App Builder?** Adobe's serverless extensibility (I/O Runtime, Events), so customisations live outside core and upgrades are easier.
6. **API Mesh?** Combines multiple APIs (Commerce + third-party) into one GraphQL endpoint.
7. **B2B features?** Company accounts, shared catalogues, negotiable quotes, requisition lists, purchase orders.
8. **Common performance issues?** Heavy extensions, uncached pages (Varnish/Fastly misconfig), large catalogues without tuning.
9. **Integration with AEP?** Commerce events (storefront + back-office) are sent to AEP via the data connection for RTCDP/AJO use cases.
10. **Upgrade pain?** Extension compatibility and customisations in core; out-of-process extensibility reduces this.

## Shopify
**Refresh:** Shopify vs Shopify Plus; Admin GraphQL API (REST is legacy), **Storefront API**, Hydrogen/Oxygen (headless React), themes/Liquid, apps and app extensions, **Checkout Extensibility** (checkout.liquid retired), Shopify Functions, Flow, webhooks, Customer Events / Web Pixels API (consent-aware tracking), Shopify Markets, B2B; MCP servers (Dev, Storefront, Customer Account, UCP/checkout).
**Lab:** The flagship lab above.
**GitHub demo:** `headless-commerce-journey`.

**Top 10 Q&A**
1. **Shopify vs Shopify Plus?** Plus adds higher API limits, checkout customisation, B2B, expansion stores, Launchpad and dedicated support.
2. **Admin API vs Storefront API?** Admin manages store data (private, authenticated). Storefront powers customer-facing headless experiences with public access tokens.
3. **What is Hydrogen?** Shopify's React-based headless framework, hosted on Oxygen.
4. **Checkout Extensibility?** Upgrade-safe checkout customisation via UI extensions, Functions and Pixels, replacing checkout.liquid.
5. **Shopify Functions?** Server-side custom logic (discounts, delivery/payment customisations) running in Shopify's infrastructure (Wasm).
6. **How do you track events properly?** Customer Events / Web Pixels API with consent awareness, plus server-side via webhooks/CAPI apps.
7. **Webhooks reliability?** Verify HMAC, respond fast, handle retries and idempotency, and reconcile with API polls.
8. **API rate limits?** GraphQL uses calculated query cost with a leaky bucket.
9. **What are Shopify's MCP servers?** Official servers for dev docs, storefront shopping agents, customer accounts and agentic checkout.
10. **When does Shopify not fit?** Very complex B2B pricing/ERP logic, heavy product configurators, or strict data-residency needs (assess carefully).

## BigCommerce
**Refresh:** Open SaaS positioning, REST + GraphQL Storefront API, Stencil themes, headless (Catalyst, its Next.js storefront), multi-storefront, B2B Edition, webhooks, Payments API, app marketplace; company renamed itself **Commerce** (with BigCommerce as a brand) in 2025 alongside Feedonomics and Makeswift; verify current naming.
**Lab:** Sandbox store; deploy the **Catalyst** Next.js storefront from GitHub; register a webhook.
**GitHub demo:** `bigcommerce-catalyst-notes.md` + screenshots.

**Top 10 Q&A**
1. **BigCommerce positioning?** "Open SaaS": SaaS reliability with API flexibility for headless and composable builds.
2. **What is Catalyst?** BigCommerce's open-source Next.js reference storefront for headless.
3. **Multi-storefront?** Multiple storefronts (brands/regions) from one backend.
4. **B2B Edition?** Company accounts, quotes, buyer portal, price lists.
5. **APIs?** REST Management APIs and a GraphQL Storefront API, with webhooks.
6. **Feedonomics?** BigCommerce-owned feed management for marketplaces and ads channels.
7. **Rate limits?** Plan-based request quotas on the REST APIs.
8. **Checkout options?** Optimised one-page checkout, Checkout SDK customisation.
9. **Who chooses BigCommerce?** Mid-market brands wanting SaaS without Shopify's opinionated limits, or B2B+B2C.
10. **vs Adobe Commerce?** Lower TCO and no hosting/upgrades, but less deep customisation.

## WooCommerce
**Refresh:** WordPress plugin; products, orders (HPOS: High-Performance Order Storage), REST API (`/wp-json/wc/v3`), Store API (headless cart/checkout), Blocks checkout, webhooks, extensions (payments, subscriptions), hosting/performance.
**Lab:** Add WooCommerce to the WordPress Docker lab; create products via REST API with consumer key/secret; configure an `order.created` webhook.
**GitHub demo:** Extend `wordpress-headless-docker`.

**Top 10 Q&A**
1. **What is WooCommerce?** An open-source e-commerce plugin for WordPress, very widely used by SMBs.
2. **REST API authentication?** Consumer key/secret (HTTPS basic auth), or OAuth 1.0a over HTTP.
3. **What is HPOS?** High-Performance Order Storage: dedicated order tables replacing post meta for scalability.
4. **Store API?** Unauthenticated API for cart/checkout used by blocks and headless.
5. **Webhooks?** Events like `order.created` with signature verification.
6. **Scaling concerns?** Database load, caching (cart/checkout can't be page-cached), hosting choice.
7. **Payments?** WooPayments, Stripe, PayPal, and many gateways via extensions.
8. **Subscriptions?** WooCommerce Subscriptions extension for recurring billing.
9. **Security?** Patch plugins, PCI scope minimised by hosted payment fields.
10. **When to recommend?** Content-led brands already on WordPress with modest complexity.

## Salesforce Commerce Cloud (B2C Commerce)
**Refresh:** Business Manager, sites/cartridges, **SFRA** (Storefront Reference Architecture), **PWA Kit / Composable Storefront** (React, Managed Runtime), **SCAPI** (Salesforce Commerce API: Shopper + Admin APIs), OCAPI (legacy), Einstein recommendations, Agentforce commerce agents, Data 360 integration; B2B Commerce on core platform; official B2C DX MCP server.
**Lab:** Trailhead B2C Commerce Developer modules; explore the open-source PWA Kit repo and SCAPI shopper API docs; diagram SFRA vs PWA Kit.
**GitHub demo:** `sfcc-sfra-vs-composable.md`.

**Top 10 Q&A**
1. **SFRA vs PWA Kit?** SFRA is server-rendered cartridge-based. PWA Kit (Composable Storefront) is React headless on Managed Runtime using SCAPI.
2. **SCAPI vs OCAPI?** SCAPI is the modern, performant API family (Shopper/Admin). OCAPI is legacy.
3. **What are cartridges?** Code packages layered in a cartridge path for customisation and integrations.
4. **Business Manager?** The admin tool for merchandising, promotions, content and site configuration.
5. **Einstein in commerce?** Product recommendations, predictive sort and search dictionaries.
6. **B2C vs B2B Commerce?** B2C is the former Demandware multi-tenant platform. B2B runs on the core Salesforce platform (Lightning).
7. **Pricing model?** GMV-based (percentage of revenue) for B2C.
8. **Data 360 integration?** Commerce events and orders into Data 360 for unified profiles and activation.
9. **What's agentic in commerce?** Agentforce shopper and merchant agents, MCP tooling for developers.
10. **Typical challenges?** Cartridge sprawl, quotas, slow release processes, and migrating SFRA to headless.

## HCL Commerce (legacy IBM WebSphere Commerce)
**Refresh:** Formerly IBM WebSphere Commerce (sold to HCL 2019, renamed HCL Commerce under HCLSoftware; check the current product naming); B2B/B2C, Elasticsearch-based search, React store (headless "Ruby/Emerald" reference stores), Docker/Kubernetes deployment, Marketing/Management Center.
**Lab:** Doc-based; write a migration-assessment template (HCL → composable stack).
**GitHub demo:** `docs/legacy-migrations.md` entry.

**Top 10 Q&A**
1. **Heritage?** IBM WebSphere Commerce, transferred to HCL in 2019.
2. **Strengths?** Complex B2B (contracts, entitlements), large enterprise catalogues, on-prem/private cloud options.
3. **Architecture today?** Containerised microservices on Kubernetes with headless React reference stores.
4. **Search?** Elasticsearch-based with Natural Language Processing and merchandising rules.
5. **Management Center?** Business tooling for catalogue, marketing and promotions.
6. **Who still runs it?** Large retailers, manufacturers and distributors with long IBM histories.
7. **Upgrade pain?** Version jumps (7/8 → 9) involve significant re-platforming.
8. **APIs?** REST APIs for headless storefronts and integrations.
9. **Migration drivers?** TCO, talent scarcity, SaaS agility, composable ambitions.
10. **Your angle?** Your IBM background lends credibility for advising on HCL Commerce estates and their migration.
