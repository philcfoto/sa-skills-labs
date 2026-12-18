# Legacy platform migration playbooks

Short playbooks for CV tools that are retired or legacy. In interviews, a migration story is worth more than a feature list.

## Generic migration checklist (any martech tool)
1. **Inventory:** what's live (tags, tests, journeys, integrations, users, reports)?
2. **Classify:** keep / rebuild / retire. Usually 30–50% can be retired.
3. **Map concepts:** old object model → new (audiences, goals, events, templates).
4. **Data continuity:** export historical results/learnings; define the baseline period.
5. **Parallel run:** dual-run critical items and compare KPIs (A/A where relevant).
6. **Consent & security review:** new vendor DPA, CMP categories, CSP allow-lists.
7. **Cut-over plan:** freeze window, rollback plan, comms.
8. **Decommission:** remove old tags/SDKs, revoke API keys, close contracts.

## Oracle Maxymiser → Optimizely / Adobe Target / VWO / AB Tasty
- Service ended **31 May 2024**.
- Map Maxymiser campaigns → experiments; actions/goals → metrics; segments → audiences.
- Rebuild priority tests; re-establish flicker controls in the new snippet.
- Preserve the test library (hypotheses, results, learnings).

## Qubit Opentag → GTM / Tealium iQ
- Qubit acquired by **Coveo (2021)**; treat Opentag as legacy.
- Export tag scripts; introduce a proper data layer; rebuild as templates rather than Custom HTML.
- Use Playwright network assertions to verify parity.

## Ensighten (CHEQ Manage) ↔ other TMS
- Preserve security policies (allow-lists, data-leak prevention); re-implement via CSP and server-side tagging if moving away.
- Map PCI DSS 4.0 6.4.3 / 11.6.1 evidence to the new tooling (e.g. a script-monitoring product).

## Universal Analytics / AppMeasurement → GA4 / Web SDK
- UA stopped processing in 2023–24. GA4 is event-based: redesign, don't port.
- Adobe: AppMeasurement/at.js → Web SDK (XDM, datastreams), with a parity validation phase.

## QlikView → Qlik Sense / Qlik Cloud
- No forced EOL, but Qlik provides a free **QV2QS** converter. Reuse load scripts and data models; redesign key sheets over time.

## Opsgenie → Jira Service Management / PagerDuty
- Atlassian is retiring Opsgenie (verify the end-of-support date). Migrate schedules, escalations, routing rules, integrations and heartbeats; run in parallel and test paging.

## Sitecore XP → SitecoreAI
- Rebuild renderings as headless Next.js components; move xDB personalisation to CDP & Personalize; content migration via serialisation/APIs.

## HCL Commerce / legacy commerce → composable (Shopify Plus, commercetools, SFCC, Adobe Commerce)
- Inventory B2B features (contracts, entitlements) first; these drive platform choice.
- Strangler pattern: move catalogue/search/front end first, checkout/OMS later.
