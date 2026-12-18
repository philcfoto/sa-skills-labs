-- GA4 → BigQuery export cookbook
-- Runs against Google's public sample: bigquery-public-data.ga4_obfuscated_sample_ecommerce
-- (free within the BigQuery sandbox's 1 TB/month query allowance). Always filter _TABLE_SUFFIX to limit bytes scanned.

-- 1. Daily users, sessions and purchases (event_params is a repeated record: UNNEST it)
SELECT
  PARSE_DATE('%Y%m%d', event_date) AS day,
  COUNT(DISTINCT user_pseudo_id) AS users,
  COUNT(DISTINCT CONCAT(user_pseudo_id, CAST((SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id') AS STRING))) AS sessions,
  COUNTIF(event_name = 'purchase') AS purchases
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20210101' AND '20210131'
GROUP BY day
ORDER BY day;

-- 2. E-commerce funnel: view_item → add_to_cart → begin_checkout → purchase (users reaching each step)
WITH steps AS (
  SELECT
    user_pseudo_id,
    MAX(IF(event_name = 'view_item', 1, 0)) AS viewed,
    MAX(IF(event_name = 'add_to_cart', 1, 0)) AS added,
    MAX(IF(event_name = 'begin_checkout', 1, 0)) AS checkout,
    MAX(IF(event_name = 'purchase', 1, 0)) AS purchased
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20210101' AND '20210131'
  GROUP BY user_pseudo_id
)
SELECT
  SUM(viewed) AS view_item,
  SUM(added) AS add_to_cart,
  SUM(checkout) AS begin_checkout,
  SUM(purchased) AS purchase,
  SAFE_DIVIDE(SUM(purchased), SUM(viewed)) AS view_to_purchase_rate
FROM steps;

-- 3. Revenue by first-touch traffic source (traffic_source = user's first acquisition)
SELECT
  traffic_source.source,
  traffic_source.medium,
  COUNT(DISTINCT user_pseudo_id) AS users,
  SUM(ecommerce.purchase_revenue_in_usd) AS revenue_usd
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20210101' AND '20210131'
  AND event_name = 'purchase'
GROUP BY 1, 2
ORDER BY revenue_usd DESC
LIMIT 20;

-- 4. Item-level performance (items is a repeated record)
SELECT
  item.item_name,
  SUM(item.quantity) AS units,
  SUM(item.item_revenue_in_usd) AS item_revenue_usd
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`,
  UNNEST(items) AS item
WHERE _TABLE_SUFFIX BETWEEN '20210101' AND '20210131'
  AND event_name = 'purchase'
GROUP BY item.item_name
ORDER BY item_revenue_usd DESC
LIMIT 20;

-- 5. Cart abandoners in the last 7 days of the sample: an activation audience
SELECT user_pseudo_id
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20210125' AND '20210131'
GROUP BY user_pseudo_id
HAVING COUNTIF(event_name = 'add_to_cart') > 0 AND COUNTIF(event_name = 'purchase') = 0;
