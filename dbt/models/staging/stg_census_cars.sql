-- Census 2021, table TS045: households by number of cars or vans
select
    geography_code as area_code,
    {{ to_int('number_of_cars_or_vans_total_all_households') }} as households,
    {{ to_int('number_of_cars_or_vans_no_cars_or_vans_in_household') }} as households_no_car
from {{ source('raw', 'census_ts045') }}
