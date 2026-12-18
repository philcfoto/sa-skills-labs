# 11 · Development (frameworks & tooling)

**CV line:** Python (Django, Flask, FastAPI), JavaScript, Node.js, React, Next.js, jQuery, HTML5, CSS3, Tailwind, Bootstrap, PHP, ASP.NET, GitHub, Cursor

> **Scope:** Core **Python** and **JavaScript** language skills are excluded (already covered). This file covers the **frameworks, runtimes and tooling** you'd demo as an SA.

## How a Solutions Architect talks about this category
You don't need to be a full-time engineer. You do need to:
- build a **credible proof-of-concept** in a day (Next.js + an API route + a vendor SDK);
- read a customer's code and spot the integration point (where the dataLayer push goes, where the webhook handler lives);
- talk confidently about **rendering strategies** (CSR/SSR/SSG/ISR/edge), **performance** (Core Web Vitals) and **security** (secrets, CORS, CSP);
- show **modern AI-assisted development** (Cursor, Claude Code, GitHub Copilot) responsibly.

## Category lab: "The SA demo kit starter"
One **Next.js (App Router) + Tailwind** repo, deployed on Vercel free, that hosts all your demos:
- `/store`: demo storefront (dataLayer + consent from `demos/datalayer-consent-demo`)
- `/api/webhooks/*`: signed webhook receivers (Shopify, Twilio, Stripe-style)
- `/api/mcp`: a remote MCP endpoint (port of `demos/martech-mcp-server`)
- A **FastAPI** microservice (Docker) for the identity-resolution and RFM notebooks, exposed as an API
- GitHub Actions: lint, test, Playwright synthetic test, deploy
- Built with **Cursor/Claude Code**, with a `CLAUDE.md`/`.cursorrules` file showing how you steer AI coding.
- **GitHub demo:** `sa-demo-kit` (monorepo), your public "front door".

---

## Django
**Top 10 Q&A**
1. **What is Django?** A batteries-included Python web framework (ORM, admin, auth, forms, migrations).
2. **MTV pattern?** Model-Template-View, Django's take on MVC.
3. **Django admin's value?** An instant CRUD back-office from models, great for internal tools and PoCs.
4. **ORM migrations?** `makemigrations`/`migrate` version schema changes.
5. **Django REST Framework?** The de facto toolkit for building REST APIs on Django.
6. **Security defaults?** CSRF protection, XSS escaping, SQL injection-safe ORM, clickjacking headers.
7. **Async support?** ASGI and async views since 3.x, but the ORM is mostly sync-first.
8. **When to choose Django?** Data-heavy apps needing admin, auth and rapid development.
9. **Deployment?** Gunicorn/Uvicorn behind Nginx, or PaaS (Render, Fly.io, Heroku).
10. **Django vs FastAPI?** Django is full-stack batteries. FastAPI is lightweight, async, API-first with typed schemas.

## Flask
**Top 10 Q&A**
1. **What is Flask?** A micro web framework for Python: minimal core plus extensions.
2. **Routing?** Decorators (`@app.route`) map URLs to functions.
3. **Blueprints?** Modular grouping of routes for larger apps.
4. **Templates?** Jinja2.
5. **Extensions?** Flask-SQLAlchemy, Flask-Login, Flask-RESTX, etc.
6. **WSGI?** Flask is a WSGI app, served by Gunicorn/uWSGI.
7. **Good for?** Small services, webhook receivers, prototypes.
8. **Config management?** Config objects/env vars; never hard-code secrets.
9. **Testing?** Built-in test client with pytest.
10. **Flask vs FastAPI?** FastAPI adds async, type validation (Pydantic) and auto OpenAPI docs out of the box.

