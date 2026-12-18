with scored as (
    select
        o.*,
        ntile(5) over (order by days_since_last_order desc) as r_score,
        ntile(5) over (order by order_count)                as f_score,
        ntile(5) over (order by lifetime_revenue_gbp)       as m_score
    from {{ ref('int_customer_orders') }} o
)
select
    c.contact_id,
    c.brand_id,
    c.email,
    c.first_name,
    c.country,
    c.acquisition_source,
    coalesce(s.order_count, 0)              as order_count,
    coalesce(s.lifetime_revenue_gbp, 0)     as lifetime_revenue_gbp,
    s.last_order_at,
    s.days_since_last_order,
    s.r_score, s.f_score, s.m_score,
    case
        when s.contact_id is null                    then 'prospect'
        when s.r_score >= 4 and s.f_score >= 4        then 'champion'
        when s.m_score >= 4 and s.r_score <= 2        then 'high_value_lapsing'
        when s.r_score <= 2                           then 'lapsing'
        else 'active'
    end                                     as rfm_segment,
    coalesce(k.email_opt_in, false)         as email_opt_in,
    coalesce(k.sms_opt_in, false)           as sms_opt_in,
    coalesce(k.push_opt_in, false)          as push_opt_in
from {{ ref('stg_contacts') }} c
left join scored s on s.contact_id = c.contact_id
left join {{ ref('int_consent_latest') }} k on k.contact_id = c.contact_id
