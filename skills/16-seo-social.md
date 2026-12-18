# 16 · Also used: SEO & Social Listening

**CV line:** SEO (Semrush, Ahrefs, Screaming Frog); social listening (Sprinklr, Brandwatch, Meltwater)

## How a Solutions Architect talks about this category
- **Technical SEO meets architecture:** rendering (SSR vs CSR), Core Web Vitals, structured data, internationalisation (hreflang), headless CMS migrations (the redirect map).
- **AI search visibility (GEO/AEO):** how brands appear in AI assistants' answers; the same tools now track this (Semrush AI toolkit, Ahrefs Brand Radar).
- **Social listening as a data source:** sentiment and conversation data feeding CDPs, service, crisis comms and product insight.

## Category lab: "Headless migration SEO safety net"
1. Crawl a public site (or your demo site) with **Screaming Frog** (free up to 500 URLs): status codes, canonicals, hreflang, structured data, JS rendering comparison.
2. Build a **redirect map** for a simulated CMS migration (old → new URLs) and test it with a crawl.
3. Pull keyword/backlink snapshots with **Semrush/Ahrefs free tools** (Ahrefs Webmaster Tools is free for owned sites).
4. Add `schema.org` Product JSON-LD to the demo store and validate it with Google's Rich Results Test.
- **GitHub demo:** `demos/seo-migration-safety-net/`: checklist, redirect test script, crawl screenshots.

---

## Semrush
**Top 10 Q&A**
1. **What is Semrush?** An online visibility suite (SEO, PPC research, content, competitive intel, social, AI search tracking). **Adobe completed its acquisition of Semrush on 28 April 2026**, and it now sits in Adobe CX Enterprise's brand visibility pillar.
2. **Key SEO tools?** Keyword Magic Tool, Position Tracking, Site Audit, Backlink Analytics, Organic Research.
3. **Authority Score?** Semrush's domain strength metric.
4. **Site Audit?** Crawls for technical issues (errors, warnings, notices).
5. **Competitive research?** Traffic Analytics, keyword gap, backlink gap.
6. **PPC features?** Advertising research, PLA research, keyword CPC data.
7. **AI visibility?** Tracking brand mentions and visibility in AI assistants (AI SEO toolkit).
8. **API?** Paid API units for programmatic data; there's an official Semrush MCP server.
9. **Who uses it?** In-house SEO/content teams and agencies.
10. **Semrush vs Ahrefs?** Semrush is the broader marketing suite, now Adobe-owned and integrating with CX Enterprise. Ahrefs is independent and renowned for its backlink index and simplicity.

## Ahrefs
**Top 10 Q&A**
1. **What is Ahrefs?** An SEO toolset known for its backlink index and crawler.
2. **Core tools?** Site Explorer, Keywords Explorer, Site Audit, Rank Tracker, Content Explorer.
3. **Domain Rating (DR) vs URL Rating (UR)?** Backlink-based strength at domain vs page level.
4. **Ahrefs Webmaster Tools?** Free audit and backlink data for verified owned sites.
5. **Keyword difficulty?** Estimated by referring domains of top-ranking pages.
6. **Content gap?** Keywords competitors rank for that you don't.
7. **Brand Radar?** Tracks brand mentions, including AI search visibility.
8. **API/MCP?** API (units) and an MCP server for AI clients.
9. **Typical analyses?** Link building prospects, lost links, top pages.
10. **Pricing model?** Tiered subscriptions with credit/usage limits.

## Screaming Frog SEO Spider
**Top 10 Q&A**
1. **What is it?** A desktop website crawler for technical SEO audits.
2. **Free vs paid?** Free crawls up to 500 URLs. The licence unlocks unlimited crawling, JS rendering configuration, scheduling and integrations.
3. **JavaScript rendering?** Chromium rendering to audit client-side rendered sites.
4. **Key outputs?** Response codes, redirects, page titles, meta, canonicals, hreflang, directives, duplicate content.
5. **Custom extraction?** XPath/CSS/regex to scrape elements (e.g. dataLayer values, schema).
6. **Integrations?** GA4, Search Console, PageSpeed Insights APIs.
7. **List mode?** Crawl a supplied URL list, ideal for redirect map testing.
8. **Crawl comparison?** Compare crawls to see changes post-migration.
9. **Log File Analyser?** Separate tool for bot crawl behaviour.
10. **Tagging use?** Custom search/extraction to audit tag presence across all pages.

## Sprinklr
**Top 10 Q&A**
1. **What is Sprinklr?** A unified customer experience management (Unified-CXM) platform: service, insights (listening), marketing, social.
2. **Listening coverage?** Social, news, blogs, forums, reviews.
3. **AI?** NLP for sentiment, themes, intent; AI agents for service.
4. **Social publishing?** Governance, approvals, scheduling at enterprise scale.
5. **Care use case?** Routing social messages into service queues with SLAs.
6. **Who uses it?** Large global enterprises.
7. **Integration?** CRM (Salesforce, Dynamics), CDPs, ticketing.
8. **Strength?** Breadth and governance across many channels and brands.
9. **Weakness?** Complexity and cost.
10. **Competitors?** Brandwatch, Emplifi, Hootsuite (Talkwalker), Salesforce Social Studio (retired).

## Brandwatch
**Top 10 Q&A**
1. **What is Brandwatch?** A consumer intelligence and social media management platform (part of Cision).
2. **Consumer Research?** Historical and real-time listening with query-building (Boolean).
3. **Iris AI?** AI-driven insights and summaries.
4. **Social media management?** Publishing, engagement, advertising (formerly Falcon.io).
5. **Image analysis?** Logo detection in images.
6. **Query writing?** Boolean operators, proximity, exclusions to reduce noise.
7. **Use cases?** Brand health, campaign measurement, crisis detection, trend spotting.
8. **API?** Data export to BI/warehouse.
9. **Ownership?** Part of Cision since 2021.
10. **vs Meltwater?** Brandwatch leads on deep social analytics. Meltwater leads on media monitoring + PR.

## Meltwater
**Top 10 Q&A**
1. **What is Meltwater?** A media intelligence platform: news/media monitoring, social listening, PR, influencer marketing.
2. **Core use?** PR and comms teams tracking coverage and share of voice.
3. **Social listening?** Social and online conversations with sentiment.
4. **Influencer marketing?** Discovery and campaign management (Klear acquisition).
5. **Media relations?** Journalist database and outreach.
6. **Reporting?** Dashboards and newsletters for stakeholders.
7. **AI?** Summaries, alerts and assistant features.
8. **API/data feeds?** Export to BI tools.
9. **Who uses it?** Corporate comms, PR agencies, marketing.
10. **SA angle?** Earned-media and sentiment data as an input to CX dashboards and the CDP.
