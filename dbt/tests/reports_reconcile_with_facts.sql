-- Totals in the question tables must equal the facts. Returns the questions that differ.
with facts as (
    select
        (select count(*) from {{ ref('fct_incident') }}) as incidents,
        (select count(*) from {{ ref('fct_mobilisation') }}) as mobilisations,
        (select count(first_pump_attendance_seconds) from {{ ref('fct_incident') }}
         where call_date_key < 20260101) as timed_to_2025,
        (select sum(num_pumps_attending) from {{ ref('fct_incident') }}) as pumps_attending,
        (select count(*) from {{ ref('fct_mobilisation') }} where incident_type_key <> -1) as typed
)
select 'Q1' as failed from facts
where timed_to_2025 <> (select sum(incidents) from {{ ref('rpt_q01_attendance_by_borough_year') }})
union all
select 'Q3' from facts
where mobilisations <> (select sum(mobilisations) from {{ ref('rpt_q03_delay_reasons') }})
union all
select 'Q4' from facts
where incidents <> (select sum(incidents) from {{ ref('rpt_q04_hourly_profile') }}
                    where incident_type = 'All incidents')
union all
select 'Q10' from facts
where pumps_attending <> (select sum(pumps_attending) from {{ ref('rpt_q10_pumps_by_incident_type') }})
union all
select 'Q12' from facts
where typed <> (select sum(mobilisations) from {{ ref('rpt_q12_pump_order_by_type') }})
