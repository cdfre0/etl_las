-- One row per incident, cleaned. Anomaly numbers (A1-A16) refer to docs/data_profile.md section 7.
with ward_names as (
    -- A5: the same ward is spelled in several ways. Keep the most frequent spelling.
    -- For one ward the most frequent spelling is a typo, so it is corrected here.
    select ward_code, replace(initcap(ward_name), 'Shirly South', 'Shirley South') as ward_name
    from {{ ref('stg_incidents') }}
    where ward_code is not null and ward_name is not null
    group by 1, 2
    qualify row_number() over (
        partition by ward_code order by count(*) desc, max(ward_name)
    ) = 1
)

select
    i.incident_number,
    i.call_date,
    i.call_time,
    i.call_hour,
    i.incident_group,
    i.stop_code_description,
    case
        when i.special_service_type is not null then i.special_service_type
        when i.incident_group = 'Special Service' then 'Not recorded'
        else 'Not applicable'
    end as special_service_type,
    i.property_category,
    i.property_type,
    i.address_qualifier,
    i.postcode_full,
    i.postcode_district,
    nullif(i.uprn, 0) as uprn,  -- A8
    nullif(i.usrn, 0) as usrn,
    i.borough_code,
    i.ward_code,
    w.ward_name,
    -- A6, A7: impossible coordinates become NULL
    iff(i.latitude = 0, null, i.easting_m) as easting_m,
    iff(i.latitude = 0, null, i.northing_m) as northing_m,
    iff(i.latitude = 0, null, i.latitude) as latitude,
    iff(i.latitude = 0, null, i.longitude) as longitude,
    iff(i.easting_rounded > 565000, null, i.easting_rounded) as easting_rounded,
    iff(i.easting_rounded > 565000, null, i.northing_rounded) as northing_rounded,
    i.ground_station_name,
    i.first_pump_attendance_seconds,
    i.first_pump_station_name,
    i.second_pump_attendance_seconds,
    i.second_pump_station_name,
    i.num_stations_with_pumps_attending,
    i.num_pumps_attending,
    i.pump_count,
    i.pump_minutes_rounded,
    i.notional_cost_gbp,
    i.num_calls,
    coalesce(i.pump_minutes_rounded > 1440 * i.pump_count, false) as is_pump_minutes_outlier  -- A11
from {{ ref('stg_incidents') }} i
left join ward_names w on w.ward_code = i.ward_code
