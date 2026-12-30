select
    consent_id,
    customer_id,
    marketing_consent,
    cross_border_sharing_consent,
    lawful_basis,
    cast(consent_updated_ts as timestamp) as consent_updated_ts
from {{ source('raw', 'kdpa_consents') }}