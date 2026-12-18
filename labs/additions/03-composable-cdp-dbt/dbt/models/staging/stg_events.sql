select
    cast(e.event_id as integer)  as event_id,
    cast(e.send_id as integer)   as send_id,
    cast(s.campaign_id as integer) as campaign_id,
    cast(s.contact_id as integer)  as contact_id,
    lower(e.event_type)          as event_type,
    cast(e.event_at as timestamp) as event_at
from {{ esp_source('events') }} e
join {{ esp_source('sends') }} s on s.send_id = e.send_id
