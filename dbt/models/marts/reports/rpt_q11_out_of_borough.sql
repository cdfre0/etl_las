-- Q11: how often each London station's engines go to an incident outside its home borough.
-- The home borough is derived (see dim_station). Closed stations and engines without a known
-- incident borough are left out.
select
    s.station_name,
    hb.borough_name as home_borough_name,
    s.home_borough_share,
    s.home_borough_share < 0.6 as is_home_borough_uncertain,
    count(*) as mobilisations,
    count_if(l.borough_key <> s.home_borough_key) as mobilisations_outside,
    100 * mobilisations_outside / count(*) as pct_outside
from {{ ref('fct_mobilisation') }} f
join {{ ref('dim_station') }} s on s.station_key = f.deployed_from_station_key
join {{ ref('dim_borough') }} hb on hb.borough_key = s.home_borough_key
join {{ ref('dim_location') }} l on l.location_key = f.location_key
where s.is_lfb_station and s.home_borough_key <> -1 and l.borough_key <> -1
group by 1, 2, 3, 4
