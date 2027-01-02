-- Census 2021, table TS001
select
    geography_code as area_code,
    geography as area_name,
    {{ to_int('residence_type_total_measures_value') }} as population
from {{ source('raw', 'census_ts001') }}
