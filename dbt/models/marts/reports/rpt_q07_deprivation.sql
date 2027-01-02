-- Q7: deprivation and incidents per 1,000 residents, annual average 2019-2023.
select
    b.borough_code,
    b.borough_name,
    b.population,
    b.imd_average_score,
    count(*) / 5 as incidents_per_year,
    incidents_per_year / b.population * 1000 as incidents_per_1000_residents
from {{ ref('fct_incident') }} f
join {{ ref('dim_date') }} d on d.date_key = f.call_date_key
join {{ ref('dim_location') }} l on l.location_key = f.location_key
join {{ ref('dim_borough') }} b on b.borough_key = l.borough_key
where d.year between 2019 and 2023 and b.borough_key <> -1
group by 1, 2, 3, 4
