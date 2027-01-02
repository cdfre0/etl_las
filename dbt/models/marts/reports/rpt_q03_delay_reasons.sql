-- Q3: travel time per delay code compared with code 12, 'Not held up'.
-- Codes are recorded almost only when the engine arrived after 6 minutes, so this compares late
-- trips with other late trips. Trips without a code are counted but not compared.
with codes as (
    select
        c.delay_code_id,
        c.delay_description,
        c.is_delayed,
        count(*) as mobilisations,
        count(f.travel_time_seconds) as mobilisations_with_travel_time,
        count_if(f.attendance_time_seconds > 360) as late_mobilisations,
        avg(f.travel_time_seconds) as mean_travel_seconds,
        100 * avg(iff(f.attendance_time_seconds > 360, 1, 0)) as pct_over_6_minutes
    from {{ ref('fct_mobilisation') }} f
    join {{ ref('dim_delay_code') }} c on c.delay_code_key = f.delay_code_key
    group by 1, 2, 3
)

select
    delay_code_id,
    delay_description,
    is_delayed,
    mobilisations,
    mobilisations_with_travel_time,
    late_mobilisations,
    pct_over_6_minutes,
    iff(delay_code_id is null, null, mean_travel_seconds) as mean_travel_seconds,
    iff(is_delayed, mean_travel_seconds - max(iff(delay_code_id = 12, mean_travel_seconds, null)) over (), null)
        as extra_travel_seconds,
    iff(is_delayed, 100 * ratio_to_report(mobilisations) over (partition by is_delayed), null)
        as pct_of_delays
from codes
