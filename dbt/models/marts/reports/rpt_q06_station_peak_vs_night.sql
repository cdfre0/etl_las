-- Q6: engines per hour in each station's busiest six-hour period compared with the night (0-5).
with periods as (
    select station_name, day_period, sum(pumps_per_day) / 6 as pumps_per_hour
    from {{ ref('rpt_q06_station_load_by_hour') }}
    group by 1, 2
)

select
    station_name,
    max_by(day_period, pumps_per_hour) as peak_period,
    max(pumps_per_hour) as peak_pumps_per_hour,
    max(iff(day_period = 'Night', pumps_per_hour, null)) as night_pumps_per_hour,
    peak_pumps_per_hour / night_pumps_per_hour as peak_to_night_ratio
from periods
group by 1
