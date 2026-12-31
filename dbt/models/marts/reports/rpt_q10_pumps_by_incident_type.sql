-- Q10: fire engines per incident type. Incidents without a recorded number are left out.
select
    t.incident_group,
    t.stop_code_description,
    count(*) as incidents,
    avg(f.num_pumps_attending) as mean_pumps,
    sum(f.num_pumps_attending) as pumps_attending
from {{ ref('fct_incident') }} f
join {{ ref('dim_incident_type') }} t on t.incident_type_key = f.incident_type_key
where f.num_pumps_attending is not null
group by 1, 2
