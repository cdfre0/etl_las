-- Q2: share of incidents where the first pump arrived within 6 minutes. 2026 runs to September.
select
    b.inner_outer_london,
    d.year,
    count(*) as incidents,
    count_if(f.first_pump_attendance_seconds <= 360) as incidents_within_target,
    100 * incidents_within_target / count(*) as pct_within_target
from {{ ref('fct_incident') }} f
join {{ ref('dim_date') }} d on d.date_key = f.call_date_key
join {{ ref('dim_location') }} l on l.location_key = f.location_key
join {{ ref('dim_borough') }} b on b.borough_key = l.borough_key
where f.first_pump_attendance_seconds is not null and b.borough_key <> -1
group by 1, 2
