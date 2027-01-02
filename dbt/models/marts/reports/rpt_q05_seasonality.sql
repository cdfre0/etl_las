-- Q5: average month for outdoor and dwelling fires, over the full years 2009-2025.
-- The index corrects for month length: 100 = an average day of the year.
with days as (
    select month, month_name, count(*) as days
    from {{ ref('dim_date') }}
    where year between 2009 and 2025
    group by 1, 2
),

fires as (
    select p.property_category || ' fires' as fire_type, d.month, count(*) as fires
    from {{ ref('fct_incident') }} f
    join {{ ref('dim_date') }} d on d.date_key = f.call_date_key
    join {{ ref('dim_incident_type') }} t on t.incident_type_key = f.incident_type_key
    join {{ ref('dim_property') }} p on p.property_key = f.property_key
    where t.incident_group = 'Fire'
        and p.property_category in ('Dwelling', 'Outdoor')
        and d.year between 2009 and 2025
    group by 1, 2
)

select
    f.fire_type,
    f.month,
    d.month_name,
    f.fires / 17 as avg_fires_per_month,
    f.fires / d.days as avg_fires_per_day,
    100 * avg_fires_per_day
        / (sum(f.fires) over (partition by f.fire_type) / sum(d.days) over (partition by f.fire_type))
        as seasonal_index
from fires f
join days d on d.month = f.month
