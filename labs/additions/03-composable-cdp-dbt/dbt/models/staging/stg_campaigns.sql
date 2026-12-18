select
    cast(campaign_id as integer) as campaign_id,
    cast(brand_id as integer)    as brand_id,
    name                         as campaign_name,
    lower(channel)               as channel,
    campaign_type,
    cast(sent_at as timestamp)   as sent_at
from {{ esp_source('campaigns') }}
