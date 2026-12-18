/* =====================================================================
   ESP Lab: solutions (T-SQL, SQL Server 2022)
   Questions are in exercises.md. Try them yourself first!
   Each solution starts with a "-- Qnn" marker (used by scripts/verify.py).
   "Today" for the dataset is 2026-11-30.
   ===================================================================== */
USE esp_lab;
GO

-- Q01 Contacts per brand, with the brand's ESP
SELECT b.name AS brand, p.name AS esp, COUNT(*) AS contacts
FROM dbo.contacts c
JOIN dbo.brands b    ON b.brand_id = c.brand_id
JOIN dbo.providers p ON p.provider_id = b.provider_id
GROUP BY b.name, p.name
ORDER BY contacts DESC;
GO

-- Q02 Each ESP with its number of brands and the sectors they serve
SELECT p.name AS esp,
       COUNT(*) AS brands,
       STRING_AGG(b.sector, ', ') WITHIN GROUP (ORDER BY b.sector) AS sectors
FROM dbo.providers p
JOIN dbo.brands b ON b.provider_id = p.provider_id
GROUP BY p.name
ORDER BY p.name;
GO

-- Q03 New contacts in the last 90 days (to 2026-11-30) by acquisition source
SELECT source, COUNT(*) AS new_contacts
FROM dbo.contacts
WHERE created_at >= DATEADD(day, -90, CAST('2026-11-30' AS DATETIME2))
GROUP BY source
ORDER BY new_contacts DESC;
GO

-- Q04 Contacts with no first name, per brand (personalisation risk)
SELECT b.name AS brand,
       SUM(CASE WHEN c.first_name IS NULL OR c.first_name = '' THEN 1 ELSE 0 END) AS missing_first_name,
       COUNT(*) AS contacts
FROM dbo.contacts c
JOIN dbo.brands b ON b.brand_id = c.brand_id
GROUP BY b.name
ORDER BY missing_first_name DESC, brand;
GO

-- Q05 Email opt-in rate per brand
SELECT b.name AS brand,
       CAST(100.0 * SUM(CASE WHEN cs.status = 'opted_in' THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,1)) AS email_optin_pct
FROM dbo.consents cs
JOIN dbo.contacts c ON c.contact_id = cs.contact_id
JOIN dbo.brands b   ON b.brand_id = c.brand_id
WHERE cs.channel = 'email'
GROUP BY b.name
ORDER BY email_optin_pct DESC;
GO

-- Q06 Campaign mix: count by brand, channel and type
SELECT b.name AS brand, cp.channel, cp.campaign_type, COUNT(*) AS campaigns
FROM dbo.campaigns cp
JOIN dbo.brands b ON b.brand_id = cp.brand_id
GROUP BY b.name, cp.channel, cp.campaign_type
ORDER BY brand, channel, campaign_type;
GO

-- Q07 Delivery funnel per campaign
SELECT cp.campaign_id, cp.name, cp.channel,
       COUNT(DISTINCT s.send_id) AS sends,
       COUNT(DISTINCT CASE WHEN e.event_type = 'delivered' THEN s.send_id END) AS delivered,
       COUNT(DISTINCT CASE WHEN e.event_type = 'bounce'    THEN s.send_id END) AS bounced,
       CAST(100.0 * COUNT(DISTINCT CASE WHEN e.event_type = 'delivered' THEN s.send_id END)
            / NULLIF(COUNT(DISTINCT s.send_id), 0) AS DECIMAL(5,1)) AS delivery_rate_pct
FROM dbo.campaigns cp
JOIN dbo.sends s       ON s.campaign_id = cp.campaign_id
LEFT JOIN dbo.events e ON e.send_id = s.send_id
GROUP BY cp.campaign_id, cp.name, cp.channel
ORDER BY cp.campaign_id;
GO

-- Q08 Email campaigns: unique open rate and unique click-through rate (on delivered)
WITH per_send AS (
    SELECT s.campaign_id, s.send_id,
           MAX(CASE WHEN e.event_type = 'delivered' THEN 1 ELSE 0 END) AS delivered,
           MAX(CASE WHEN e.event_type = 'open'      THEN 1 ELSE 0 END) AS opened,
           MAX(CASE WHEN e.event_type = 'click'     THEN 1 ELSE 0 END) AS clicked
    FROM dbo.sends s
    LEFT JOIN dbo.events e ON e.send_id = s.send_id
    GROUP BY s.campaign_id, s.send_id
)
SELECT cp.campaign_id, cp.name,
       SUM(delivered) AS delivered,
       CAST(100.0 * SUM(opened)  / NULLIF(SUM(delivered), 0) AS DECIMAL(5,1)) AS open_rate_pct,
       CAST(100.0 * SUM(clicked) / NULLIF(SUM(delivered), 0) AS DECIMAL(5,1)) AS ctr_pct
