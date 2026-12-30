{% macro convert_to_kes_base(amount_col, corridor_col) %}
    round(
        case upper(trim(cast({{ corridor_col }} as varchar)))
            when 'DOMESTIC_KES' then
                cast({{ amount_col }} as decimal(18, 2))
            when 'USD_TO_KES' then
                cast({{ amount_col }} as decimal(18, 2)) * {{ var('usd_to_kes') }}
            when 'GBP_TO_KES' then
                cast({{ amount_col }} as decimal(18, 2)) * {{ var('gbp_to_kes') }}
            when 'EUR_TO_TZS' then
                cast({{ amount_col }} as decimal(18, 2))
                * {{ var('eur_to_tzs') }}
                * {{ var('tzs_to_kes') }}
            else null
        end,
        2
    )
{% endmacro %}