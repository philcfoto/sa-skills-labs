-- N8 · JSON in the warehouse (DuckDB). Run from labs/json:  python -m duckdb < sql/json_queries.duckdb.sql
-- Each query has a SQL Server (OPENJSON / JSON_VALUE) equivalent in the README.

-- Q1: Schema-on-read: pull typed columns out of a nested order document
SELECT
  split_part(admin_graphql_api_id, '/', 5)        AS order_id,      -- string-safe ID
  CAST(total_price AS DECIMAL(12,2))               AS total_price,   -- string money -> exact DECIMAL
  currency,
  customer.default_address.city                    AS city,
  CAST(created_at AS TIMESTAMPTZ)                  AS created_at
FROM read_json('samples/order_webhook.json', format = 'auto');

-- Q2: Explode line items (one row per array element), like OPENJSON ... CROSS APPLY
SELECT
  split_part(o.admin_graphql_api_id, '/', 5) AS order_id,
  li.sku,
  li.quantity,
  CAST(li.price AS DECIMAL(12,2)) * li.quantity AS line_gross
FROM read_json('samples/order_webhook.json', format = 'auto') AS o,
     UNNEST(o.line_items) AS t(li)
ORDER BY li.sku;

-- Q3: Raw JSON column + path extraction (when you land payloads unparsed into a VARIANT/JSON column)
WITH raw AS (SELECT CAST(content AS JSON) AS doc FROM read_text('samples/order_webhook.json'))
SELECT
  doc ->> '$.name'                         AS order_name,
  doc ->> '$.note_attributes[0].value'     AS fbp,
  json_array_length(doc -> '$.line_items') AS line_count
FROM raw;

-- Q4: NDJSON with bad lines: skip them, then aggregate
SELECT event_name, count(*) AS events, sum(CAST(value AS DECIMAL(12,2))) AS value_gbp
FROM read_json('samples/events.ndjson', format = 'newline_delimited', ignore_errors = true,
               columns = {event_id: 'VARCHAR', event_name: 'VARCHAR', value: 'VARCHAR'})
WHERE event_name IS NOT NULL
GROUP BY event_name
ORDER BY event_name;
