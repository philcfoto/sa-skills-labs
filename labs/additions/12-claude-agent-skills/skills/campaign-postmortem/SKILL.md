---
name: campaign-postmortem
description: Write a one-page post-mortem for an email or SMS campaign from ESP Lab data (sends, opens, clicks, attributed revenue, consent). Use when asked to review, explain or write up how a campaign performed.
---

# Campaign post-mortem

Produce a one-page post-mortem a CRM lead can read in two minutes.

## Steps
1. Identify the brand and campaign. If only a brand is given, use the top campaign by attributed revenue.
2. Run `python scripts/campaign_stats.py --brand <id> [--campaign <id>]` from this skill's folder. It prints JSON with delivery, unique open rate, click rate, click-to-open rate and attributed revenue, plus the brand's median for comparison.
3. Write the post-mortem using the template below. Every number must come from the script output.
4. If the click-to-open rate is below the brand median, suggest one creative test; if delivery rate is below 95%, flag list hygiene first. Recommend at most two actions.

## Template
```
# <Campaign name>: post-mortem
**Verdict:** <one sentence: worked / didn't / mixed, and why>

| Metric | Campaign | Brand median |
|---|---|---|
| Delivery rate | | |
| Unique open rate | | |
| Click-to-open rate | | |
| Attributed revenue | | |

**What drove it:** 2–3 bullets
**Next time:** 1–2 actions, each with the metric it should move
**Caveats:** open rates are inflated by Apple Mail Privacy Protection; attribution is last-click within the ESP
```

## Rules
- Never output email addresses or names of contacts.
- Say "attributed" revenue, never "generated".
