with hours as (
    select row_number() over (order by seq4()) - 1 as hour_key
    from table(generator(rowcount => 24))
)

select
    hour_key,
    lpad(hour_key, 2, '0') || ':00-' || lpad(hour_key, 2, '0') || ':59' as hour_label,
    case
        when hour_key < 6 then 'Night'
        when hour_key < 12 then 'Morning'
        when hour_key < 18 then 'Afternoon'
        else 'Evening'
    end as day_period
from hours
union all
select -1, 'Unknown', 'Unknown'
