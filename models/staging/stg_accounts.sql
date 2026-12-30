select
    account_id,
    customer_id,
    finacle_scheme_code,
    currency,
    cast(balance as decimal(18, 2)) as balance,
    account_status,
    cast(last_status_change_ts as timestamp) as last_status_change_ts,
    inputter_id,
    authorizer_id
from {{ source('raw', 'accounts') }}