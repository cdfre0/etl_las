select
    row_number() over (order by borough_code) as borough_key,
    borough_code,
    borough_name,
    inner_outer_london,
    population,
    households,
    pct_households_no_car,
    pct_social_rented,
    pct_households_deprived,
    imd_average_score
from {{ ref('cur_boroughs') }}
union all
select -1, 'Unknown', 'Unknown', 'Unknown', null, null, null, null, null, null
