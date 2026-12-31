select
    row_number() over (order by delay_code_id) as delay_code_key,
    delay_code_id,
    max(delay_description) as delay_description,
    delay_code_id <> 12 as is_delayed  -- 12 = 'Not held up'
from {{ ref('cur_mobilisations') }}
where delay_code_id is not null
group by delay_code_id
union all
select -1, null, 'No delay code recorded', null
