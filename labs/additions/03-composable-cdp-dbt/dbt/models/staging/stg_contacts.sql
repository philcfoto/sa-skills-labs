select
    cast(contact_id as integer)              as contact_id,
    cast(brand_id as integer)                as brand_id,
    lower(trim(email))                       as email,
    first_name,
    upper(country)                           as country,
    cast(created_at as timestamp)            as created_at,
    source                                   as acquisition_source
from {{ esp_source('contacts') }}
