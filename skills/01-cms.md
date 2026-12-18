# 01 · CMS (Content Management)

**CV line:** Optimizely, Adobe Experience Manager, Contentful, Sitecore, WordPress, Drupal, Joomla, Storyblok

## How a Solutions Architect talks about this category
Every CMS conversation comes down to four decisions. You can open discovery with them:
1. **Coupled vs headless vs hybrid**: who renders the page, the CMS or a front-end framework (Next.js etc.)?
2. **Content model**: structured, reusable content types, or page-centric authoring?
3. **Personalisation and experimentation hooks**: where audiences and variants live (inside the CMS, or in a CDP or testing tool).
4. **Operating model**: SaaS and versionless, or self-hosted with upgrade cycles; who owns the hosting, CDN and preview environments.

| Vendor | Model | Free lab access | Hands-on priority |
|---|---|---|---|
| Contentful | Headless SaaS | Free plan | ★★★ |
| Storyblok | Headless + visual editor | Free plan | ★★★ |
| WordPress | Coupled / headless via REST & WPGraphQL | Local Docker | ★★★ |
| Drupal | Coupled / headless (JSON:API) | Local Docker / DDEV | ★★ |
| AEM | Enterprise hybrid (Sites, Edge Delivery Services, headless GraphQL) | No free tier; use public docs + Edge Delivery boilerplate on GitHub | ★★ |
| Optimizely CMS (SaaS / PaaS) | Hybrid DXP; Content Graph | Developer trial / Foundation templates on GitHub | ★★ |
| Sitecore (**SitecoreAI**, formerly XM Cloud) | Headless SaaS, Next.js (JSS / Content SDK) | Partner/dev access; public starter kits | ★★ |
| Joomla | Coupled PHP | Local Docker | ★ (legacy) |

> **2026 status:** Sitecore XM Cloud was renamed **SitecoreAI** on 10 Nov 2025, with no migration for existing customers. Adobe Experience Cloud was renamed **Adobe CX Enterprise** (Summit, April 2026). See `../VENDOR-STATUS.md`.

## Category lab: "One content model, three CMSs"
Build one **Product Story** content type (title, hero image, rich text, CTA, audience tag, related products) in **Contentful, Storyblok and headless WordPress**. Then render all three from a single **Next.js** front end that switches source with an environment variable.
- **Shows:** content modelling, headless delivery APIs, preview/draft, webhooks to rebuild, vendor-neutral architecture.
- **GitHub demo:** `demos/headless-cms-bakeoff/`, with a README comparison table (API style, rate limits, preview, localisation, webhooks), screenshots and an architecture diagram.

---

## Optimizely CMS (Optimizely One)
**Refresh:** CMS 12 (PaaS, .NET) vs SaaS CMS; **Content Graph** (GraphQL delivery); Visual Builder; how it ties into Optimizely Web/Feature Experimentation, Data Platform (ODP) and the agent platform (previously Opal, renamed Oct 2026).
**Lab:** Clone an Optimizely SaaS CMS + Next.js starter, model a page type and query it through Content Graph.
**GitHub demo:** `optimizely-graph-query-demo`: GraphQL queries, a typed client and a screenshot of a rendered page.

**Top 10 Q&A**
1. **What is Optimizely One?** The bundled DXP: CMS, Content Marketing Platform (CMP), Web and Feature Experimentation, Commerce, Data Platform and analytics, with an AI agent layer across all of them.
2. **PaaS CMS vs SaaS CMS?** PaaS (CMS 12) is .NET, customisable and runs on DXP Cloud with upgrade cycles. SaaS CMS is versionless and headless-first, delivers via Content Graph and suits JS front ends.
3. **What is Content Graph?** A GraphQL delivery service that indexes CMS content for fast, filtered, cross-site queries in headless builds.
4. **How does personalisation work?** With visitor groups (rule-based audiences) in the CMS, and deeper real-time audiences from ODP or an external CDP.
5. **How do CMS and experimentation connect?** Web Experimentation tests front-end variants. Feature Experimentation tests server-side flags. CMS content can be the variant source.
6. **What's Visual Builder?** A drag-and-drop composition editor for SaaS CMS, so marketers can build layouts on top of structured content.
7. **What do you ask in discovery?** Number of sites and languages, the existing .NET skill base, the headless appetite, the personalisation maturity, the commerce platform, and release cadence.
8. **Integration pattern with a CDP?** Pass audience memberships to the front end (edge or client) and let the CMS select variants. Alternatively, sync segments into visitor groups.
9. **Why would a client pick Optimizely over AEM?** Often for lower TCO, a .NET estate, mid-market speed, and experimentation heritage. AEM wins on large-enterprise DAM and content-supply-chain scale.
10. **Main risk areas?** PaaS upgrade effort, content model sprawl, and unclear ownership between CMS and experimentation teams.

