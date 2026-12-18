# ESP Lab: 30 SQL exercises

The database models four email/SMS service providers (**Adobe Campaign, Acoustic, Dotdigital, Klaviyo**) and eight fictional brands using them. Treat **2026-11-30** as "today".

Solutions are in [`solutions.sql`](solutions.sql) and sample outputs in [`expected_results.md`](expected_results.md). Try each question first.

```mermaid
erDiagram
  providers ||--o{ brands : hosts
  brands ||--o{ contacts : owns
  contacts ||--o{ consents : "per channel"
  brands ||--o{ campaigns : runs
  campaigns ||--o{ sends : produces
  contacts ||--o{ sends : receives
  sends ||--o{ events : generates
  contacts ||--o{ orders : places
  campaigns |o--o{ orders : "attributed to"
```

## Level 1: Foundations (SELECT, JOIN, GROUP BY, CASE)
1. How many contacts does each brand have, and which ESP is it on? Sort by contacts, largest first.
2. For each ESP, how many brands does it serve, and which sectors (as a comma-separated list)?
3. How many contacts joined in the last 90 days, by acquisition source?
4. Per brand, how many contacts have no first name? (Personalisation risk: "Hi ,".)
5. What is the email opt-in rate (%) for each brand?

## Level 2: Campaign reporting (multi-table joins, COUNT DISTINCT, anti-joins)
6. Show the campaign mix: number of campaigns by brand, channel and type.
7. For every campaign, show sends, delivered, bounced and delivery rate %.
8. For email campaigns, calculate the **unique** open rate and unique click-through rate on delivered messages.
9. Calculate the click-to-open rate (CTOR) per email campaign.
10. Which ESP has the highest bounce rate? (Deliverability benchmark.)
11. Per brand, how many contacts have never been sent a message?
12. Find duplicate email addresses within the same brand, ignoring case.
13. Per brand, how many contacts are opted in to **both** email and SMS?
14. Per brand, split revenue into campaign-attributed and other, with attributed %.
15. List the top 10 campaigns by attributed revenue, with revenue per send.

## Level 3: Customer analytics (CTEs, window functions, dates)
16. Rank each brand's campaigns by unique CTR (`RANK() OVER`).
17. For buyers, what is the average number of days from sign-up to first order, by acquisition source?
18. Show monthly revenue per brand for 2026, with a running total.
19. Build **RFM** scores (1–5) for every buyer: recency in days, frequency, monetary.
20. What is the repeat-purchase rate per brand?
21. Using `LAG`, what is the average number of days between consecutive orders per brand?
22. What is the average time in minutes from send to first click, per channel?
23. For monthly sign-up cohorts in 2026, what % ordered within 30 days of signing up?
24. Find email **sunset** candidates: opted in, emailed at least once, and no open/click in the last 90 days (or ever). Count per brand.
25. De-duplicate contacts with `ROW_NUMBER()`, keeping the earliest record per brand and normalised email. Report records, unique people and duplicates per brand.

## Level 4: Solutions Architect scenarios
26. Pivot event counts per campaign into columns (delivered, opens, clicks, bounces, unsubscribes, complaints).
27. Build a **retargeting audience**: contacts who clicked in the last 30 days but didn't order within 7 days of their last click. Count per brand.
28. Write a **data-quality report** with one row per check: non-lower-case emails, missing first names, duplicate emails, orders before contact creation, sends without opt-in.
29. Create a reusable view `vw_campaign_kpis`, then use it to report CTR by channel.
30. Write a **sargable** query for November 2026 order count and revenue, then explain why `WHERE MONTH(order_at) = 11` is slower on a large table. *(Answer: wrapping the column in a function prevents an index seek on `order_at`. Use a half-open range instead.)*

## Talking points this lab gives you
- Unique vs total opens and clicks; why CTOR isolates content performance from deliverability.
- Consent-aware audiences; "sent without opt-in" as a compliance control.
- Deliverability metrics by provider; sunset policies to protect sender reputation.
- RFM, cohorts and repeat rate are the inputs to CDP segments and predictive models.
- Data-quality checks before migrating contacts between ESPs.
