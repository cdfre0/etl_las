-- Census 2021, table TS054: households by tenure
select
    geography_code as area_code,
    {{ to_int('tenure_of_household_total_all_households') }} as households,
    {{ to_int('tenure_of_household_social_rented') }} as households_social_rented
from {{ source('raw', 'census_ts054') }}
