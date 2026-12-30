with source as (
    select * from {{ source('raw', 'transactions') }}
)

select
    txn_id,
    sender_account_id,
    recipient_identifier,
    rail_type,
    corridor,
    cast(source_amount as decimal(18, 2)) as source_amount,
    source_currency,
    cast(fx_rate as decimal(18, 6)) as fx_rate,
    {{ convert_to_kes_base('source_amount', 'corridor') }} as amount_kes,
    cast(txn_timestamp as timestamp) as txn_timestamp,
    device_id
from source