-- Q12: the data has no vehicle types. This shows what it does have: the order of the engine at the
-- incident and whether it came from its home station.
select
    t.incident_group,
    iff(f.pump_order >= 4, '4th or later', decode(f.pump_order, 1, '1st', 2, '2nd', 3, '3rd'))
        as pump_position,
    m.deployed_from_location,
    count(*) as mobilisations,
    100 * ratio_to_report(count(*)) over (partition by t.incident_group) as pct_of_group
from {{ ref('fct_mobilisation') }} f
join {{ ref('dim_incident_type') }} t on t.incident_type_key = f.incident_type_key
join {{ ref('dim_mobilisation_type') }} m on m.mobilisation_type_key = f.mobilisation_type_key
where t.incident_type_key <> -1
group by 1, 2, 3