FROM per_send ps
JOIN dbo.campaigns cp ON cp.campaign_id = ps.campaign_id
WHERE cp.channel = 'email'
GROUP BY cp.campaign_id, cp.name
ORDER BY ctr_pct DESC;
GO

-- Q09 Click-to-open rate (unique clicks / unique opens) per email campaign
SELECT cp.campaign_id, cp.name,
       COUNT(DISTINCT CASE WHEN e.event_type = 'open'  THEN e.send_id END) AS unique_opens,
       COUNT(DISTINCT CASE WHEN e.event_type = 'click' THEN e.send_id END) AS unique_clicks,
       CAST(100.0 * COUNT(DISTINCT CASE WHEN e.event_type = 'click' THEN e.send_id END)
            / NULLIF(COUNT(DISTINCT CASE WHEN e.event_type = 'open' THEN e.send_id END), 0) AS DECIMAL(5,1)) AS ctor_pct
FROM dbo.campaigns cp
JOIN dbo.sends s  ON s.campaign_id = cp.campaign_id
JOIN dbo.events e ON e.send_id = s.send_id
WHERE cp.channel = 'email'
GROUP BY cp.campaign_id, cp.name
ORDER BY ctor_pct DESC;
GO

-- Q10 Bounce rate by ESP (deliverability benchmark)
SELECT p.name AS esp,
       COUNT(DISTINCT s.send_id) AS sends,
       CAST(100.0 * COUNT(DISTINCT CASE WHEN e.event_type = 'bounce' THEN s.send_id END)
            / NULLIF(COUNT(DISTINCT s.send_id), 0) AS DECIMAL(5,2)) AS bounce_rate_pct
FROM dbo.sends s
JOIN dbo.campaigns cp  ON cp.campaign_id = s.campaign_id
JOIN dbo.brands b      ON b.brand_id = cp.brand_id
JOIN dbo.providers p   ON p.provider_id = b.provider_id
LEFT JOIN dbo.events e ON e.send_id = s.send_id
GROUP BY p.name
ORDER BY bounce_rate_pct DESC;
GO

-- Q11 Contacts who have never been sent anything, per brand (anti-join)
SELECT b.name AS brand, COUNT(*) AS never_messaged
FROM dbo.contacts c
JOIN dbo.brands b ON b.brand_id = c.brand_id
WHERE NOT EXISTS (SELECT 1 FROM dbo.sends s WHERE s.contact_id = c.contact_id)
GROUP BY b.name
ORDER BY never_messaged DESC;
GO

-- Q12 Duplicate email addresses within a brand (case-insensitive)
SELECT c.brand_id, LOWER(c.email) AS email_normalised, COUNT(*) AS records,
       MIN(c.contact_id) AS first_contact_id, MAX(c.contact_id) AS last_contact_id
FROM dbo.contacts c
GROUP BY c.brand_id, LOWER(c.email)
HAVING COUNT(*) > 1
ORDER BY c.brand_id, email_normalised;
GO

-- Q13 Contacts reachable on BOTH email and SMS, per brand
SELECT b.name AS brand, COUNT(*) AS email_and_sms
FROM dbo.contacts c
JOIN dbo.brands b ON b.brand_id = c.brand_id
WHERE EXISTS (SELECT 1 FROM dbo.consents x WHERE x.contact_id = c.contact_id AND x.channel = 'email' AND x.status = 'opted_in')
  AND EXISTS (SELECT 1 FROM dbo.consents x WHERE x.contact_id = c.contact_id AND x.channel = 'sms'   AND x.status = 'opted_in')
GROUP BY b.name
ORDER BY email_and_sms DESC;
GO

-- Q14 Revenue per brand split into campaign-attributed vs other
SELECT b.name AS brand,
       SUM(o.revenue_gbp) AS total_revenue,
       SUM(CASE WHEN o.attributed_campaign_id IS NOT NULL THEN o.revenue_gbp ELSE 0 END) AS attributed_revenue,
       CAST(100.0 * SUM(CASE WHEN o.attributed_campaign_id IS NOT NULL THEN o.revenue_gbp ELSE 0 END)
            / SUM(o.revenue_gbp) AS DECIMAL(5,1)) AS attributed_pct
