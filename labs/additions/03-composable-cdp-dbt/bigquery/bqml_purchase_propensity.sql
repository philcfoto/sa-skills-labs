-- BigQuery ML: purchase propensity from GA4 behaviour, with no data leaving the warehouse.
-- Replace `my_project.cdp_ml` with a dataset you own (BigQuery sandbox works).

-- 1. Features per user from January, label = purchased in February
CREATE OR REPLACE TABLE `my_project.cdp_ml.training` AS
WITH jan AS (
  SELECT
    user_pseudo_id,
    COUNTIF(event_name = 'page_view') AS page_views,
    COUNTIF(event_name = 'view_item') AS item_views,
    COUNTIF(event_name = 'add_to_cart') AS add_to_carts,
    COUNT(DISTINCT event_date) AS active_days,
    ANY_VALUE(device.category) AS device_category,
    ANY_VALUE(geo.country) AS country
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20210101' AND '20210131'
  GROUP BY user_pseudo_id
),
feb AS (
  SELECT DISTINCT user_pseudo_id
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20210201' AND '20210228'
    AND event_name = 'purchase'
)
SELECT jan.*, IF(feb.user_pseudo_id IS NULL, 0, 1) AS purchased_next_month
FROM jan
LEFT JOIN feb USING (user_pseudo_id);

-- 2. Train a logistic regression (class weights handle the rare positive class)
CREATE OR REPLACE MODEL `my_project.cdp_ml.purchase_propensity`
OPTIONS (
  model_type = 'LOGISTIC_REG',
  input_label_cols = ['purchased_next_month'],
  auto_class_weights = TRUE,
  data_split_method = 'RANDOM',
  data_split_eval_fraction = 0.2
) AS
SELECT * EXCEPT (user_pseudo_id)
FROM `my_project.cdp_ml.training`;

-- 3. Evaluate (precision, recall, ROC AUC)
SELECT * FROM ML.EVALUATE(MODEL `my_project.cdp_ml.purchase_propensity`);

-- 4. Score and take the top decile as an audience for activation
SELECT user_pseudo_id, prob AS purchase_probability
FROM ML.PREDICT(MODEL `my_project.cdp_ml.purchase_propensity`, (SELECT * FROM `my_project.cdp_ml.training`)),
  UNNEST(predicted_purchased_next_month_probs)
WHERE label = 1
QUALIFY NTILE(10) OVER (ORDER BY prob DESC) = 1;
