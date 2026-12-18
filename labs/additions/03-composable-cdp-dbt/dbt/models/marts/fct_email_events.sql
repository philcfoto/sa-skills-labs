-- Incremental: on each run only events newer than what is already loaded are processed
{{ config(materialized='incremental', unique_key='event_id', on_schema_change='append_new_columns') }}

select event_id, send_id, campaign_id, contact_id, event_type, event_at
from {{ ref('stg_events') }}
{% if is_incremental() %}
where event_at > (select coalesce(max(event_at), cast('1900-01-01' as timestamp)) from {{ this }})
{% endif %}
