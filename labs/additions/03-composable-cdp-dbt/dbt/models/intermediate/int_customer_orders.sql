-- RFM inputs per contact as of a fixed date
select
    contact_id,
    count(*)                                                        as order_count,
    sum(revenue_gbp)                                                as lifetime_revenue_gbp,
    min(ordered_at)                                                 as first_order_at,
    max(ordered_at)                                                 as last_order_at,
    {{ days_between('max(ordered_at)', "cast('" ~ var('as_of_date') ~ "' as timestamp)") }} as days_since_last_order
from {{ ref('stg_orders') }}
where ordered_at <= cast('{{ var("as_of_date") }}' as timestamp)
group by contact_id
