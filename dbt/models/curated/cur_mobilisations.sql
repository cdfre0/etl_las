-- One row per mobilisation, linked to its incident. Mobilisations without an incident are kept (A14).
with deduplicated as (
    -- A10: repeated rows differ only in the borough and ward columns, which staging leaves out,
    -- so it doesn't matter which copy is kept.
    select *
    from {{ ref('stg_mobilisations') }}
    qualify row_number() over (
        partition by resource_mobilisation_id order by _source_file, _source_row
    ) = 1
)

select
    m.resource_mobilisation_id,
    m.incident_number,
    m.resource_code,
    m.call_hour,
    m.mobilised_at,
    m.mobile_at,
    m.arrived_at,
    m.left_at,
    m.returned_at,
    m.turnout_time_seconds,
    m.travel_time_seconds,
    m.attendance_time_seconds,
    m.on_scene_seconds,
    m.deployed_from_station_name,
    coalesce(m.deployed_from_location, 'Not recorded') as deployed_from_location,
    m.pump_order,
    m.plus_code,
    m.plus_code_description,
    case m.performance_reporting
        when '1' then '1st pump'
        when '2' then '2nd pump'
        when 'Not Used' then 'Not used'
    end as performance_reporting,
    m.delay_code_id,
    m.delay_description,
    m.attendance_time_seconds = 0 as is_zero_attendance,  -- A12
    i.incident_number is not null as has_incident_record,
    i.incident_group,
    i.stop_code_description,
    i.special_service_type,
    i.property_category,
    i.property_type,
    i.borough_code,
    i.ward_code,
    i.ground_station_name
from deduplicated m
left join {{ ref('cur_incidents') }} i on i.incident_number = m.incident_number
