-- Grain: one row per fire engine sent to an incident.
-- Type, property, location and ground come from the incident, so they are -1 without one.
select
    m.resource_mobilisation_id,
    m.incident_number,
    m.resource_code,
    coalesce(d.date_key, -1) as mobilised_date_key,
    coalesce(h.hour_key, -1) as call_hour_key,
    coalesce(ds.station_key, -1) as deployed_from_station_key,
    coalesce(f.ground_station_key, -1) as ground_station_key,
    coalesce(f.incident_type_key, -1) as incident_type_key,
    coalesce(f.property_key, -1) as property_key,
    coalesce(f.location_key, -1) as location_key,
    coalesce(dc.delay_code_key, -1) as delay_code_key,
    coalesce(mt.mobilisation_type_key, -1) as mobilisation_type_key,
    m.pump_order,
    m.mobilised_at,
    m.arrived_at,
    m.left_at,
    m.turnout_time_seconds,
    m.travel_time_seconds,
    m.attendance_time_seconds,
    datediff(second, m.arrived_at, m.left_at) as on_scene_seconds,
    1 as mobilisation_count,
    m.has_incident_record,
    m.is_zero_attendance
from {{ ref('cur_mobilisations') }} m
left join {{ ref('fct_incident') }} f on f.incident_number = m.incident_number
left join {{ ref('dim_date') }} d on d.full_date = m.mobilised_at::date
left join {{ ref('dim_time_of_day') }} h on h.hour_key = m.call_hour
left join {{ ref('dim_station') }} ds on ds.station_name = m.deployed_from_station_name
left join {{ ref('dim_delay_code') }} dc on dc.delay_code_id = m.delay_code_id
left join {{ ref('dim_mobilisation_type') }} mt
    on mt.plus_code = m.plus_code
    and mt.deployed_from_location = m.deployed_from_location
    and mt.performance_reporting = m.performance_reporting
