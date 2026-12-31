-- A generated calendar, so days without incidents (2023-12-31) still exist.
with days as (
    select dateadd(day, row_number() over (order by seq4()) - 1, '2009-01-01'::date) as full_date
    from table(generator(rowcount => 6574))  -- 2009-01-01 to 2026-12-31
)

select
    to_char(full_date, 'YYYYMMDD')::int as date_key,
    full_date,
    year(full_date) as year,
    quarter(full_date) as quarter,
    month(full_date) as month,
    to_char(full_date, 'MMMM') as month_name,
    to_char(full_date, 'YYYY-MM') as year_month,
    weekiso(full_date) as iso_week,
    dayofweekiso(full_date) as day_of_week,
    decode(dayofweekiso(full_date), 1, 'Monday', 2, 'Tuesday', 3, 'Wednesday', 4, 'Thursday',
        5, 'Friday', 6, 'Saturday', 7, 'Sunday') as day_name,
    dayofweekiso(full_date) >= 6 as is_weekend
from days
union all
select -1, null, null, null, null, 'Unknown', 'Unknown', null, null, 'Unknown', null
