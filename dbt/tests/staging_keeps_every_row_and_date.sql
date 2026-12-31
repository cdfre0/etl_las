-- Staging must have as many rows as raw, and every non-empty date in raw must have been parsed.
-- Returns the checks that fail.
with raw_mobilisations as (
    select count(*) as n, count({{ clean('dateandtimemobile') }}) as mobile,
        count({{ clean('dateandtimeleft') }}) as left_scene,
        count({{ clean('dateandtimereturned') }}) as returned
    from {{ source('raw', 'mobilisations') }}
),
parsed as (
    select count(*) as n, count(mobile_at) as mobile, count(left_at) as left_scene,
        count(returned_at) as returned
    from {{ ref('stg_mobilisations') }}
)
select 'mobilisations' as failed from raw_mobilisations r, parsed p
where r.n <> p.n or r.mobile <> p.mobile or r.left_scene <> p.left_scene or r.returned <> p.returned
union all
select 'incidents'
where (select count(*) from {{ source('raw', 'incidents') }})
    <> (select count(*) from {{ ref('stg_incidents') }})
union all
select 'calendar year differs from the parsed date'
where exists (select 1 from {{ ref('stg_incidents') }} where call_year <> year(call_date))
union all
select 'hour differs from the parsed time'
where exists (select 1 from {{ ref('stg_incidents') }} where call_hour <> hour(call_time))
