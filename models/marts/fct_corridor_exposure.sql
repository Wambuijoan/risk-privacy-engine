select
    corridor,
    count(*) as transaction_count,
    round(sum(amount_kes), 2) as total_kes
from {{ ref('stg_transactions') }}
group by 1