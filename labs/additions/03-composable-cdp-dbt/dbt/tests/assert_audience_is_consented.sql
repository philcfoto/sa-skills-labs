-- Singular test: fails if anyone in the audience lacks email consent.
select a.contact_id
from {{ ref('audience_lapsing_vip_email') }} a
join {{ ref('dim_customers') }} d using (contact_id)
where not d.email_opt_in
