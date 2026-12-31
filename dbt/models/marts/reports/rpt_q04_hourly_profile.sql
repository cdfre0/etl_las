-- Q4: how incidents are spread over the day. Percentages add up to 100 within each group.
with grouped as (
    select 'All incidents' as incident_type, call_hour_key from {{ ref('fct_incident') }}
    union all
    select iff(t.incident_group = 'Fire', 'Dwelling fires', 'False alarms'), f.call_hour_key
    from {{ ref('fct_incident') }} f
    join {{ ref('dim_incident_type') }} t on t.incident_type_key = f.incident_type_key
    join {{ ref('dim_property') }} p on p.property_key = f.property_key
    where t.incident_group = 'False Alarm'
        or (t.incident_group = 'Fire' and p.property_category = 'Dwelling')
)

select
    g.incident_type,
    h.hour_key as call_hour,
    h.hour_label,
    h.day_period,
    count(*) as incidents,
    100 * ratio_to_report(count(*)) over (partition by g.incident_type) as pct_of_type
from grouped g
join {{ ref('dim_time_of_day') }} h on h.hour_key = g.call_hour_key
group by 1, 2, 3, 4