FROM dbo.orders o
JOIN dbo.contacts c ON c.contact_id = o.contact_id
JOIN dbo.brands b   ON b.brand_id = c.brand_id
GROUP BY b.name
ORDER BY total_revenue DESC;
GO

-- Q15 Top 10 campaigns by attributed revenue, with revenue per send
WITH rev AS (
    SELECT attributed_campaign_id AS campaign_id, SUM(revenue_gbp) AS revenue, COUNT(*) AS orders
    FROM dbo.orders WHERE attributed_campaign_id IS NOT NULL
    GROUP BY attributed_campaign_id
), snd AS (
    SELECT campaign_id, COUNT(*) AS sends FROM dbo.sends GROUP BY campaign_id
)
SELECT TOP 10 cp.campaign_id, cp.name, cp.channel, rev.orders, rev.revenue,
       CAST(rev.revenue / NULLIF(snd.sends, 0) AS DECIMAL(8,2)) AS revenue_per_send
FROM rev
JOIN dbo.campaigns cp ON cp.campaign_id = rev.campaign_id
JOIN snd              ON snd.campaign_id = rev.campaign_id
ORDER BY rev.revenue DESC;
GO

-- Q16 Rank each brand's campaigns by unique CTR (window function)
WITH ctr AS (
    SELECT cp.brand_id, cp.campaign_id, cp.name,
           1.0 * COUNT(DISTINCT CASE WHEN e.event_type = 'click' THEN s.send_id END)
               / NULLIF(COUNT(DISTINCT s.send_id), 0) AS ctr
    FROM dbo.campaigns cp
    JOIN dbo.sends s       ON s.campaign_id = cp.campaign_id
    LEFT JOIN dbo.events e ON e.send_id = s.send_id
    GROUP BY cp.brand_id, cp.campaign_id, cp.name
)
SELECT brand_id, campaign_id, name,
       CAST(100 * ctr AS DECIMAL(5,1)) AS ctr_pct,
       RANK() OVER (PARTITION BY brand_id ORDER BY ctr DESC) AS rank_in_brand
FROM ctr
ORDER BY brand_id, rank_in_brand;
GO

-- Q17 Days from sign-up to first order (buyers only), averaged by acquisition source
WITH first_order AS (
    SELECT contact_id, MIN(order_at) AS first_order_at
    FROM dbo.orders GROUP BY contact_id
)
SELECT c.source,
       COUNT(*) AS buyers,
       AVG(1.0 * DATEDIFF(day, c.created_at, f.first_order_at)) AS avg_days_to_first_order
FROM dbo.contacts c
JOIN first_order f ON f.contact_id = c.contact_id
GROUP BY c.source
ORDER BY avg_days_to_first_order;
GO

-- Q18 Monthly revenue and running total per brand
WITH monthly AS (
    SELECT c.brand_id,
           DATEFROMPARTS(YEAR(o.order_at), MONTH(o.order_at), 1) AS month_start,
           SUM(o.revenue_gbp) AS revenue
    FROM dbo.orders o
    JOIN dbo.contacts c ON c.contact_id = o.contact_id
    WHERE o.order_at >= '2026-01-01'
    GROUP BY c.brand_id, DATEFROMPARTS(YEAR(o.order_at), MONTH(o.order_at), 1)
)
SELECT brand_id, month_start, revenue,
       SUM(revenue) OVER (PARTITION BY brand_id ORDER BY month_start
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_revenue
FROM monthly
ORDER BY brand_id, month_start;
GO

-- Q19 RFM scores (1-5) for every buyer, as of 2026-11-30
WITH base AS (
    SELECT contact_id,
           DATEDIFF(day, MAX(order_at), CAST('2026-11-30' AS DATETIME2)) AS recency_days,
           COUNT(*) AS frequency,
           SUM(revenue_gbp) AS monetary
    FROM dbo.orders GROUP BY contact_id
)
SELECT contact_id, recency_days, frequency, monetary,
       6 - NTILE(5) OVER (ORDER BY recency_days) AS r_score,  -- most recent = 5
       NTILE(5) OVER (ORDER BY frequency)        AS f_score,
       NTILE(5) OVER (ORDER BY monetary)         AS m_score
FROM base
ORDER BY monetary DESC, contact_id;
GO

-- Q20 Repeat purchase rate per brand
WITH buyer AS (
    SELECT c.brand_id, o.contact_id, COUNT(*) AS orders
    FROM dbo.orders o JOIN dbo.contacts c ON c.contact_id = o.contact_id
    GROUP BY c.brand_id, o.contact_id
)
SELECT b.name AS brand, COUNT(*) AS buyers,
       SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) AS repeat_buyers,
       CAST(100.0 * SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) / COUNT(*) AS DECIMAL(5,1)) AS repeat_rate_pct
