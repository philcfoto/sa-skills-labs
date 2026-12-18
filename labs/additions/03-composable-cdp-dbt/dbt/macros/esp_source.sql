{#
  Warehouse-portable source:
   - DuckDB (local lab): read the ESP Lab CSV directly
   - Snowflake / BigQuery: read the raw table that an ELT tool (Fivetran, Airbyte, RudderStack) landed
#}
{% macro esp_source(table_name) -%}
  {%- if target.type == 'duckdb' -%}
    read_csv_auto('{{ var("esp_data_path") }}/{{ table_name }}.csv', header = true)
  {%- else -%}
    {{ source('esp_raw', table_name) }}
  {%- endif -%}
{%- endmacro %}

{# Days between two timestamps, portable across the three warehouses. #}
{% macro days_between(start_ts, end_ts) -%}
  {%- if target.type == 'bigquery' -%}
    date_diff(cast({{ end_ts }} as date), cast({{ start_ts }} as date), day)
  {%- else -%}
    datediff('day', cast({{ start_ts }} as date), cast({{ end_ts }} as date))
  {%- endif -%}
{%- endmacro %}
