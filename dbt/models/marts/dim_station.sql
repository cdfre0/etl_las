select
    row_number() over (order by s.station_name) as station_key,
    s.station_name,
    s.station_code,
    s.is_lfb_station,
    coalesce(b.borough_key, -1) as home_borough_key,
    s.home_borough_share
from {{ ref('cur_stations') }} s
left join {{ ref('dim_borough') }} b on b.borough_code = s.home_borough_code
union all
select -1, 'Unknown', null, false, -1, null
