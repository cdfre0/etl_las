-- Grain: one row per incident.
with mobilisations as (
    select incident_number, count(*) as mobilisation_count
    from {{ ref('cur_mobilisations') }}
    group by 1
)

select
    i.incident_number,
    coalesce(d.date_key, -1) as call_date_key,
    coalesce(h.hour_key, -1) as call_hour_key,
    coalesce(t.incident_type_key, -1) as incident_type_key,
    coalesce(p.property_key, -1) as property_key,
    coalesce(l.location_key, -1) as location_key,
    coalesce(gs.station_key, -1) as ground_station_key,
    coalesce(s1.station_key, -1) as first_pump_station_key,
    coalesce(s2.station_key, -1) as second_pump_station_key,
    i.address_qualifier,
    i.postcode_district,
    i.first_pump_attendance_seconds,
    i.second_pump_attendance_seconds,
    i.num_stations_with_pumps_attending,
    i.num_pumps_attending,
    i.pump_count,
    i.pump_minutes_rounded,
    i.notional_cost_gbp,
    i.num_calls,
    coalesce(m.mobilisation_count, 0) as mobilisation_count,
    m.incident_number is not null as has_mobilisation_records,
    i.is_pump_minutes_outlier
from {{ ref('cur_incidents') }} i
left join mobilisations m on m.incident_number = i.incident_number
left join {{ ref('dim_date') }} d on d.full_date = i.call_date
left join {{ ref('dim_time_of_day') }} h on h.hour_key = i.call_hour
left join {{ ref('dim_incident_type') }} t
    on t.incident_group = i.incident_group
    and t.stop_code_description = i.stop_code_description
    and t.special_service_type = i.special_service_type
left join {{ ref('dim_property') }} p
    on p.property_category = i.property_category and p.property_type = i.property_type
left join {{ ref('dim_location') }} l
    on l.borough_code = i.borough_code and l.ward_code = coalesce(i.ward_code, 'Unknown')
left join {{ ref('dim_station') }} gs on gs.station_name = i.ground_station_name
left join {{ ref('dim_station') }} s1 on s1.station_name = i.first_pump_station_name
left join {{ ref('dim_station') }} s2 on s2.station_name = i.second_pump_station_name