## Adobe Experience Manager (AEM)
**Refresh:** AEM as a Cloud Service; Sites (page editor), **Edge Delivery Services** (document-based authoring, very fast pages), **headless content fragments + GraphQL**, Assets (DAM), Universal Editor; integration with AEP / Target / Commerce (CIF).
**Lab:** Use the public **AEM Edge Delivery boilerplate** (GitHub `adobe/aem-boilerplate`): fork it, author a page from a doc and add a custom block. Separately, write sample Content Fragment GraphQL queries against Adobe's documented WKND schema.
**GitHub demo:** `aem-eds-block-demo`, a custom "product teaser" block with a Lighthouse score screenshot.

**Top 10 Q&A**
1. **What is AEM as a Cloud Service?** Adobe's cloud-native, auto-updating AEM, replacing on-prem/AMS upgrade projects.
2. **What is Edge Delivery Services?** A publishing model where content (from docs, sheets or the Universal Editor) is delivered via CDN as lean HTML/JS for near-perfect Core Web Vitals.
3. **Content Fragments vs Experience Fragments?** CFs are channel-neutral structured content, delivered headless via GraphQL. XFs are presentation-ready, reusable layout chunks (including for Target offers).
4. **How does AEM integrate with Target?** XFs export as Target offers. Target runs the A/B or experience targeting, and Web SDK delivers decisions.
5. **What is the Universal Editor?** A visual editor that works across headless and EDS front ends, so authors edit in context whatever the rendering stack.
6. **AEM Assets' role?** An enterprise DAM with metadata, renditions, Dynamic Media and the content-supply-chain link to GenStudio and Firefly.
7. **How does AEM connect to Commerce?** Through the Commerce Integration Framework (CIF) or EDS commerce blocks, pulling catalogue data via GraphQL.
8. **Typical integration headache?** Identity and consent across AEM, Analytics and Target. Solve it with a single Web SDK implementation and a data layer.
9. **When is AEM overkill?** For small sites with few authors, no DAM need, and no Adobe stack.
10. **What's changed in 2026?** AEM now sits under **Adobe CX Enterprise**, with AI agents and MCP endpoints exposed across the platform.

## Contentful
**Refresh:** Spaces, environments, content types, references; **Content Delivery API (CDA)**, Preview API, Management API (CMA), GraphQL; webhooks; apps framework; Studio and personalisation features.
**Lab:** On the free space, build the "Product Story" model with the CMA via a migration script. Query it via GraphQL. Add a webhook that triggers a Vercel or Netlify rebuild.
**GitHub demo:** `contentful-migrations-demo`: content-as-code migrations, environment aliasing and a CI workflow.

**Top 10 Q&A**
1. **CDA vs CPA vs CMA?** Delivery returns published content (cached by CDN). Preview returns drafts. Management is read/write, used for automation and migrations.
2. **What are environments?** Sandboxed copies of a space's content model and content, used for safe schema changes. **Environment aliases** allow zero-downtime promotion.
3. **How do you handle schema change safely?** With migration scripts in source control, run in CI against a new environment, then switch the alias.
4. **REST or GraphQL?** GraphQL suits fetching nested references in a single request. REST is simpler and well cached. Watch GraphQL query complexity limits.
5. **How is localisation handled?** Through field-level locales with fallback chains, enabled per field.
6. **How do you trigger builds?** With webhooks on publish events to a CI or hosting provider, filtered by content type.
7. **How do you personalise with Contentful?** Native personalisation features, or a CDP or testing tool that decides the variant while Contentful stores the variant entries.
8. **What are rate limits a concern for?** Bulk migrations and CMA scripts. CDA is CDN-backed and less of a problem.
9. **Reference modelling pitfalls?** Deep circular references, over-generic "block" types and missing validations.
10. **Why headless for a retailer?** Omnichannel reuse (web, app, in-store screens, email), front-end freedom, and independent release cycles.

