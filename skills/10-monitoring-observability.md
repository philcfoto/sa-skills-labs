# 10 · Monitoring & Observability

**CV line:** RapidSpike (synthetic user journeys, uptime, CartShark), Datadog (Metrics, Events, Monitors, Dashboards and Synthetics APIs; RUM), New Relic, Dynatrace, Akamai mPulse; alert routing via PagerDuty, Opsgenie, Slack, Microsoft Teams and webhooks

> **Overlap note:** Datadog *API* mechanics are covered in your API work. This file focuses on platform concepts, architecture and the Q&A, plus the **Datadog MCP server** (agentic observability).

## How a Solutions Architect talks about this category
- **Three (four) pillars:** metrics, logs, traces (+ profiles/events) → correlated observability.
- **Synthetic vs RUM:** synthetic is proactive scripted checks from known locations; RUM is real users, real devices. Use both.
- **Core Web Vitals:** LCP, INP (replaced FID in 2024), CLS: SEO-relevant, revenue-relevant.
- **SLOs / error budgets:** define reliability targets the business understands.
- **Alert hygiene:** route by severity/ownership, deduplicate, avoid alert fatigue; runbooks.
- **Business observability:** checkout success rate, revenue per minute, third-party tag impact.
- **Agentic observability:** AI agents querying telemetry via MCP (Datadog, New Relic, Dynatrace all moving here).

| Tool | Free hands-on route | Priority |
|---|---|---|
| Datadog | 14-day trial + MCP server | ★★★ |
| New Relic | **Free tier (100 GB/month ingest, 1 full user)** | ★★★ |
| PagerDuty | Free plan (small teams) | ★★ |
| Slack / Teams webhooks | Free | ★★ |
| Dynatrace | 15-day trial | ★★ |
| Grafana / Prometheus / OpenTelemetry (add-on skill) | Free OSS / Grafana Cloud free | ★★ |
| RapidSpike | Your experience; public docs | ★ (write-up) |
| Akamai mPulse | Docs; boomerang.js is open source | ★ |
| Opsgenie | Atlassian is retiring it in favour of Jira Service Management / Compass; **verify dates** | ★ |

