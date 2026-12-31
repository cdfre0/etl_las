-- Incidents without a group (175 rows from 2024 on) use the -1 row.
select
    row_number() over (order by incident_group, stop_code_description, special_service_type)
        as incident_type_key,
    incident_group,
    stop_code_description,
    special_service_type
from {{ ref('cur_incidents') }}
where incident_group is not null
group by incident_group, stop_code_description, special_service_type
union all
select -1, 'Unknown', 'Unknown', 'Unknown'
