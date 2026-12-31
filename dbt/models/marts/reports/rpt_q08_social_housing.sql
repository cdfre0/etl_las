-- Q8: social housing and dwelling fires per 1,000 households, annual average 2019-2023.
select
    b.borough_code,
    b.borough_name,
    b.households,
    b.pct_social_rented,
    count(*) / 5 as dwelling_fires_per_year,
    dwelling_fires_per_year / b.households * 1000 as dwelling_fires_per_1000_households
from {{ ref('fct_incident') }} f
join {{ ref('dim_date') }} d on d.date_key = f.call_date_key
join {{ ref('dim_incident_type') }} t on t.incident_type_key = f.incident_type_key
join {{ ref('dim_property') }} p on p.property_key = f.property_key
join {{ ref('dim_location') }} l on l.location_key = f.location_key
join {{ ref('dim_borough') }} b on b.borough_key = l.borough_key
where d.year between 2019 and 2023
    and t.incident_group = 'Fire'
    and p.property_category = 'Dwelling'
    and b.borough_key <> -1
group by 1, 2, 3, 4
