-- Daily date spine required by the dbt Semantic Layer
{{ config(materialized='table') }}
{% if target.type == 'bigquery' %}
select day as date_day from unnest(generate_date_array('2024-01-01', '2027-12-31')) as day
{% elif target.type == 'snowflake' %}
select dateadd(day, seq4(), '2024-01-01'::date) as date_day from table(generator(rowcount => 1461))
{% else %}
select cast(range as date) as date_day from range(date '2024-01-01', date '2028-01-01', interval 1 day)
{% endif %}
