-- Engines are sent within minutes, so the dates should agree except around midnight.
-- Fails if over 0.1 % differ, which happens when GMT and London time are mixed up.
select count_if(m.mobilised_date_key <> i.call_date_key) as different, count(*) as total
from {{ ref('fct_mobilisation') }} m
join {{ ref('fct_incident') }} i on i.incident_number = m.incident_number
having different > 0.001 * total
