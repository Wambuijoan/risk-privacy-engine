{% macro mask_pii(column_name) %}
    {{ return(adapter.dispatch('mask_pii', 'finacle_risk_privacy_engine')(column_name)) }}
{% endmacro %}

{% macro duckdb__mask_pii(column_name) %}
    pii_sha256(cast({{ column_name }} as varchar))
{% endmacro %}

{% macro default__mask_pii(column_name) %}
    {{ exceptions.raise_compiler_error(
        "mask_pii is implemented only for the DuckDB adapter in this project."
    ) }}
{% endmacro %}