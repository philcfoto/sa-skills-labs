select
    cast(contact_id as integer)   as contact_id,
    lower(channel)                as channel,
    lower(status)                 as status,
    cast(updated_at as timestamp) as updated_at
from {{ esp_source('consents') }}
