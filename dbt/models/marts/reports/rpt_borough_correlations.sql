-- Q7-Q9: correlation over boroughs: all, without the City of London, and within Inner and Outer London.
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
),

scoped as (
    select 'All 33 boroughs' as scope, * from points
    union all
    select 'Without City of London', * from points where borough_code <> 'E09000001'
    union all
    select iff(b.inner_outer_london = 'Inner London', 'Inner London without City', 'Outer London'), p.*
    from points p
    join {{ ref('dim_borough') }} b on b.borough_code = p.borough_code
    where p.borough_code <> 'E09000001'
),

ranked as (
    select
        *,
        rank() over (partition by question, scope order by x) as x_rank,
        rank() over (partition by question, scope order by y) as y_rank
    from scoped
)

select
    question,
    scope,
    count(*) as boroughs,
    corr(x, y) as correlation,
    corr(x_rank, y_rank) as rank_correlation
from ranked
group by 1, 2
