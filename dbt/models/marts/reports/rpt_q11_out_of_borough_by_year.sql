-- Q11: share of engines sent outside the home borough per year, with the same rules as rpt_q11_out_of_borough.
select
    d.year,
    count(*) as mobilisations,
    count_if(l.borough_key <> s.home_borough_key) as mobilisations_outside,
    100 * mobilisations_outside / count(*) as pct_outside
from {{ ref('fct_mobilisation') }} f
join {{ ref('dim_date') }} d on d.date_key = f.mobilised_date_key
join {{ ref('dim_station') }} s on s.station_key = f.deployed_from_station_key
join {{ ref('dim_location') }} l on l.location_key = f.location_key
where s.is_lfb_station and s.home_borough_key <> -1 and l.borough_key <> -1
group by 1
