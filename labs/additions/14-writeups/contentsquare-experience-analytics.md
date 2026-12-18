# Contentsquare: experience analytics briefing (skill 17)

> Written as a pre-sales briefing: what it is, where it fits next to the tools on my CV, and how I'd position it. Facts checked December 2026; verify before quoting.

## What it is
A digital experience analytics platform: zone-based heatmaps, journey analysis, session replay, product analytics, voice of customer and experience monitoring, with AI on top.

- **Hotjar** (acquired 2021) and **Heap** (acquired 2023) are no longer side-by-side products; they have been merged into the one Contentsquare platform, giving it reach from SMB (Hotjar) to product teams (Heap) to enterprise (Contentsquare).
- **AI:** *Sense*, including the **Sense Analyst** agent that proactively looks for friction and revenue opportunities, plus an **MCP server** so insights can be pulled into AI tools like Claude.
- 2026 additions worth knowing: measurement of **LLM/AI-referred traffic**, conversation intelligence (from the Loris AI deal), and a **Klaviyo partnership** linking on-site behaviour to messaging.

## Where it sits in a stack I've built
| Question | Tool family | Example |
|---|---|---|
| *What* happened (counts, funnels, attribution) | Web/product analytics | GA4, Adobe Analytics/CJA, Amplitude |
| *Why* it happened (behaviour on the page) | **Experience analytics** | **Contentsquare**, FullStory, Quantum Metric, Glassbox |
| *Is it up and fast* | Synthetic + RUM | RapidSpike, Datadog, mPulse |
| *What to do next* | Experimentation | Optimizely, Adobe Target, AB Tasty |

## Integration patterns I'd design
1. **Tag:** one Contentsquare tag via the TMS, gated by the CMP (analytics purpose). Mask PII fields in replay by default.
2. **Experiment context:** push variant IDs from Optimizely/Target or the edge worker (lab 11) so zones and journeys can be split by variant.
3. **Errors and speed:** combine with monitoring so a JS error or slow API on checkout can be tied to revenue lost.
4. **Activation:** export frustrated-session segments to the ESP (e.g. Klaviyo) for service recovery, respecting consent.
5. **AI workflow:** connect the Contentsquare MCP server alongside the repo's martech MCP server so an analyst agent can ask *what* (warehouse) and *why* (experience data) in one conversation.

## Discovery questions
- Which journeys carry the most revenue, and where do you lose people today?
- Who owns CRO vs product analytics: one team or two? (affects Contentsquare vs Heap-style usage)
- What PII masking and consent rules apply to session replay in your markets?
- How will insights reach the test backlog: manual, Jira integration, or agent?

## Competitive framing
- **vs FullStory:** both strong on replay and frustration signals; Contentsquare leads on zone-level revenue attribution and now spans SMB to enterprise.
- **vs Quantum Metric / Glassbox:** frequent in financial services and telco; Glassbox emphasises compliance-grade capture.
- **vs Amplitude:** event-first product analytics; Amplitude positions against Contentsquare's session-first approach.

## Sources
- Contentsquare: [Hotjar joins Contentsquare](https://contentsquare.com/de-de/hotjar), [Heap joins Contentsquare](https://www.contentsquare.com/blog/contentsquare-acquires-heap/), [How Contentsquare is transforming analytics](https://contentsquare.com/press/how-contentsquare-is-transforming-analytics/)
- CX Today, [Contentsquare is building a single layer for AI-powered customer analytics](https://www.cxtoday.com/customer-analytics-intelligence/contentsquare-is-building-a-single-layer-for-ai-powered-customer-analytics/) (July 2026)
