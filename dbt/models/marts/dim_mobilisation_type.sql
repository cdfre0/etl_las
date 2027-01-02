-- Junk dimension: three small flags combined in one table.
select
    row_number() over (order by plus_code, deployed_from_location, performance_reporting)
        as mobilisation_type_key,
    plus_code,
    max(plus_code_description) as plus_code_description,
    deployed_from_location,
    performance_reporting
from {{ ref('cur_mobilisations') }}
group by plus_code, deployed_from_location, performance_reporting
union all
select -1, 'Unknown', 'Unknown', 'Unknown', 'Unknown'
