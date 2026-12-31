select resource_mobilisation_id
from {{ ref('fct_mobilisation') }}
where turnout_time_seconds + travel_time_seconds <> attendance_time_seconds
