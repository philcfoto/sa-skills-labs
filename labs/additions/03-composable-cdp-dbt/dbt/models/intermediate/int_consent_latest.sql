-- Latest consent status per contact and channel (consent is an append-only log)
with ranked as (
    select
        *,
        row_number() over (partition by contact_id, channel order by updated_at desc) as rn
    from {{ ref('stg_consents') }}
)
select
    contact_id,
    max(case when channel = 'email' and status = 'opted_in' then 1 else 0 end) = 1 as email_opt_in,
    max(case when channel = 'sms'   and status = 'opted_in' then 1 else 0 end) = 1 as sms_opt_in,
    max(case when channel = 'push'  and status = 'opted_in' then 1 else 0 end) = 1 as push_opt_in
from ranked
where rn = 1
group by contact_id
