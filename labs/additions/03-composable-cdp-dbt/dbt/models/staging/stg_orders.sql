select
    cast(order_id as integer)                 as order_id,
    cast(contact_id as integer)               as contact_id,
    cast(order_at as timestamp)               as ordered_at,
    cast(revenue_gbp as decimal(12, 2))       as revenue_gbp,
    cast(attributed_campaign_id as integer)   as attributed_campaign_id
from {{ esp_source('orders') }}
