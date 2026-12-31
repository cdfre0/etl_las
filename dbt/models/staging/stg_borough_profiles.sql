-- Unofficial copy of the London Borough Profiles. Only the Inner/Outer London grouping is used.
-- The file also has rows for regions and five blank rows; they are filtered out in curated.
select
    {{ clean('code') }} as area_code,
    {{ clean('inner_outer_london') }} as inner_outer_london
from {{ source('raw', 'borough_profiles') }}