## FastAPI
**Lab:** The identity/RFM microservice above, with OpenAPI docs at `/docs`.
**Top 10 Q&A**
1. **What is FastAPI?** A modern async Python API framework using type hints and Pydantic.
2. **Why is it popular?** Speed of development, auto-generated OpenAPI/Swagger docs, validation, async performance.
3. **Pydantic's role?** Request/response models with validation and serialisation.
4. **Dependency injection?** `Depends()` for auth, DB sessions and shared logic.
5. **Async vs sync endpoints?** `async def` for I/O-bound work with async libraries; sync endpoints run in a threadpool.
6. **Server?** Uvicorn (ASGI), often with Gunicorn workers.
7. **Auth patterns?** OAuth2 password/bearer flows, API keys via dependencies.
8. **Background tasks?** `BackgroundTasks` for lightweight work; Celery/RQ for heavier queues.
9. **Relation to MCP?** The Python MCP SDK (FastMCP) follows a similar decorator style, and FastAPI apps can be exposed as MCP tools.
10. **Testing?** `TestClient` (httpx) with pytest.

## Node.js
**Top 10 Q&A**
1. **What is Node.js?** A JavaScript runtime on V8 for server-side code.
2. **Event loop?** Single-threaded, non-blocking I/O: great for APIs and webhooks, less so for CPU-heavy work.
3. **npm?** Package manager and registry; lockfiles ensure reproducible installs.
4. **CommonJS vs ES modules?** `require` vs `import`; ESM is the modern standard.
5. **Common frameworks?** Express, Fastify, NestJS, Hono.
6. **Worker threads?** For CPU-bound parallelism.
7. **Env/secrets?** `process.env` with `.env` locally and a secret manager in production.
8. **Serverless fit?** AWS Lambda, Vercel/Netlify functions, Cloudflare Workers (V8 isolates, Node-compatible APIs).
9. **LTS versions?** Use even-numbered LTS releases in production.
10. **Supply-chain security?** `npm audit`, lockfiles, Dependabot, minimal dependencies.

## React
**Top 10 Q&A**
1. **What is React?** A component-based UI library using a virtual DOM and declarative rendering.
2. **Props vs state?** Props are inputs from the parent. State is internal data that triggers re-renders.
3. **Hooks?** `useState`, `useEffect`, `useMemo`, `useContext` for state and side effects in function components.
4. **Server Components?** React components rendered on the server (no client JS), used heavily in Next.js App Router.
5. **Keys in lists?** Stable identifiers so React reconciles efficiently.
6. **State management options?** Context, Redux Toolkit, Zustand, TanStack Query (server state).
7. **SPA analytics gotcha?** Route changes don't reload pages, so fire virtual page views (history change triggers).
8. **Performance tools?** React DevTools Profiler, memoisation, code splitting.
9. **Accessibility?** Semantic HTML, ARIA where needed, focus management.
10. **React Compiler?** Auto-memoisation reducing manual `useMemo`/`useCallback`.

## Next.js
**Top 10 Q&A**
1. **What is Next.js?** A React framework from Vercel with routing, rendering strategies and server features.
2. **App Router vs Pages Router?** App Router (`app/`) uses Server Components, layouts and streaming. Pages Router is legacy.
3. **SSR vs SSG vs ISR?** Render per request, at build time, or statically with timed/on-demand revalidation.
4. **Route handlers?** `app/api/.../route.ts` for API endpoints (e.g. webhooks).
5. **Middleware/edge?** Runs before requests at the edge for redirects, geolocation, A/B bucketing, auth.
6. **Server Actions?** Server-side functions invoked from forms/components without hand-written APIs.
7. **Why headless commerce/CMS loves it?** SEO-friendly rendering, performance and a huge ecosystem (Hydrogen alternative, Catalyst, Sitecore, Optimizely starters).
8. **Image optimisation?** `next/image` with responsive sizes and lazy loading, which helps LCP.
9. **Third-party scripts?** `next/script` with strategies (`afterInteractive`, `lazyOnload`) for tags.
10. **Deployment?** Vercel, Netlify, AWS Amplify, self-hosted Node/Docker.

