# Semantic layer

The semantic layer gives the data its business meaning: what each table stands for, and how each figure is calculated.
With it, everyone who asks "how fast do fire engines arrive?" gets the same answer.

**We have no separate semantic layer tool**, such as dbt's Semantic Layer or Snowflake semantic views. The `marts` schema
does the job instead:

| Part | Where | What it gives |
|---|---|---|
| Business terms | dimensions and facts in `marts` | Clear names, such as `dim_station` and `travel_time_seconds` |
| Metrics | `rpt_` tables in `marts` | One agreed calculation per question |
| Descriptions | `_marts.yml` and `_reports.yml`, shown in dbt docs | What each table and column means |

```
raw -> staging -> curated -> marts: facts + dimensions -> marts: rpt_ tables -> dashboard
                             |-------------- semantic layer --------------|
```

The dashboard reads only the `rpt_` tables. It does add some of them up itself, for example for the London averages.

## What we measure

| Fact | One row is | Use it for |
|---|---|---|
| `fct_incident` | one incident (999 call) | Number of incidents, attendance time, engines attending, cost |
| `fct_mobilisation` | one fire engine sent to an incident | Turnout and travel time, delays, station workload |

## How we can slice it

| Dimension | Examples | Incidents | Mobilisations |
|---|---|:---:|:---:|
| `dim_date` | year, month, weekend | ✓ | ✓ |
| `dim_time_of_day` | hour, day period | ✓ | ✓ |
| `dim_location` | borough, ward | ✓ | ✓ |
| `dim_borough`, through `dim_location` | Inner or Outer London, population, deprivation | ✓ | ✓ |
| `dim_station` | station, home borough | ✓ | ✓ |
| `dim_incident_type` | fire, false alarm, special service | ✓ | ✓ |
| `dim_property` | dwelling, outdoor | ✓ | ✓ |
| `dim_delay_code` | traffic, wrong address | | ✓ |
| `dim_mobilisation_type` | home or other station | | ✓ |

`dim_station` has several roles. Choose the key that fits the question: the station whose area the incident is in
(`ground_station_key`), or the station that sent the engine (`deployed_from_station_key`).

## Metrics

| Metric | Definition | Table |
|---|---|---|
| Mean attendance time | Average of `first_pump_attendance_seconds` | `rpt_q01_…` |
| 90th percentile attendance time | The time that one in ten incidents exceeds | `rpt_q01_…` |
| Share within target | Incidents with attendance time of 360 s or less / incidents with a known attendance time | `rpt_q02_…` |
| Extra travel time per delay reason | Mean travel time for the reason minus that for "Not held up", separately for 1st and 2nd engines | `rpt_q03_delay_reasons_by_engine` |
| Hourly share | Incidents in the hour / all incidents of that type | `rpt_q04_…` |
| Seasonal index | Fires per day in the month / fires per day over the year × 100 | `rpt_q05_…` |
| Engines per hour | Engines sent in a six-hour period / days / 6, for 2015-2025 | `rpt_q06_station_peak_vs_night` |
| Incidents per 1,000 residents | Yearly average for 2019-2023 / population × 1,000 | `rpt_q07_…` |
| Dwelling fires per 1,000 households | Yearly average for 2019-2023 / households × 1,000 | `rpt_q08_…` |
| Mean engines per incident | Average of `num_pumps_attending` | `rpt_q10_…` |
| Share outside home borough | Engines sent to another borough than the station's own / engines with a known incident borough | `rpt_q11_…` |

Q9 uses the mean attendance time for 2019-2023. Q12 has no metric for vehicle types, because the data does not contain them.

## Business terms

| Term | Meaning |
|---|---|
| Attendance time | Seconds until the first engine arrives. It is turnout time plus travel time |
| Dwelling fire | `incident_group = 'Fire'` and `property_category = 'Dwelling'` |
| Outdoor fire | `incident_group = 'Fire'` and `property_category = 'Outdoor'` |
| Night | 00:00 to 05:59 |
| Home borough | The borough with most of the incidents in the station's area. We derive it, because the source does not say |
| Delayed | Has a delay code other than 12, "Not held up" |

## Rules for correct numbers

1. **Don't add up times.** Use an average or a percentile. Counts, engines and cost can be added up.
2. **Don't average averages.** Go back to the fact table, or weight by the number of incidents.
3. **Don't join the two facts row by row.** An incident can have many engines, so its cost would be counted several
   times. Add up each fact first, then join the results.
4. **Don't add up population over wards.** Use `dim_borough`, which has one row per borough.
5. **Watch the `-1` rows.** They mean "unknown". Leave them out when you compare boroughs or stations.
6. **Leave out missing attendance times.** 7.4 % of incidents have none. Averages skip them, but a count does not.

## Example

Mean attendance time per borough in 2025:

```sql
select
    b.borough_name,
    count(*) as incidents,
    avg(f.first_pump_attendance_seconds) as mean_attendance_seconds
from marts.fct_incident f
join marts.dim_date d on d.date_key = f.call_date_key
join marts.dim_location l on l.location_key = f.location_key
join marts.dim_borough b on b.borough_key = l.borough_key
where d.year = 2025
    and b.borough_key <> -1
    and f.first_pump_attendance_seconds is not null
group by b.borough_name
order by mean_attendance_seconds;
```

## What is missing

The metrics are fixed tables. Another combination, such as the share within target per *station*, needs a new query that
repeats the definition. A real semantic layer would define each metric once and work out any combination from it.
For 12 fixed questions the `rpt_` tables are enough. If more people start to ask their own questions, Snowflake
semantic views or dbt's Semantic Layer would be the next step.

More detail: [`star_model.md`](star_model.md) for all columns, [`SPEC.md`](SPEC.md) section 5 for the definitions, and
[`FINDINGS.md`](FINDINGS.md) for the answers.
