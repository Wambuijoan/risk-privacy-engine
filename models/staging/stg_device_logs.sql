select
    log_id,
    customer_id,
    device_id,
    is_new_device,
    sim_swap_flag,
    ip_country,
    cast(login_timestamp as timestamp) as login_timestamp
from {{ source('raw', 'device_logs') }}