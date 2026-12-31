-- English Indices of Deprivation 2025. A higher score means more deprived.
select
    {{ clean('local_authority_district_code_2024') }} as area_code,
    {{ clean('imd_average_score') }}::number(10, 3) as imd_average_score
from {{ source('raw', 'imd_2025') }}