## Category lab (flagship): "Checkout reliability: synthetic + RUM + OTel + alert routing + MCP"
1. **Synthetic:** Playwright journey (from the commerce lab) on a GitHub Actions schedule; emit timings as metrics.
2. **RUM:** add New Relic Browser or Datadog RUM to the demo site; capture Core Web Vitals; the open-source **boomerang.js** shows how mPulse-style beacons work.
3. **Traces:** instrument a small Node/Python API with **OpenTelemetry** and export to New Relic (OTLP) or Datadog.
4. **SLO + alert:** checkout success SLO 99.5%; burn-rate alert → **PagerDuty** → Slack/Teams via webhook; incident auto-created in ServiceNow PDI (from lab 09).
5. **Agentic:** connect the **Datadog MCP server** (or New Relic's) to Claude: "Why did checkout latency spike at 14:00?" Show RBAC, read-only toolsets and audit trail.
- **GitHub demo:** `demos/checkout-reliability-observability/`, the strongest bridge between your RapidSpike experience and modern SA roles.

---

## RapidSpike
**Refresh (recent role):** Synthetic user journeys (scripted multi-step), uptime monitoring, page-load/performance, third-party monitoring, **CartShark** (Magecart/web-skimming detection, payment page script monitoring), FaultLine (pen testing), REST API, Datadog integration.
**Lab:** Public-safe write-up: "Monitoring revenue-critical journeys before peak", with Playwright-equivalent scripts and the PCI DSS 4.0 6.4.3/11.6.1 mapping.
**GitHub demo:** `peak-trading-readiness-playbook.md` + Playwright scripts.

**Top 10 Q&A**
1. **What is RapidSpike?** A UK synthetic monitoring and web security platform for e-commerce (Synthetics, CartShark, FaultLine).
2. **Why synthetic journeys?** They detect broken checkout, login or basket flows before customers do, 24/7, from multiple locations.
3. **What is Magecart?** A family of attacks injecting skimming JavaScript into payment pages to steal card data.
4. **How does CartShark help?** It monitors scripts and data flows on payment pages, alerting on new or changed scripts and suspicious destinations.
5. **PCI DSS 4.0 6.4.3?** Payment page scripts must be inventoried, authorised and integrity-assured.
6. **PCI DSS 4.0 11.6.1?** A change/tamper-detection mechanism for payment page HTTP headers and content, checked at least weekly (or per risk analysis).
7. **Synthetic vs RUM?** Synthetic is a controlled baseline with alerting on journeys. RUM is real-user diversity. They complement each other.
8. **Third-party monitoring?** It tracks the performance and availability impact of tags, CDNs and APIs on pages.
9. **How did you integrate with Datadog?** Journey timings, uptime and CWV as custom metrics; alerts as events; dashboards/monitors via API.
10. **Peak trading prep?** Script key journeys, set baselines, load-aware alert thresholds, a war-room dashboard and on-call routing.

## Datadog
**Refresh:** Agent, integrations, metrics (types: count/rate/gauge/distribution), tags, logs (pipelines, indexes, archives), APM/traces, RUM + Session Replay, Synthetics (API/browser tests, private locations), Monitors (metric, anomaly, composite, SLO burn-rate), Dashboards, SLOs, Service Catalog, Watchdog, Bits AI, LLM Observability, **Datadog MCP server** (remote, OAuth, toolsets, audit trail).
**Lab:** Flagship lab (Datadog variant) + MCP connection.
**GitHub demo:** `checkout-reliability-observability`.

**Top 10 Q&A**
1. **Why are tags central in Datadog?** They slice and correlate metrics/logs/traces (env, service, version: "unified service tagging").
2. **Metric types?** Count, rate, gauge, histogram, distribution (global percentiles).
3. **Custom metrics cost driver?** Cardinality: unique combinations of metric name and tag values.
4. **Logs: indexing vs ingestion?** Ingest everything cheaply, index selectively, archive to S3/GCS, rehydrate when needed.
5. **Synthetics types?** API tests (HTTP, SSL, DNS, TCP, multistep) and browser tests (recorded journeys), from managed or private locations.
6. **RUM key data?** Views, actions, errors, resources, long tasks, Core Web Vitals, linked to backend traces.
7. **Monitor types?** Metric, anomaly, outlier, forecast, composite, log, APM, synthetic, SLO burn rate.
8. **What is an SLO burn-rate alert?** An alert when the error budget is being consumed faster than a sustainable rate.
9. **Datadog MCP server?** Remote MCP access for AI agents to query telemetry and manage features, using the caller's own permissions, with tool calls audited.
10. **Watchdog?** AI-driven automatic anomaly and root-cause detection.

## New Relic
**Refresh:** All-in-one platform, NRDB, **NRQL**, APM agents, Browser (RUM), Synthetics, Infrastructure, Logs, distributed tracing, OpenTelemetry-native ingest (OTLP), alerts and workflows, service levels, user-based + data-ingest pricing, free tier, New Relic AI / MCP.
**Lab:** Free tier: OTel-instrumented API exporting to New Relic OTLP; NRQL dashboard (`SELECT percentile(duration, 95) FROM Transaction FACET name TIMESERIES`).
**GitHub demo:** `opentelemetry-to-newrelic`.

**Top 10 Q&A**
1. **What is NRQL?** New Relic Query Language, SQL-like querying over all telemetry in NRDB.
2. **Pricing model?** Data ingest (GB) plus user types (full platform, core, basic), with a generous free tier.
3. **OpenTelemetry support?** Native OTLP endpoint for traces, metrics and logs.
4. **Service levels?** SLIs/SLOs defined on telemetry with error budgets.
5. **Browser monitoring?** RUM with Core Web Vitals, JS errors, AJAX and session traces.
6. **Synthetics?** Ping, simple browser, scripted browser (Selenium-based) and API tests.
7. **Alerting workflow?** Alert conditions → policies → issues → workflows → destinations (Slack, PagerDuty, webhooks).
8. **Entity explorer?** Unified inventory of services, hosts and apps with relationships.
9. **Distributed tracing?** End-to-end traces across services with W3C trace context.
10. **New Relic vs Datadog?** NR has simpler pricing and a strong free tier. Datadog has breadth, deep integrations and a security suite.

## Dynatrace
**Refresh:** OneAgent (auto-instrumentation), Smartscape (topology), **Davis AI** (causal root cause), Grail (data lakehouse), DQL, PurePath traces, Digital Experience (RUM, synthetics, session replay), Application Security, Kubernetes observability, AppEngine, Davis CoPilot / agentic AI, MCP server.
**Lab:** Trial: install OneAgent on a container host, see Smartscape topology, trigger a fault and read the Davis problem card.
**GitHub demo:** `dynatrace-davis-root-cause-walkthrough.md`.

**Top 10 Q&A**
1. **Dynatrace's differentiator?** Automatic full-stack instrumentation (OneAgent) plus deterministic causal AI (Davis).
2. **What is Smartscape?** A real-time dependency map of hosts, processes, services and applications.
3. **Davis AI?** It correlates events across topology to identify root cause, not just correlated alerts.
4. **What is Grail?** A schema-on-read data lakehouse for logs, metrics, traces and events, queried with DQL.
5. **PurePath?** Code-level distributed traces.
6. **Digital experience?** RUM, synthetic, session replay and business analytics tied to backend causes.
7. **Kubernetes?** Operator-based deployment with full cluster/workload observability.
8. **Licensing?** Dynatrace Platform Subscription (consumption-based).
9. **Security?** Runtime vulnerability analytics and application protection.
10. **Ideal customers?** Large enterprises wanting automation and low manual configuration across hybrid cloud.

## Akamai mPulse
**Refresh:** RUM built on **boomerang.js** (open source), Core Web Vitals, page groups, conversion impact / "what-if" analysis, third-party resource timing, integration with Akamai CDN and Edge.
**Lab:** Self-host **boomerang.js** on the demo site, beacon to a tiny endpoint, compute LCP/CLS/INP distributions (shows RUM mechanics vendor-neutrally).
**GitHub demo:** `boomerang-rum-beacon-demo`.

**Top 10 Q&A**
1. **What is mPulse?** Akamai's real-user monitoring product.
2. **What is boomerang.js?** The open-source JS library that measures page performance and sends beacons, used by mPulse.
3. **Why RUM over lab tests?** It captures real devices, networks and geographies at scale (field data).
4. **What-if analysis?** It models revenue/conversion impact of performance improvements.
5. **Page groups?** Logical groupings of URLs (PDP, PLP, checkout) for analysis.
6. **Core Web Vitals in mPulse?** LCP, INP, CLS percentiles by segment.
7. **CDN link?** It correlates edge performance and caching with user experience.
8. **Third-party analysis?** Resource timing shows slow third-party scripts.
9. **Sampling?** Configurable to balance cost and fidelity.
10. **Competitors?** Datadog RUM, New Relic Browser, SpeedCurve, Dynatrace RUM.

## PagerDuty
**Refresh:** Services, integrations (Events API v2), escalation policies, schedules, urgency, incident workflows, event orchestration (routing, dedup, suppression), AIOps, status pages, runbook automation, PagerDuty Advance (AI) / agents.
**Lab:** Free plan: service + escalation policy; send an Events API v2 alert with a `dedup_key` from the synthetic test; resolve via API.
**GitHub demo:** Part of the flagship lab.

**Top 10 Q&A**
1. **Service vs integration?** A service represents something you own. Integrations are inbound sources (Datadog, email, Events API).
2. **Escalation policy?** Ordered rules defining who gets paged and when to escalate.
3. **Events API v2 actions?** `trigger`, `acknowledge`, `resolve`, with `dedup_key` for correlation.
4. **Urgency?** High pages immediately. Low notifies without waking people.
5. **Event Orchestration?** Rules that route, enrich, suppress and deduplicate events before incidents form.
6. **Incident workflows?** Automated actions (Slack channel, conference bridge, stakeholder updates).
7. **AIOps?** Noise reduction, alert grouping, probable origin.
8. **Status pages?** Customer- and stakeholder-facing incident communication.
9. **Postmortems?** Templates and timelines for blameless reviews.
10. **Metrics that matter?** MTTA, MTTR, incident count, on-call load.

## Opsgenie (Atlassian)
**Refresh:** Alert management, on-call schedules, routing rules, integrations, heartbeats; **Atlassian has announced Opsgenie's retirement**, with capabilities moving into Jira Service Management and Compass. Verify current end-of-support dates before quoting.
**Lab:** Documentation-only migration note: Opsgenie → JSM Operations / PagerDuty.
**GitHub demo:** `docs/legacy-migrations.md` entry.

**Top 10 Q&A**
1. **What is Opsgenie?** Atlassian's alerting and on-call management tool.
2. **What's happening to it?** Atlassian is consolidating it into Jira Service Management and Compass (end of sale announced; check end-of-support date).
3. **Alert vs incident?** Alerts are individual notifications. Incidents group alerts with communication and response.
4. **Routing rules?** Direct alerts to teams/schedules based on conditions.
5. **Heartbeats?** Alert when an expected periodic ping stops (dead-man's switch).
6. **Integrations?** Monitoring tools, chat, ITSM, via API and email.
7. **Migration options?** JSM Operations (native path), PagerDuty, Splunk On-Call, incident.io.
8. **What to migrate?** Schedules, escalations, routing, integrations, heartbeats, alert policies.
9. **Risk during migration?** Missed pages, so run in parallel and test escalations.
10. **Interview framing?** Experience with alert routing concepts, transferable across tools.

## Slack, Microsoft Teams & webhooks (alert routing)
**Refresh:** Slack incoming webhooks, Slack apps (Bolt, Block Kit, Events API, slash commands, Workflow Builder); Teams: **Workflows (Power Automate) webhooks** replacing Office 365 connectors, Adaptive Cards, bots; generic webhook security (HMAC signatures, retries, idempotency).
**Lab:** Send the same alert to Slack (Block Kit) and Teams (Adaptive Card via Workflows webhook); verify signatures on an inbound webhook.
**GitHub demo:** `alert-routing-webhooks` with payload templates.

**Top 10 Q&A**
1. **Slack incoming webhook vs Slack app?** A webhook posts to one channel simply. Apps have scopes, interactivity, events and slash commands.
2. **What is Block Kit?** Slack's JSON UI framework for rich, interactive messages.
3. **What changed for Teams webhooks?** Microsoft is retiring Office 365 connectors; use Workflows (Power Automate) webhooks.
4. **Adaptive Cards?** JSON card format for rich messages in Teams (and Outlook).
5. **How do you secure inbound webhooks?** HMAC signature verification, timestamps against replay, HTTPS, allow-lists.
6. **Retries and idempotency?** Senders retry on failure, so receivers must dedupe (event IDs).
7. **ChatOps?** Running operational actions from chat (acknowledge, runbooks) via apps/bots.
8. **Alert fatigue mitigation?** Severity-based channels, grouping, quiet hours, actionable messages with runbook links.
9. **Workflow Builder?** Slack's no-code automation, including webhook triggers.
10. **MCP angle?** Slack has an official MCP server, so AI agents can read and post in channels under user permissions.