## jQuery
**Top 10 Q&A**
1. **Why still relevant?** It's in many legacy sites, themes, plugins and tag-manager custom code.
2. **Core idea?** Simplified DOM selection, events and AJAX across browsers.
3. **`$(document).ready`?** Run code when the DOM is ready.
4. **Event delegation?** `.on('click', '.selector', fn)` for dynamic elements.
5. **AJAX?** `$.ajax`/`$.get`; modern code uses `fetch`.
6. **Why move away?** Native DOM APIs and frameworks cover it, and it adds weight.
7. **Tag management relevance?** Many legacy TMS rules rely on jQuery selectors, which breaks on redesign.
8. **Version risk?** Old versions have known XSS vulnerabilities, so upgrade.
9. **Coexisting with React?** Avoid jQuery DOM manipulation inside React-managed nodes.
10. **Migration tip?** Replace incrementally with vanilla JS utilities.

## HTML5
**Top 10 Q&A**
1. **Semantic elements?** `header`, `nav`, `main`, `article`, `section`, `footer` for meaning, accessibility and SEO.
2. **`data-*` attributes?** Custom data for JS/tagging (e.g. `data-track="add-to-cart"`), more stable than CSS classes.
3. **Forms improvements?** Input types (email, tel, date), validation attributes, `autocomplete`.
4. **Media?** Native `<video>`/`<audio>`, `<picture>` and `srcset` for responsive images.
5. **Storage APIs?** localStorage, sessionStorage, IndexedDB (consent implications).
6. **Script loading?** `async` vs `defer` affects render blocking and tag order.
7. **Structured data?** JSON-LD `schema.org` markup for rich results (Product, Offer, Review).
8. **Accessibility basics?** Alt text, labels, landmarks, heading order.
9. **Meta tags that matter?** viewport, canonical, robots, Open Graph.
10. **Performance hints?** `preload`, `preconnect`, `fetchpriority` for LCP resources.

## CSS3
**Top 10 Q&A**
1. **Flexbox vs Grid?** Flexbox is one-dimensional layout. Grid is two-dimensional.
2. **Specificity?** The rules for which selector wins: inline > ID > class > element.
3. **Responsive design?** Media queries, container queries, fluid units (`rem`, `vw`, `clamp`).
4. **CSS variables?** Custom properties (`--brand`) for theming.
5. **CLS prevention?** Reserve space with aspect-ratio and explicit dimensions.
6. **Animations?** Transitions/keyframes; animate `transform`/`opacity` for performance.
7. **Box model?** content + padding + border + margin; `box-sizing: border-box`.
8. **Critical CSS?** Inline above-the-fold styles to speed first render.
9. **Modern features?** `:has()`, nesting, container queries, cascade layers.
10. **Methodologies?** BEM, utility-first (Tailwind), CSS Modules, CSS-in-JS.

## Tailwind CSS
**Top 10 Q&A**
1. **What is Tailwind?** A utility-first CSS framework: compose styles via classes in markup.
2. **Why do teams like it?** Speed, consistency via design tokens, no naming fatigue, small production CSS.
3. **How does it stay small?** It generates only the classes used (JIT engine).
4. **Customisation?** Theme configuration (v4 uses CSS-first `@theme` config).
5. **Responsive variants?** Prefixes like `md:`, `lg:`; state variants `hover:`, `focus:`.
6. **Dark mode?** `dark:` variant with media or class strategy.
7. **Criticism?** Verbose markup, which is mitigated by components.
8. **Component libraries?** shadcn/ui, Headless UI, daisyUI.
9. **Fit with Next.js?** First-class, and the default in many starters.
10. **Tailwind vs Bootstrap?** Tailwind is low-level utilities for custom designs. Bootstrap is prebuilt components with a recognisable look.

## Bootstrap
**Top 10 Q&A**
1. **What is Bootstrap?** A popular component-based CSS framework with a grid system and JS components.
2. **Grid system?** 12-column responsive grid with breakpoints.
3. **Bootstrap 5 change?** Dropped the jQuery dependency.
4. **Customisation?** Sass variables and utility API.
5. **Good for?** Rapid admin UIs, prototypes, consistent internal tools.
6. **Downsides?** Generic look and unused CSS unless tree-shaken.
7. **Components?** Modals, navbars, cards, forms, alerts.
8. **Accessibility?** Components include ARIA patterns, but verify usage.
9. **Integration?** CDN or npm with bundlers.
10. **When to choose over Tailwind?** Teams wanting ready-made components with minimal design effort.

