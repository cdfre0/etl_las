{# Text to typed values. A value in an unexpected format stops the run instead of becoming NULL. #}

{# Trim, and turn '' and the word NULL into a real NULL. #}
{% macro clean(column) -%}
    nullif(nullif(trim({{ column }}), ''), 'NULL')
{%- endmacro %}

{% macro to_int(column) -%}
    {{ clean(column) }}::number(38, 0)
{%- endmacro %}

{# '235138081.00' and '235138081' are the same incident. #}
{% macro incident_number(column) -%}
    regexp_replace({{ clean(column) }}, '[.]0+$', '')
{%- endmacro %}

{# The three timestamp formats in the files. Files from 2025 on have no seconds. #}
{% macro to_time_stamp(column) -%}
    case
        when {{ clean(column) }} is null then null
        when regexp_like({{ column }}, '[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9:]{8}')
            then to_timestamp_ntz({{ column }}, 'YYYY-MM-DD HH24:MI:SS')
        when regexp_like({{ column }}, '[0-9]{2}/[0-9]{2}/[0-9]{4} [0-9:]{8}')
            then to_timestamp_ntz({{ column }}, 'DD/MM/YYYY HH24:MI:SS')
        else to_timestamp_ntz({{ column }}, 'DD/MM/YYYY HH24:MI')
    end
{%- endmacro %}

{# '01-Jan-09' in the CSV file, '2018-01-01 00:00:00' in the Excel files. #}
{% macro to_call_date(column) -%}
    case
        when {{ clean(column) }} is null then null
        when regexp_like({{ column }}, '[0-9]{2}-[A-Za-z]{3}-[0-9]{2}')
            then to_date({{ column }}, 'DD-MON-YY')
        else to_date({{ column }}, 'YYYY-MM-DD HH24:MI:SS')
    end
{%- endmacro %}

{# LFB records mobilisation times in GMT all year, but incident times in London local time. #}
{% macro gmt_to_london(column) -%}
    convert_timezone('UTC', 'Europe/London', {{ column }})
{%- endmacro %}
