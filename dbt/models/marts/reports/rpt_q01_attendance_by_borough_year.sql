-- Q1: first pump attendance time per borough and year. 2026 is left out because it is incomplete.
select
    b.borough_code,
    b.borough_name,
    b.inner_outer_london,
    d.year,
    count(*) as incidents,
    avg(f.first_pump_attendance_seconds) as mean_attendance_seconds,
    percentile_cont(0.9) within group (order by f.first_pump_attendance_seconds)
        as p90_attendance_seconds
from {{ ref('fct_incident') }} f
join {{ ref('dim_date') }} d on d.date_key = f.call_date_key
join {{ ref('dim_location') }} l on l.location_key = f.location_key
join {{ ref('dim_borough') }} b on b.borough_key = l.borough_key
where f.first_pump_attendance_seconds is not null and d.year <= 2025
group by 1, 2, 3, 4