## PHP
**Top 10 Q&A**
1. **Why PHP matters for martech?** WordPress, WooCommerce, Magento, Drupal and Joomla are all PHP.
2. **Modern PHP?** PHP 8.x: JIT, typed properties, enums, attributes, much faster.
3. **Composer?** Dependency manager and autoloader.
4. **Frameworks?** Laravel, Symfony (Drupal and Magento use Symfony components).
5. **Pushing a dataLayer from PHP?** Echo a JSON-encoded array into a `<script>` before GTM loads.
6. **Security basics?** Prepared statements (PDO), output escaping, CSRF tokens, patching.
7. **PHP-FPM?** FastCGI process manager behind Nginx/Apache.
8. **Laravel highlights?** Eloquent ORM, queues, Blade templates, a strong ecosystem.
9. **Performance?** OPcache, caching layers (Redis, Varnish).
10. **Hosting?** Shared, managed WordPress/Magento hosts, containers.

## ASP.NET (Core)
**Top 10 Q&A**
1. **ASP.NET vs ASP.NET Core?** Core is cross-platform, modular and high performance; legacy Framework is Windows-only.
2. **Why it matters?** Optimizely CMS (PaaS), Sitecore XP and many enterprise portals are .NET.
3. **MVC vs Razor Pages vs Minimal APIs?** Patterns for web apps vs page-focused vs lightweight APIs.
4. **Dependency injection?** Built in, with services registered at startup.
5. **Middleware pipeline?** An ordered request processing chain (auth, routing, CORS).
6. **Entity Framework Core?** .NET ORM with migrations.
7. **Hosting?** Kestrel behind IIS/Nginx, Azure App Service, containers.
8. **Blazor?** C# for interactive web UIs (server or WebAssembly).
9. **Auth?** ASP.NET Core Identity, Microsoft Entra ID (OIDC), JWT bearer.
10. **Adding tags to .NET CMS sites?** Layout/master view injection of the TMS snippet and server-rendered data layer.

## GitHub
**Top 10 Q&A**
1. **Why GitHub for an SA portfolio?** Public proof of work: repos, READMEs, Actions, Pages.
2. **Branching model?** Trunk-based or GitHub Flow (feature branch → PR → main).
3. **Pull requests?** Review, discussion, required checks, CODEOWNERS.
4. **GitHub Actions?** CI/CD workflows in YAML triggered by events (push, PR, schedule).
5. **Secrets management?** Encrypted repo/environment secrets; never commit keys (use secret scanning/push protection).
6. **GitHub Pages?** Free static hosting for docs and demos.
7. **Dependabot?** Automated dependency updates and security alerts.
8. **Issues & Projects?** Backlog and kanban for your lab roadmap.
9. **Codespaces?** Cloud dev environments with devcontainers, letting reviewers run your demo instantly.
10. **GitHub Copilot / agents?** AI pair programming and coding agents, plus GitHub's MCP server.

## Cursor
**Top 10 Q&A**
1. **What is Cursor?** An AI-first code editor (VS Code fork) with chat, inline edit, an agent mode and codebase indexing.
2. **Why is it useful to an SA?** You can build working PoCs quickly and explore unfamiliar SDKs and codebases.
3. **Rules files?** `.cursor/rules` (project rules) to steer style, stack and constraints.
4. **Agent mode?** Multi-step edits, terminal commands and iterations with approval.
5. **Context control?** `@` mentions for files, docs and the web to ground answers.
6. **MCP support?** Cursor can connect MCP servers (e.g. Shopify Dev MCP, Datadog, GitHub) as tools.
7. **Privacy mode?** Controls on code retention for sensitive work.
8. **Model choice?** Multiple frontier models selectable per task.
9. **Risks?** Hallucinated APIs, insecure code and over-trust. Review diffs and run tests.
10. **Alternatives?** Claude Code, GitHub Copilot, Windsurf, JetBrains AI, Zed.
