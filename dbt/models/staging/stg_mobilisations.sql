-- BoroughName and WardName are left out: only the newest files have them, and they caused the
-- duplicate rows described in docs/data_profile.md. Location comes from the incident.
with typed as (
    select
        {{ to_int('resourcemobilisationid') }} as resource_mobilisation_id,
        {{ incident_number('incidentnumber') }} as incident_number,
        {{ to_int('calyear') }} as call_year,
        {{ to_int('hourofcall') }} as call_hour,
        {{ clean('resource_code') }} as resource_code,
        {{ clean('performancereporting') }} as performance_reporting,
        {{ to_time_stamp('dateandtimemobilised') }} as mobilised_at_gmt,
        {{ to_time_stamp('dateandtimemobile') }} as mobile_at_gmt,
        {{ to_time_stamp('dateandtimearrived') }} as arrived_at_gmt,
        {{ to_time_stamp('dateandtimeleft') }} as left_at_gmt,
        {{ to_time_stamp('dateandtimereturned') }} as returned_at_gmt,
        {{ to_int('turnouttimeseconds') }} as turnout_time_seconds,
        {{ to_int('traveltimeseconds') }} as travel_time_seconds,
        {{ to_int('attendancetimeseconds') }} as attendance_time_seconds,
        {{ clean('deployedfromstation_code') }} as deployed_from_station_code,
        {{ clean('deployedfromstation_name') }} as deployed_from_station_name,
        {{ clean('deployedfromlocation') }} as deployed_from_location,
        {{ to_int('pumporder') }} as pump_order,
        {{ clean('pluscode_code') }} as plus_code,
        {{ clean('pluscode_description') }} as plus_code_description,
        {{ to_int('delaycodeid') }} as delay_code_id,
        {{ clean('delaycode_description') }} as delay_description,
        _source_file,
        _source_row
    from {{ source('raw', 'mobilisations') }}
)

select
    * exclude (mobilised_at_gmt, mobile_at_gmt, arrived_at_gmt, left_at_gmt, returned_at_gmt),
    {{ gmt_to_london('mobilised_at_gmt') }} as mobilised_at,
    {{ gmt_to_london('mobile_at_gmt') }} as mobile_at,
    {{ gmt_to_london('arrived_at_gmt') }} as arrived_at,
    {{ gmt_to_london('left_at_gmt') }} as left_at,
    {{ gmt_to_london('returned_at_gmt') }} as returned_at,
    -- From the GMT values: local times would be an hour out when the clocks change during a job.
    datediff(second, arrived_at_gmt, left_at_gmt) as on_scene_seconds
from typed
