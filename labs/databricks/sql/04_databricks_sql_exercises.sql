-- Databricks SQL exercises on the gold/silver tables. Run in the SQL editor on the 2X-Small
-- Free Edition warehouse. Replace esp_lab with your catalog. Each answer is below its question.

USE CATALOG esp_lab;

-- Q1. Best campaign per brand by revenue per send (QUALIFY filters on a window function)
SELECT brand, name, channel, revenue_per_send
FROM esp_gold.campaign_performance
QUALIFY ROW_NUMBER() OVER (PARTITION BY brand ORDER BY revenue_per_send DESC) = 1;

-- Q2. Email funnel by brand with GROUP BY ALL
SELECT brand, SUM(sends) AS sends, SUM(delivered) AS delivered, SUM(unique_opens) AS opens,
       SUM(unique_clicks) AS clicks, try_divide(SUM(unique_clicks), SUM(delivered)) AS ctr
FROM esp_gold.campaign_performance WHERE channel = 'email'
GROUP BY ALL ORDER BY ctr DESC;

-- Q3. Monthly revenue with a running total and month-on-month change
WITH m AS (
  SELECT date_trunc('MONTH', order_at) AS month, SUM(revenue_gbp) AS revenue
  FROM esp_silver.orders GROUP BY ALL)
SELECT month, revenue,
       SUM(revenue) OVER (ORDER BY month) AS running_total,
       revenue - LAG(revenue) OVER (ORDER BY month) AS mom_change
FROM m ORDER BY month;

-- Q4. Contacts who opened but never clicked (anti join)
SELECT DISTINCT s.contact_id
FROM esp_silver.sends s JOIN esp_silver.events e ON e.send_id = s.send_id AND e.event_type = 'open'
LEFT ANTI JOIN (SELECT s2.contact_id FROM esp_silver.sends s2
                JOIN esp_silver.events e2 ON e2.send_id = s2.send_id AND e2.event_type = 'click') c
  ON c.contact_id = s.contact_id;

-- Q5. Consent pivot per brand
SELECT * FROM (
  SELECT c.brand_id, k.channel, k.status
  FROM esp_silver.consents_current k JOIN esp_silver.contacts c USING (contact_id))
PIVOT (COUNT(*) FOR status IN ('opted_in', 'opted_out', 'unknown'))
ORDER BY brand_id, channel;

-- Q6. Time travel: how many contacts did we have before yesterday's MERGE?
DESCRIBE HISTORY esp_silver.contacts;
SELECT COUNT(*) FROM esp_silver.contacts VERSION AS OF 0;
SELECT * FROM table_changes('esp_silver.contacts', 1) WHERE _change_type <> 'update_preimage';

-- Q7. Parameterised query (named parameter markers, also used by the Statement Execution API)
SELECT segment, COUNT(*) AS contacts
FROM esp_gold.contact_rfm WHERE brand_id = :brand_id GROUP BY ALL;

-- Q8. AI Functions on serverless: classify campaign names (needs a workspace with AI Functions enabled)
SELECT name, ai_classify(name, ARRAY('promotional', 'lifecycle', 'editorial')) AS intent
FROM (SELECT DISTINCT name FROM esp_gold.campaign_performance) LIMIT 20;

-- Q9. A materialized view that Databricks keeps fresh (Databricks SQL, serverless)
CREATE OR REPLACE MATERIALIZED VIEW esp_gold.mv_brand_daily_revenue AS
SELECT c.brand_id, date(o.order_at) AS day, SUM(o.revenue_gbp) AS revenue
FROM esp_silver.orders o JOIN esp_silver.contacts c USING (contact_id) GROUP BY ALL;

-- Q10. Liquid clustering and maintenance
ALTER TABLE esp_silver.events CLUSTER BY (send_id, event_type);
OPTIMIZE esp_silver.events;
DESCRIBE DETAIL esp_silver.events;