FROM buyer JOIN dbo.brands b ON b.brand_id = buyer.brand_id
GROUP BY b.name
ORDER BY repeat_rate_pct DESC;
GO

-- Q21 Average days between consecutive orders per brand (LAG)
WITH gaps AS (
    SELECT c.brand_id,
           DATEDIFF(day, LAG(o.order_at) OVER (PARTITION BY o.contact_id ORDER BY o.order_at), o.order_at) AS gap_days
    FROM dbo.orders o JOIN dbo.contacts c ON c.contact_id = o.contact_id
)
SELECT brand_id, COUNT(gap_days) AS repeat_orders, AVG(1.0 * gap_days) AS avg_days_between_orders
FROM gaps
WHERE gap_days IS NOT NULL
GROUP BY brand_id
ORDER BY avg_days_between_orders;
GO

-- Q22 Average minutes from send to first click, per channel
WITH first_click AS (
    SELECT e.send_id, MIN(e.event_at) AS first_click_at
    FROM dbo.events e WHERE e.event_type = 'click' GROUP BY e.send_id
)
SELECT cp.channel, COUNT(*) AS clicked_sends,
       AVG(1.0 * DATEDIFF(minute, s.sent_at, fc.first_click_at)) AS avg_minutes_to_click
FROM first_click fc
JOIN dbo.sends s      ON s.send_id = fc.send_id
JOIN dbo.campaigns cp ON cp.campaign_id = s.campaign_id
GROUP BY cp.channel
ORDER BY cp.channel;
GO

-- Q23 Monthly sign-up cohorts (2026): % who ordered within 30 days of signing up
SELECT DATEFROMPARTS(YEAR(c.created_at), MONTH(c.created_at), 1) AS cohort_month,
       COUNT(*) AS signups,
       CAST(100.0 * SUM(CASE WHEN EXISTS (
                SELECT 1 FROM dbo.orders o
                WHERE o.contact_id = c.contact_id
                  AND o.order_at <  DATEADD(day, 30, c.created_at)) THEN 1 ELSE 0 END)
            / COUNT(*) AS DECIMAL(5,1)) AS converted_30d_pct
FROM dbo.contacts c
WHERE c.created_at >= '2026-01-01'
GROUP BY DATEFROMPARTS(YEAR(c.created_at), MONTH(c.created_at), 1)
ORDER BY cohort_month;
GO

-- Q24 Email "sunset" candidates: opted-in contacts, emailed, with no open/click in 90+ days (or ever)
WITH last_engaged AS (
    SELECT s.contact_id, MAX(e.event_at) AS last_engaged_at
    FROM dbo.sends s JOIN dbo.events e ON e.send_id = s.send_id
    WHERE e.event_type IN ('open', 'click')
    GROUP BY s.contact_id
)
SELECT c.brand_id, COUNT(*) AS sunset_candidates
FROM dbo.contacts c
JOIN dbo.consents cs ON cs.contact_id = c.contact_id AND cs.channel = 'email' AND cs.status = 'opted_in'
LEFT JOIN last_engaged le ON le.contact_id = c.contact_id
WHERE EXISTS (SELECT 1 FROM dbo.sends s JOIN dbo.campaigns cp ON cp.campaign_id = s.campaign_id
              WHERE s.contact_id = c.contact_id AND cp.channel = 'email')
  AND (le.last_engaged_at IS NULL OR le.last_engaged_at < DATEADD(day, -90, CAST('2026-11-30' AS DATETIME2)))
GROUP BY c.brand_id
ORDER BY sunset_candidates DESC;
GO

-- Q25 De-duplicate contacts: keep the earliest record per brand + normalised email
WITH ranked AS (
    SELECT c.*, ROW_NUMBER() OVER (PARTITION BY c.brand_id, LOWER(c.email)
                                   ORDER BY c.created_at, c.contact_id) AS rn
    FROM dbo.contacts c
)
SELECT brand_id,
       COUNT(*) AS records,
       SUM(CASE WHEN rn = 1 THEN 1 ELSE 0 END) AS unique_people,
       SUM(CASE WHEN rn > 1 THEN 1 ELSE 0 END) AS duplicates_to_merge
FROM ranked
GROUP BY brand_id
ORDER BY brand_id;
GO

