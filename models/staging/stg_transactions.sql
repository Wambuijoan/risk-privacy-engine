with source as (
    select * from {{ source('raw', 'transactions') }}
)

select
    transaction_id,
    {{ mask_pii('full_name') }} as customer_name_hash,
    {{ mask_pii('email') }} as email_hash,
    {{ mask_pii('phone') }} as phone_hash,
    {{ mask_pii('national_id') }} as national_id_hash,
    {{ mask_pii('account_number') }} as account_number_hash,
    {{ convert_to_kes_base('amount', 'corridor') }} as amount_kes,
    corridor,
    cast(transaction_date as timestamp) as transaction_date
from source