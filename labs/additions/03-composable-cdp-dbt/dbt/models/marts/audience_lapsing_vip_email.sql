-- Activation-ready audience for reverse ETL (Hightouch / Census) → Klaviyo / Braze / Attentive.
-- Consent is enforced in the model, not left to the destination.
select
    contact_id,
    email,
    first_name,
    country,
    lifetime_revenue_gbp,
    days_since_last_order
from {{ ref('dim_customers') }}
where rfm_segment = 'high_value_lapsing'
  and days_since_last_order >= {{ var('lapsing_days') }}
  and email_opt_in
