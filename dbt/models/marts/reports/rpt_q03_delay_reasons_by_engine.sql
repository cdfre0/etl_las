-- Q3: extra travel time per delay reason, separately for first and second engines.
-- LFB records codes for first engines after 6 minutes and for second engines after 8 minutes, so each
-- group is compared with its own 'Not held up' trips (code 12). Later engines almost never have a code.
with codes as (
    select
        iff(f.pump_order = 1, '1st engine', '2nd engine') as engine,
        c.delay_code_id,
        c.delay_description,
        c.is_delayed,
        count(*) as mobilisations,
        avg(f.travel_time_seconds) as mean_travel_seconds
    from {{ ref('fct_mobilisation') }} f
    join {{ ref('dim_delay_code') }} c on c.delay_code_key = f.delay_code_key
    where f.pump_order in (1, 2) and c.delay_code_id is not null
    group by 1, 2, 3, 4
)

select
    engine,
    delay_code_id,
    delay_description,
    is_delayed,
    mobilisations,
    mean_travel_seconds,
    iff(is_delayed,
        mean_travel_seconds - max(iff(delay_code_id = 12, mean_travel_seconds, null)) over (partition by engine),
        null) as extra_travel_seconds
from codes
