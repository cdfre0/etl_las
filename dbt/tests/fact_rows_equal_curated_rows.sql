-- No row may be lost or multiplied between curated and marts.
select 'incidents' as failed
where (select count(*) from {{ ref('cur_incidents') }}) <> (select count(*) from {{ ref('fct_incident') }})
union all
select 'mobilisations'
where (select count(*) from {{ ref('cur_mobilisations') }})
    <> (select count(*) from {{ ref('fct_mobilisation') }})