## Sitecore (SitecoreAI / XP)
**Refresh:** Legacy **XP/XM** (.NET, xDB personalisation) vs **SitecoreAI** (formerly XM Cloud): headless SaaS with Next.js SDKs, Pages editor, Experience Edge (GraphQL), plus baseline CDP, Personalize, Search and Content Hub entitlements and Agentic Studio.
**Lab:** Clone a public Sitecore Next.js starter kit, explore the Experience Edge GraphQL schema with the documented sample queries, and write up the XP→SitecoreAI migration path.
**GitHub demo:** `sitecore-xp-to-sitecoreai-migration-brief`: an architecture decision record (ADR) with before/after diagrams.

**Top 10 Q&A**
1. **What happened to XM Cloud?** It was renamed SitecoreAI in November 2025. Existing customers moved automatically, with no replatforming.
2. **XP vs SitecoreAI?** XP is self-hosted .NET with xDB analytics and personalisation. SitecoreAI is SaaS and headless, with personalisation through embedded CDP/Personalize.
3. **What is Experience Edge?** Sitecore's GraphQL content delivery layer for headless front ends.
4. **What front-end stack?** Typically Next.js via Sitecore's JS SDK / Content SDK, hosted on Vercel, Netlify or similar.
5. **Biggest migration challenge from XP?** Rebuilding renderings as headless components and re-implementing xDB-based personalisation rules.
6. **What does Agentic Studio do?** It's a workspace where marketers run AI agents (content, briefs, optimisation) inside the platform.
7. **How is personalisation done now?** With CDP & Personalize: real-time profiles, decisioning and experiments, applied to page variants.
8. **What's in the Marketplace?** Partner and custom apps that extend the SaaS editor without core customisation.
9. **When does Sitecore win?** In enterprise .NET estates and multi-site, multi-language groups already invested in Sitecore.
10. **Commercial watch-outs?** Usage-based pricing, entitlement limits on the bundled products, and partner implementation cost.

## WordPress
**Refresh:** Themes vs block themes (Gutenberg / Full Site Editing), plugins, custom post types, **REST API** and **WPGraphQL**, multisite, WooCommerce link, performance (caching, CDN), security hygiene.
**Lab:** `docker compose` WordPress + MySQL. Create a custom post type with ACF fields, expose it via WPGraphQL and consume it from Next.js (the headless lab).
**GitHub demo:** `wordpress-headless-docker`: compose file, a mu-plugin registering the CPT and sample queries.

**Top 10 Q&A**
1. **Why is WordPress still relevant?** It powers a large share of the web, has a huge ecosystem, and is cheap to run. It's the default for content-led SMB and media.
2. **Headless WordPress, how?** Use the REST API or WPGraphQL with a JS front end, keeping wp-admin for authors.
3. **What is Gutenberg?** The block editor. Block themes enable Full Site Editing without PHP templates.
4. **Custom post types?** Register new content types (e.g. "Store", "Recipe") with custom fields via code or ACF.
5. **Performance levers?** Page caching, object caching (Redis), CDN, image optimisation, and cutting back on plugins.
6. **Security basics?** Keep core and plugins updated, use least-privilege roles, a WAF, 2FA and limited XML-RPC.
7. **Multisite use case?** Many brand or regional sites with shared code and users under one install.
8. **Integrating analytics and tags?** Use a GTM plugin or theme snippet and push a dataLayer from PHP for page metadata.
9. **WordPress vs Contentful?** WP is all-in-one and author-friendly. Contentful is API-first, structured, and better for omnichannel at scale.
10. **Enterprise hosting options?** WordPress VIP, WP Engine, Pantheon or Kinsta, which add governance, scaling and SLAs.

