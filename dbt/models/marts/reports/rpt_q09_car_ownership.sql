-- Q9: households without a car and mean first pump attendance time, 2019-2023.
select
    b.borough_code,
    b.borough_name,
    b.inner_outer_london,
    b.pct_households_no_car,
    count(*) as incidents,
    avg(f.first_pump_attendance_seconds) as mean_attendance_seconds
from {{ ref('fct_incident') }} f
join {{ ref('dim_date') }} d on d.date_key = f.call_date_key
join {{ ref('dim_location') }} l on l.location_key = f.location_key
join {{ ref('dim_borough') }} b on b.borough_key = l.borough_key
where d.year between 2019 and 2023
    and f.first_pump_attendance_seconds is not null
    and b.borough_key <> -1
group by 1, 2, 3, 4
