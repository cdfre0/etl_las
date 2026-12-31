-- One row per station name, with a derived home borough.
with names as (
    select ground_station_name as station_name from {{ ref('cur_incidents') }}
    union
    select first_pump_station_name from {{ ref('cur_incidents') }}
    union
    select second_pump_station_name from {{ ref('cur_incidents') }}
    union
    select deployed_from_station_name from {{ ref('stg_mobilisations') }}
),

codes as (
    select deployed_from_station_name as station_name, max(deployed_from_station_code) as station_code
    from {{ ref('stg_mobilisations') }}
    group by 1
),

home_borough as (
    -- The source has no station borough. Use the borough with the most incidents in its ground.
    select
        ground_station_name as station_name,
        borough_code,
        ratio_to_report(count(*)) over (partition by ground_station_name) as share
    from {{ ref('cur_incidents') }}
    group by 1, 2
    qualify row_number() over (
        partition by ground_station_name order by count(*) desc, borough_code
    ) = 1
),

stations as (
    select
        n.station_name,
        c.station_code,
        -- London stations have a code like A27. Other brigades use S17, N28, SRY, FJK30 and so on.
        coalesce(regexp_like(c.station_code, '[AEFGH][0-9]{2}'), false) as is_lfb_station
    from names n
    left join codes c on c.station_name = n.station_name
    where n.station_name is not null
)

select
    s.station_name,
    s.station_code,
    s.is_lfb_station,
    iff(s.is_lfb_station, h.borough_code, null) as home_borough_code,
    iff(s.is_lfb_station, h.share, null) as home_borough_share
from stations s
left join home_borough h on h.station_name = s.station_name
