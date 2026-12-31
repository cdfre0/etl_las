-- Q6: fire engines sent out per London station and hour of the call, 2015-2025.
-- The period starts after ten stations closed in 2014, so it describes the current network.
select
    s.station_name,
    h.hour_key as call_hour,
    h.hour_label,
    h.day_period,
    sum(f.mobilisation_count) as pumps_mobilised,
    pumps_mobilised / 4018 as pumps_per_day  -- days in 2015-2025
from {{ ref('fct_mobilisation') }} f
join {{ ref('dim_date') }} d on d.date_key = f.mobilised_date_key
join {{ ref('dim_station') }} s on s.station_key = f.deployed_from_station_key
join {{ ref('dim_time_of_day') }} h on h.hour_key = f.call_hour_key
where d.year between 2015 and 2025 and s.is_lfb_station
group by 1, 2, 3, 4
