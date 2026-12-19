-- D4: Lakeflow Spark Declarative Pipelines (formerly DLT) version of the medallion, in SQL.
-- Add this file as a source of a pipeline (or deploy with databricks.yml). Set the pipeline's
-- default catalog/schema, and a configuration value `landing` = /Volumes/<catalog>/esp_raw/landing
-- The expectations below are the same rules as src/quality.py (a test keeps them in sync).

-- ---------- bronze: incremental file ingestion (Auto Loader under the hood via read_files + STREAM)
CREATE OR REFRESH STREAMING TABLE bronze_contacts
COMMENT 'Raw contact rows as they landed'
AS SELECT *, _metadata.file_path AS _source_file, current_timestamp() AS _ingested_at
FROM STREAM read_files('${landing}/contacts*.csv', format => 'csv', header => true);

CREATE OR REFRESH STREAMING TABLE bronze_consents
AS SELECT *, _metadata.file_path AS _source_file
FROM STREAM read_files('${landing}/consents*.csv', format => 'csv', header => true);

CREATE OR REFRESH STREAMING TABLE bronze_orders
AS SELECT *, _metadata.file_path AS _source_file
FROM STREAM read_files('${landing}/orders*.csv', format => 'csv', header => true);

CREATE OR REFRESH STREAMING TABLE bronze_events
AS SELECT *, _metadata.file_path AS _source_file
FROM STREAM read_files('${landing}/events*.csv', format => 'csv', header => true);

-- ---------- silver: typed + expectations (bad rows dropped and counted in the pipeline event log)
CREATE OR REFRESH STREAMING TABLE silver_contacts (
  CONSTRAINT valid_contact_id EXPECT (contact_id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT valid_email EXPECT (email RLIKE '^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$') ON VIOLATION DROP ROW,
  CONSTRAINT known_brand EXPECT (brand_id BETWEEN 1 AND 8) ON VIOLATION DROP ROW
)
COMMENT 'Typed contacts; invalid rows dropped'
AS SELECT CAST(contact_id AS BIGINT) AS contact_id, CAST(brand_id AS INT) AS brand_id,
          lower(trim(email)) AS email, initcap(nullif(trim(first_name), '')) AS first_name,
          upper(country) AS country, to_timestamp(created_at) AS created_at, source
FROM STREAM(bronze_contacts);

CREATE OR REFRESH STREAMING TABLE silver_orders (
  CONSTRAINT valid_order_id EXPECT (order_id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT non_negative_revenue EXPECT (revenue_gbp >= 0) ON VIOLATION DROP ROW,
  CONSTRAINT order_has_contact EXPECT (contact_id IS NOT NULL) ON VIOLATION DROP ROW
)
AS SELECT CAST(order_id AS BIGINT) AS order_id, CAST(contact_id AS BIGINT) AS contact_id,
          to_timestamp(order_at) AS order_at, CAST(revenue_gbp AS DECIMAL(12,2)) AS revenue_gbp,
          CAST(attributed_campaign_id AS INT) AS attributed_campaign_id
FROM STREAM(bronze_orders);

CREATE OR REFRESH STREAMING TABLE silver_events (
  CONSTRAINT known_event_type EXPECT (event_type IN ('delivered','open','click','bounce','complaint','unsubscribe')) ON VIOLATION DROP ROW,
  CONSTRAINT event_has_send EXPECT (send_id IS NOT NULL) ON VIOLATION DROP ROW
)
AS SELECT CAST(event_id AS BIGINT) AS event_id, CAST(send_id AS BIGINT) AS send_id,
          lower(event_type) AS event_type, to_timestamp(event_at) AS event_at
FROM STREAM(bronze_events);

-- ---------- consent history as SCD type 2 with AUTO CDC (formerly APPLY CHANGES INTO)
CREATE OR REFRESH STREAMING TABLE silver_consent_history;

CREATE FLOW consent_scd2
AS AUTO CDC INTO silver_consent_history
FROM (SELECT CAST(contact_id AS BIGINT) AS contact_id, channel, status,
             to_timestamp(updated_at) AS updated_at
      FROM STREAM(bronze_consents))
KEYS (contact_id, channel)
SEQUENCE BY updated_at
STORED AS SCD TYPE 2;

-- ---------- gold: materialized views, refreshed incrementally where possible
CREATE OR REFRESH MATERIALIZED VIEW gold_consent_summary
AS SELECT c.brand_id, h.channel, COUNT(*) AS contacts,
          AVG(CAST(h.status = 'opted_in' AS INT)) AS opt_in_rate
FROM silver_consent_history h JOIN silver_contacts c USING (contact_id)
WHERE h.__END_AT IS NULL
GROUP BY ALL;

CREATE OR REFRESH MATERIALIZED VIEW gold_monthly_revenue
AS SELECT date_trunc('MONTH', order_at) AS month, COUNT(*) AS orders, SUM(revenue_gbp) AS revenue_gbp
FROM silver_orders GROUP BY ALL;
