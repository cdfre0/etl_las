-- Q6: fire engines attending incidents in each station ground, by hour of the call, 2015-2025.
select
    s.station_name,
    h.hour_key as call_hour,
    h.hour_label,
    h.day_period,
    count(*) as incidents,
    count(f.num_pumps_attending) as incidents_with_pumps,
    sum(f.num_pumps_attending) as pumps_attending,
    avg(f.num_pumps_attending) as mean_pumps_per_incident
from {{ ref('fct_incident') }} f
join {{ ref('dim_date') }} d on d.date_key = f.call_date_key
join {{ ref('dim_station') }} s on s.station_key = f.ground_station_key
join {{ ref('dim_time_of_day') }} h on h.hour_key = f.call_hour_key
where d.year between 2015 and 2025 and s.is_lfb_station
group by 1, 2, 3, 4
