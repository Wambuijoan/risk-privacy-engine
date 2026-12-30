with source as (
    select * from {{ source('raw', 'customers') }}
)

select
    customer_id,
    {{ mask_pii('full_name') }}      as full_name_hash,
    {{ mask_pii('national_id') }}    as national_id_hash,
    {{ mask_pii('phone_number') }}   as phone_number_hash,
    kyc_tier,
    cast(account_opened_date as date) as account_opened_date,
    cast(account_closed_date as date) as account_closed_date,
    country_code
from source