-- Q7-Q9: Pearson correlation over boroughs, with and without the City of London.
-- 33 points show an association, not a cause.
with points as (
    select 'Q7' as question, borough_code, imd_average_score as x, incidents_per_1000_residents as y
    from {{ ref('rpt_q07_deprivation') }}
    union all
    select 'Q8', borough_code, pct_social_rented, dwelling_fires_per_1000_households
    from {{ ref('rpt_q08_social_housing') }}
    union all
    select 'Q9', borough_code, pct_households_no_car, mean_attendance_seconds
    from {{ ref('rpt_q09_car_ownership') }}
)

select question, 'All 33 boroughs' as scope, count(*) as boroughs, corr(x, y) as correlation
from points group by 1
union all
select question, 'Without City of London', count(*), corr(x, y)
from points where borough_code <> 'E09000001' group by 1
