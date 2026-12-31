-- One row per borough and ward. Incidents without a ward keep their borough: they get an
-- 'Unknown ward' row, so borough totals stay complete.
with locations as (
    select borough_code, coalesce(ward_code, 'Unknown') as ward_code,
        coalesce(max(ward_name), 'Unknown ward') as ward_name
    from {{ ref('cur_incidents') }}
    group by 1, 2
)

select
    row_number() over (order by l.borough_code, l.ward_code) as location_key,
    b.borough_key,
    l.borough_code,
    b.borough_name,
    l.ward_code,
    l.ward_name
from locations l
join {{ ref('dim_borough') }} b on b.borough_code = l.borough_code
union all
select -1, -1, 'Unknown', 'Unknown', 'Unknown', 'Unknown ward'
