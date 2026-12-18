# 02 · Experimentation & Personalisation

**CV line:** Optimizely, Adobe Target, Maxymiser, AB Tasty, Visual Website Optimizer

## How a Solutions Architect talks about this category
- **Client-side vs server-side vs edge.** Client-side is a visual editor plus JS snippet, fast for marketers, with flicker risk. Server-side uses feature flags in code: no flicker, and it works in apps. Edge runs decisions at the CDN.
- **Stats engine.** Frequentist fixed-horizon, sequential testing, or Bayesian. Know what "statistical significance", MDE, power and sample-ratio mismatch (SRM) mean.
- **Data flow.** Where the decision is made, where exposure events go (analytics/warehouse), and how audiences arrive (CDP).
- **Governance.** Test velocity, a QA process, an experiment backlog and a hypothesis framework.

| Vendor | Status 2026 | Free/hands-on route | Priority |
|---|---|---|---|
| Optimizely Web & Feature Experimentation | Active (Optimizely One) | Developer docs, open-source SDKs; check current free/trial tier | ★★★ |
| Adobe Target | Active (CX Enterprise) | No free tier; docs and Web SDK sample code | ★★★ |
| VWO | Active | Free starter plan (check limits) | ★★ |
| AB Tasty | Active | Trial on request | ★★ |
| Oracle Maxymiser | **End of life, 31 May 2024** | History and migration story only | ★ |

**Free open-source proxy for hands-on work:** **GrowthBook** (open-source flags + stats engine, Docker) lets you show real server-side experimentation and warehouse-native analysis at zero cost.

## Category lab: "Flicker-free A/B test, three ways"
On a demo product page:
1. **Client-side test** (VWO free plan, or GrowthBook visual editor) changing the CTA.
2. **Server-side flag** (GrowthBook or Optimizely Feature Experimentation SDK) controlling a pricing-banner variant in a Next.js API route.
3. **Analysis**: send exposure + conversion events to GA4/BigQuery (or DuckDB locally), then compute conversion lift, a confidence interval and an SRM check in a notebook.
- **GitHub demo:** `demos/experimentation-three-ways/`, with a notebook of the stats maths explained plainly.

---

## Optimizely (Web Experimentation & Feature Experimentation)
**Refresh:** Web Experimentation (snippet, visual editor, pages/events/audiences); **Feature Experimentation** (flags, rules, variations, SDKs, datafile); Stats Engine (sequential testing with false discovery rate control); Edge delivery; warehouse-native analytics; the agent platform (formerly Opal) experimentation agents.
**Lab:** Implement a feature flag with an Optimizely SDK (or GrowthBook as a stand-in) in a Node/Next.js app, with user bucketing by ID and a decision event.
**GitHub demo:** `feature-flag-rollout-demo`: progressive rollout 10%→50%→100% plus a kill switch.

**Top 10 Q&A**
1. **Web vs Feature Experimentation?** Web is client-side, marketer-led, visual edits. Feature is developer-led flags and server/app experiments via SDKs.
2. **What's the datafile?** A JSON config of flags, rules and audiences that SDKs cache locally, so decisions are made in-process with no network call per decision.
3. **How does bucketing work?** A deterministic hash (MurmurHash) of user ID + experiment ID maps users consistently to variations.
4. **What is Stats Engine?** Optimizely's sequential testing approach. You can check results at any time without inflating false positives.
5. **How do you avoid flicker?** Load the snippet synchronously in `<head>`, use edge delivery or server-side, and keep the snippet lean.
6. **How do audiences work?** Through rules on attributes (location, device, custom attributes) or CDP-synced segments.
7. **Mutually exclusive experiments?** Use exclusion groups so a user only sees one experiment in the group.
8. **Where do results go?** To Optimizely results pages, plus raw events exported to the warehouse, or warehouse-native analysis.
9. **Common pitfalls?** Peeking (under classical stats), SRM, too many metrics, and tests with no hypothesis.
10. **How does AI fit in 2026?** Agents generate test ideas, variations and summaries, and analyse results inside Optimizely One.

## Adobe Target
**Refresh:** Activity types (A/B, Experience Targeting, Multivariate, **Auto-Allocate**, **Auto-Target**, Automated Personalisation, Recommendations); Visual Experience Composer vs form-based; Web SDK / at.js; Analytics for Target (A4T); **server-side Delivery API** and on-device decisioning; RTCDP audiences.
**Lab:** Without a licence, build a mock "decisioning" proxy that mimics the Target Delivery API request/response shape from Adobe's docs, and document A4T data flow in a diagram.
**GitHub demo:** `adobe-target-architecture-brief`: Web SDK flow, on-device decisioning diagram and request samples.

