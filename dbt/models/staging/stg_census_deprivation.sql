-- Census 2021, table TS011: households by number of deprivation dimensions
select
    geography_code as area_code,
    {{ to_int('household_deprivation_total_all_households_measures_value') }} as households,
    {{ to_int('household_deprivation_household_is_not_deprived_in_any_dimension_measures_value') }}
        as households_not_deprived
from {{ source('raw', 'census_ts011') }}