-- Q26 Pivot: event counts per campaign by event type (conditional aggregation)
SELECT cp.campaign_id, cp.channel,
       SUM(CASE WHEN e.event_type = 'delivered'   THEN 1 ELSE 0 END) AS delivered,
       SUM(CASE WHEN e.event_type = 'open'        THEN 1 ELSE 0 END) AS opens,
       SUM(CASE WHEN e.event_type = 'click'       THEN 1 ELSE 0 END) AS clicks,
       SUM(CASE WHEN e.event_type = 'bounce'      THEN 1 ELSE 0 END) AS bounces,
       SUM(CASE WHEN e.event_type = 'unsubscribe' THEN 1 ELSE 0 END) AS unsubscribes,
       SUM(CASE WHEN e.event_type = 'complaint'   THEN 1 ELSE 0 END) AS complaints
FROM dbo.campaigns cp
JOIN dbo.sends s  ON s.campaign_id = cp.campaign_id
JOIN dbo.events e ON e.send_id = s.send_id
GROUP BY cp.campaign_id, cp.channel
ORDER BY cp.campaign_id;
GO

-- Q27 Retargeting audience: clicked in the last 30 days but no order within 7 days of the click
WITH clicks AS (
    SELECT s.contact_id, MAX(e.event_at) AS last_click_at
    FROM dbo.events e JOIN dbo.sends s ON s.send_id = e.send_id
    WHERE e.event_type = 'click'
      AND e.event_at >= DATEADD(day, -30, CAST('2026-11-30' AS DATETIME2))
    GROUP BY s.contact_id
)
SELECT c.brand_id, COUNT(*) AS clicked_no_purchase
FROM clicks k
JOIN dbo.contacts c ON c.contact_id = k.contact_id
WHERE NOT EXISTS (SELECT 1 FROM dbo.orders o
                  WHERE o.contact_id = k.contact_id
                    AND o.order_at BETWEEN k.last_click_at AND DATEADD(day, 7, k.last_click_at))
GROUP BY c.brand_id
ORDER BY clicked_no_purchase DESC;
GO

-- Q28 Data-quality report: one row per check
SELECT 'emails not lower-case' AS check_name, COUNT(*) AS failures FROM dbo.contacts WHERE email <> LOWER(email) COLLATE Latin1_General_CS_AS
UNION ALL
SELECT 'missing first name', COUNT(*) FROM dbo.contacts WHERE first_name IS NULL OR first_name = ''
UNION ALL
SELECT 'duplicate email within brand', COUNT(*) FROM (
    SELECT brand_id, LOWER(email) AS e FROM dbo.contacts GROUP BY brand_id, LOWER(email) HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'order before contact created', COUNT(*) FROM dbo.orders o JOIN dbo.contacts c ON c.contact_id = o.contact_id WHERE o.order_at < c.created_at
UNION ALL
SELECT 'sent without opt-in', COUNT(*) FROM dbo.sends s
    JOIN dbo.campaigns cp ON cp.campaign_id = s.campaign_id
    LEFT JOIN dbo.consents cs ON cs.contact_id = s.contact_id AND cs.channel = cp.channel
    WHERE cs.status IS NULL OR cs.status <> 'opted_in';
GO

-- Q29 Create a reusable KPI view, then query it
CREATE OR ALTER VIEW dbo.vw_campaign_kpis AS
SELECT cp.campaign_id, cp.brand_id, cp.channel, cp.sent_at,
       COUNT(DISTINCT s.send_id) AS sends,
       COUNT(DISTINCT CASE WHEN e.event_type = 'delivered' THEN s.send_id END) AS delivered,
       COUNT(DISTINCT CASE WHEN e.event_type = 'click'     THEN s.send_id END) AS clickers
FROM dbo.campaigns cp
JOIN dbo.sends s       ON s.campaign_id = cp.campaign_id
LEFT JOIN dbo.events e ON e.send_id = s.send_id
GROUP BY cp.campaign_id, cp.brand_id, cp.channel, cp.sent_at;
GO
SELECT channel, SUM(sends) AS sends, SUM(clickers) AS clickers,
       CAST(100.0 * SUM(clickers) / NULLIF(SUM(delivered), 0) AS DECIMAL(5,2)) AS ctr_pct
FROM dbo.vw_campaign_kpis
GROUP BY channel
ORDER BY channel;
GO

-- Q30 Sargable date filter: November 2026 revenue (no functions wrapped round order_at)
SELECT COUNT(*) AS orders, SUM(revenue_gbp) AS revenue
FROM dbo.orders
WHERE order_at >= '2026-11-01' AND order_at < '2026-12-01';
GO