**Top 10 Q&A**
1. **A/B vs Auto-Allocate vs Auto-Target?** A/B splits traffic evenly. Auto-Allocate shifts traffic to the winner (multi-armed bandit). Auto-Target uses ML to give each visitor their best experience.
2. **What is A4T?** Analytics for Target: Adobe Analytics becomes the reporting source for Target activities, giving one set of metrics.
3. **VEC vs form-based composer?** VEC is visual WYSIWYG on web pages. Form-based suits JSON offers, apps and server-side.
4. **Web SDK vs at.js?** Web SDK (alloy.js) is the unified Edge Network library for all Adobe apps. at.js is the legacy Target-only library.
5. **What is on-device decisioning?** The SDK downloads rule artefacts and decides locally with near-zero latency, for eligible activity types.
6. **How do RTCDP audiences reach Target?** Through edge segmentation and the Target destination: audiences available in the same-page or next-page hit.
7. **What are Target Recommendations?** Algorithm-driven product or content recs fed by a catalogue feed and behaviour.
8. **Flicker handling?** Prehiding snippet, async load, and server-side/hybrid personalisation.
9. **Profile scripts?** Small JS snippets that compute visitor attributes on Target's profile for targeting.
10. **Typical implementation issues?** Duplicate libraries, missing mbox/decision scopes, consent not gating Target, and A4T stitching errors.

## VWO (Visual Website Optimizer)
**Refresh:** VWO Testing (A/B, split URL, multivariate), Insights (heatmaps, session recordings, surveys), Personalize, FullStack (server-side SDKs), Bayesian stats engine (SmartStats), free starter plan.
**Lab:** Install VWO's free plan on a demo site, run a CTA test with a goal and screenshot the results; add a heatmap.
**GitHub demo:** Part of `experimentation-three-ways` (client-side leg).

**Top 10 Q&A**
1. **What is VWO?** An experimentation and CRO platform: testing, behaviour insights and personalisation.
2. **Stats approach?** Bayesian (SmartStats): probability to beat baseline and expected loss.
3. **Split URL vs A/B?** Split URL redirects to different URLs (e.g. redesigned pages). A/B modifies the same page.
4. **FullStack?** Server-side SDKs for feature flags and experiments in apps/backends.
5. **Insights' role?** Heatmaps, recordings and surveys that generate hypotheses.
6. **Flicker mitigation?** VWO's SmartCode with a settings tolerance and async/sync options.
7. **Integrations?** GA4, data layers, CDPs and CMSs. Variation data can be pushed to analytics.
8. **Who buys VWO?** Mid-market e-commerce and SaaS CRO teams.
9. **Pricing basis?** Monthly tracked users (MTUs) by product tier.
10. **Compared with Optimizely?** VWO is easier and cheaper for CRO. Optimizely is deeper on enterprise, server-side and DXP integration.

## AB Tasty
**Refresh:** Experience Optimisation (client-side tests, personalisation, widgets), Feature Experimentation & Rollouts (formerly Flagship), EmotionsAI, Recommendations & Merchandising (via Epoq acquisition), French-HQ / EU data residency.
**Lab:** Map AB Tasty concepts to GrowthBook equivalents and run the server-side leg of the category lab.
**GitHub demo:** Comparison table in `experimentation-three-ways/README.md`.

**Top 10 Q&A**
1. **What is AB Tasty?** An EU-based experimentation and personalisation platform for client-side and server-side testing.
2. **What's EmotionsAI?** Visitor segmentation by emotional needs (inferred behaviour) for personalisation.
3. **Feature Experimentation product?** Server-side flags and rollouts (formerly Flagship) with SDKs.
4. **Why EU buyers like it?** EU data hosting and GDPR alignment, plus a strong services team.
5. **Widgets?** Prebuilt UI components (banners, countdowns, social proof) deployable without devs.
6. **Stats?** Bayesian approach with reliability indicators.
7. **Integrations?** GA4, Adobe Analytics, Contentsquare, CDPs, and tag managers.
8. **Recommendations?** AI product recommendations and search merchandising for e-commerce.
9. **Typical use cases?** Checkout optimisation, promotions personalisation, feature rollouts.
10. **Main competitors?** Optimizely, VWO, Kameleoon and Dynamic Yield.

## Oracle Maxymiser (legacy, end of life)
**Refresh:** Know the story. Maxymiser was a client-side testing and personalisation tool (UK-born, acquired by Oracle 2015). Oracle ended the service on **31 May 2024**.
**Lab:** None; write a "migration from Maxymiser" playbook (inventory campaigns → map to new tool → rebuild → validate KPIs).
**GitHub demo:** `docs/legacy-migrations.md` entry.

**Top 10 Q&A**
1. **Is Maxymiser still available?** No. Oracle end-of-lifed it on 31 May 2024.
2. **What did it do?** A/B and multivariate testing, personalisation and product recommendations via a client-side tag.
3. **Where did clients go?** Mostly Optimizely, Adobe Target, Dynamic Yield, VWO, AB Tasty and Kameleoon.
4. **How do you run a migration?** Audit live campaigns, decommission dead tests, map audiences and goals, rebuild priority tests, and run A/A tests to baseline.
5. **What data to preserve?** Historical results summaries and learnings (the test library) for institutional memory.
6. **Tagging clean-up?** Remove the Maxymiser tag from the TMS and the consent categories.
7. **What did Maxymiser integrate with?** Oracle Eloqua, Oracle Infinity analytics, and the Oracle CX stack.
8. **Lesson for SAs?** Assess vendor viability and portability (export, open standards) during selection.
9. **How did it handle MVT?** With a full and partial factorial design and an "element influence" report.
10. **How to talk about it in interviews?** As experience in enterprise experimentation, transferable to any modern platform, and ideally with a migration story.
