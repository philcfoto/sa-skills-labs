select
    o.order_id,
    o.contact_id,
    c.brand_id,
    o.ordered_at,
    o.revenue_gbp,
    o.attributed_campaign_id,
    cmp.channel as attributed_channel
from {{ ref('stg_orders') }} o
join {{ ref('stg_contacts') }} c on c.contact_id = o.contact_id
left join {{ ref('stg_campaigns') }} cmp on cmp.campaign_id = o.attributed_campaign_id