## Drupal
**Refresh:** Entities, content types and fields, Views, **JSON:API** in core, Layout Builder, Drupal 10/11 release cadence, Drupal CMS (Starshot) distribution, Acquia platform.
**Lab:** Set up DDEV locally, install Drupal, enable JSON:API and fetch articles with filtering and includes.
**GitHub demo:** `drupal-jsonapi-demo`: setup script and sample requests in a Postman/Bruno collection.

**Top 10 Q&A**
1. **Drupal's sweet spot?** Complex structured content, granular permissions, multilingual, and public sector and higher-ed sites.
2. **What is JSON:API in Drupal?** A core module exposing all entities as spec-compliant JSON:API endpoints with no custom code.
3. **What are Views?** A query builder for listing content, which can output pages, blocks or REST.
4. **Drupal 7 → 10/11 migration?** It's a rebuild plus content migration via the Migrate API, because D7 is end of life.
5. **What's Acquia?** The commercial Drupal company: hosting, DAM, CDP and personalisation.
6. **Decoupled Drupal patterns?** Fully headless (Next.js) or progressively decoupled (JS widgets inside Drupal pages).
7. **Multilingual strength?** Core translation of content, interface and configuration, with per-field translatability.
8. **Configuration management?** Config is exported to YAML and deployed through environments in Git.
9. **Security model?** A dedicated security team and advisories, with a fine-grained role/permission system.
10. **Drupal vs WordPress?** Drupal suits complex data and permissions. WordPress has easier authoring and a broader plugin market.

## Joomla (legacy, light-touch)
**Refresh:** Articles and categories, extensions (components, modules, plugins), templates, Joomla 4/5 Web Services API.
**Lab:** Docker Joomla 5, enable the Web Services API and fetch articles with an API token.
**GitHub demo:** Short write-up in the CMS bake-off README; no full build needed.

**Top 10 Q&A**
1. **Where is Joomla found today?** In SMB, community and association sites, often legacy installs.
2. **Core architecture?** PHP MVC with components (main apps), modules (blocks) and plugins (event hooks).
3. **Does it have an API?** Yes. Joomla 4+ ships a REST Web Services API with token authentication.
4. **Multilingual?** Built into core through language associations.
5. **Migration advice?** Assess the extensions in use, then migrate to 5.x or replatform to WordPress/Drupal depending on complexity.
6. **Security?** Patch promptly, remove unused extensions, use 2FA and keep admin access tight.
7. **Templates?** Override files allow custom layouts without touching core.
8. **Access control?** Group-based ACL with view levels.
9. **SEO features?** SEF URLs, metadata per item, and sitemaps via extensions.
10. **When would you recommend it?** Rarely for new builds. It's mainly about supporting or migrating an existing estate.

## Storyblok
**Refresh:** Component-based headless CMS with a **Visual Editor** (live preview), nestable blocks ("bloks"), Content Delivery API v2, Management API, GraphQL, spaces and datasources, Ideation Room, AI features.
**Lab:** Free space, Next.js starter (`@storyblok/react`), create a component schema and enable the visual editor bridge.
**GitHub demo:** Part of `headless-cms-bakeoff`, highlighting the visual editing experience (GIF).

**Top 10 Q&A**
1. **Storyblok's differentiator?** A visual editor on top of headless, so marketers get in-context editing while developers keep front-end freedom.
2. **What are bloks?** Reusable, nestable components defined by schema, which authors compose into pages.
3. **How does the visual editor work?** The front end loads the Storyblok bridge script in preview mode. Click-to-edit maps DOM elements to bloks.
4. **Delivery options?** CDN-backed REST CDA v2 and GraphQL, with draft vs published versions.
5. **Localisation approaches?** Field-level translation or folder-level (separate trees per locale).
6. **Datasources?** Key/value lists for dropdown options (e.g. regions, colours).
7. **Webhooks use?** Rebuild triggers, search index updates, workflow notifications.
8. **Storyblok vs Contentful?** Storyblok leads on visual authoring. Contentful leads on enterprise ecosystem and complex modelling.
9. **Typical customers?** Mid-market and enterprise brands wanting a composable stack with marketer-friendly editing.
10. **Migration in?** Map page templates to bloks, script imports via the Management API, and rebuild the front end.
