select
    row_number() over (order by property_category, property_type) as property_key,
    property_category,
    property_type
from {{ ref('cur_incidents') }}
where property_category is not null and property_type is not null
group by property_category, property_type
union all
select -1, 'Unknown', 'Unknown'
