-- Q1: is the attendance time getting worse? Linear trend over the last 15 full years (2011-2025),
-- and over the last five (2021-2025). A positive slope means slower.
with yearly as (
    select * from {{ ref('rpt_q01_attendance_by_borough_year') }} where year between 2011 and 2025
)

select
    borough_code,
    borough_name,
    inner_outer_london,
    regr_slope(mean_attendance_seconds, year) as slope_15_years,
    regr_r2(mean_attendance_seconds, year) as r2_15_years,
    regr_slope(iff(year >= 2021, mean_attendance_seconds, null), year) as slope_5_years,
    max(iff(year = 2011, mean_attendance_seconds, null)) as mean_2011,
    max(iff(year = 2025, mean_attendance_seconds, null)) as mean_2025,
    mean_2025 - mean_2011 as change_2011_to_2025
from yearly
group by 1, 2, 3
