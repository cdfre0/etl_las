# Star Model (Constellation) — LFB Incidents & Mobilisations

The warehouse as built. The design follows from the findings in [`data_profile.md`](data_profile.md), and the reasons
for later changes are in [`DECISIONS.md`](DECISIONS.md).

## 1. Layers

```
data/raw/*.csv|xlsx ──load_raw (Python)──► raw ──► staging ──► curated ──► marts ──► Streamlit
```

| Layer | Materialisation | What happens there | Why |
|---|---|---|---|
| `raw` | tables, **all columns TEXT**, + `_source_file`, `_source_row`, `_loaded_at` | 1:1 copy of the files: `raw.incidents`, `raw.mobilisations`, and the Census, deprivation and borough tables. Column names are lower-cased with non-alphanumerics replaced by `_`. | We never lose data to a failed cast. If something looks wrong we can always compare with the file. |
| `staging` | **views** | rename to meaningful snake_case, `NULL`/empty → NULL, cast types, parse every date format, normalise `IncidentNumber`, convert mobilisation times from GMT to London time. **No rows removed.** | Cheap (no storage) and always in sync with `raw`. One place where "text → types" happens. |
| `curated` | tables | clean & conform: de-duplicate, trim, standardise names, fix anomalies, add quality flags, link mobilisations to incidents. | Business-ready, trusted data. Heavy logic runs once and is stored. |
| `marts` | tables | star schema: dimensions with surrogate keys + 2 fact tables, and one or more `rpt_` tables per question. | Fast, simple queries for BI / analysts. |

**Idempotency:** `load_raw` fills a temporary table, checks the row counts and then replaces the `raw` table in one statement, and
dbt rebuilds the downstream tables. Airflow runs all steps in order (`airflow/dags/lfb_pipeline.py`). Re-running the pipeline therefore always gives the same result and never duplicates rows.

### dbt models

| staging (views) | curated (tables) | marts (tables) |
|---|---|---|
| `stg_incidents`, `stg_mobilisations` | `cur_incidents` (1 row / incident), `cur_mobilisations` (1 row / mobilisation, de-duplicated) | `fct_incident`, `fct_mobilisation` |
| 6 views on the Census, deprivation and borough data | `cur_boroughs` (1 row / borough), `cur_stations` (all station names, codes and home boroughs) | 9 dimensions, see section 3 |
| | | `rpt_` tables, see section 6 |

## 2. Fact tables

### `fct_incident`: one row per incident

- **Grain:** one 999 incident (`IncidentNumber`). ≈ 2.04 M rows.
- **Business process:** "an incident was reported and LFB responded".

| Column | Type | Role |
|---|---|---|
| `incident_number` | text, **PK** | degenerate dimension |
| `call_date_key` | int → `dim_date` | FK (date of call) |
| `call_hour_key` | int → `dim_time_of_day` | FK (hour of call) |
| `incident_type_key` | int → `dim_incident_type` | FK |
| `property_key` | int → `dim_property` | FK |
| `location_key` | int → `dim_location` | FK |
| `ground_station_key` | int → `dim_station` | FK, role "station ground the incident is in" |
| `first_pump_station_key` | int → `dim_station` | FK, role "station the 1st pump came from" |
| `second_pump_station_key` | int → `dim_station` | FK, role "station the 2nd pump came from" (`-1` = not applicable) |
| `address_qualifier` | text | degenerate dimension (11 values, describes the incident's location accuracy) |
| `postcode_district` | text | degenerate dimension |
| `first_pump_attendance_seconds` | int | measure, **non-additive** (use AVG / percentiles) |
| `second_pump_attendance_seconds` | int | measure, non-additive |
| `num_stations_with_pumps_attending` | int | measure, additive |
| `num_pumps_attending` | int | measure, additive |
| `pump_count` | int | measure, additive |
| `pump_minutes_rounded` | int | measure, additive |
| `notional_cost_gbp` | numeric | measure, additive |
| `num_calls` | int | measure, additive |
| `mobilisation_count` | int | measure, additive (from `cur_mobilisations`; 0 allowed) |
| `has_mobilisation_records` | bool | data-quality flag |
| `is_pump_minutes_outlier` | bool | data-quality flag (> 1,440 pump-minutes per pump) |

### `fct_mobilisation`: one row per pump mobilisation

- **Grain:** one resource (fire engine) mobilised to one incident (`ResourceMobilisationId`). ≈ 2.88 M rows.
- **Business process:** "a pump was dispatched, drove to and worked at an incident".

| Column | Type | Role |
|---|---|---|
| `resource_mobilisation_id` | bigint, **PK** | degenerate dimension |
| `incident_number` | text | degenerate dimension, the drill-across link to `fct_incident` (deliberately **not** an FK between facts) |
| `resource_code` | text | degenerate dimension (appliance id, e.g. `A392`) |
| `mobilised_date_key` | int → `dim_date` | FK |
| `call_hour_key` | int → `dim_time_of_day` | FK |
| `deployed_from_station_key` | int → `dim_station` | FK, role "station the pump came from" |
| `ground_station_key` | int → `dim_station` | FK, role "station ground of the incident" (inherited from incident) |
| `incident_type_key` | int → `dim_incident_type` | FK (inherited from incident) |
| `property_key` | int → `dim_property` | FK (inherited from incident) |
| `location_key` | int → `dim_location` | FK (inherited from incident) |
| `delay_code_key` | int → `dim_delay_code` | FK (`-1` = no delay code recorded) |
| `mobilisation_type_key` | int → `dim_mobilisation_type` | FK (junk dimension) |
| `pump_order` | int | degenerate attribute (1 = first pump, …) |
| `mobilised_at`, `arrived_at`, `left_at` | timestamp | degenerate timestamps in London time (for detail drill-down) |
| `turnout_time_seconds` | int | measure, non-additive (AVG) |
| `travel_time_seconds` | int | measure, non-additive (AVG) |
| `attendance_time_seconds` | int | measure, non-additive (AVG) |
| `on_scene_seconds` | int | measure (time from arrival to leaving, from the GMT values), non-additive |
| `mobilisation_count` | int (= 1) | measure, additive (makes `SUM` work in BI tools) |
| `has_incident_record` | bool | data-quality flag (false for orphan mobilisations) |
| `is_zero_attendance` | bool | data-quality flag |

**Why two facts and not one?** They have **different grains**: one incident has 0 to 14 mobilisation rows.
Putting mobilisation measures on the incident row (or vice versa) would either lose detail or
double-count incident measures such as cost and number of calls. Two facts that share dimensions form a
**constellation**, and we compare them by *drilling across*: aggregate each fact separately
to the same dimension level, then join the results.

## 3. Dimensions

Every dimension has an integer **surrogate key** (`*_key`) and a **`-1` sentinel row**. A fact FK
is therefore never NULL, and the `relationships` tests can be strict.

- Surrogate keys: `row_number()` over the sorted natural key in dbt (marts are fully rebuilt on each run, so keys stay consistent with the facts).
- `dim_date` uses a "smart" key `YYYYMMDD` and `dim_time_of_day` uses the hour (0–23). Both are readable and stable.

| Dimension | Grain / natural key | Key attributes | Rows (without `-1`) | Used by | `-1` row means |
|---|---|---|---:|---|---|
| **`dim_date`** ✱ | calendar day; generated spine **2009-01-01 → 2026-12-31** (not taken from the data) | full_date, year, quarter, month, month_name, year_month, ISO week, day_of_week, day_name, is_weekend | 6,574 | both | Unknown date |
| **`dim_time_of_day`** ✱ | hour 0–23 | hour_label (`08:00–08:59`), day_period (Night 0–5 / Morning 6–11 / Afternoon 12–17 / Evening 18–23) | 24 | both | Unknown hour |
| **`dim_location`** ✱ | borough code + ward code, as recorded | borough_key → `dim_borough`, borough_code, borough_name, ward_code, ward_name (one standardised name per ward code) | 1,310 | both (`fct_mobilisation` via its incident) | Unknown location (incident not in dataset) |
| **`dim_station`** ✱ (role-playing) | station **name** (incidents only have names) | station_name, station_code (NULL if unknown), is_lfb_station (code `A`, `E`, `F`, `G` or `H` + 2 digits), home_borough_key → `dim_borough` and home_borough_share (derived) | 131 | both, 5 roles | Unknown / not applicable |
| **`dim_incident_type`** ✱ | group + stop code + special service type | incident_group, stop_code_description, special_service_type (`Not applicable` when not a special service) | 47 | both | Unknown type |
| **`dim_property`** ✱ | property category + type | property_category, property_type (trimmed) | 292 | both | Unknown property |
| **`dim_borough`** | borough code | borough_code, borough_name, inner_outer_london, population, households, pct_households_no_car, pct_social_rented, pct_households_deprived, imd_average_score | 33 | `dim_location`, `dim_station` | Unknown borough |
| `dim_delay_code` | `DelayCodeId` | delay_code_id, delay_description, is_delayed (false for code 12 "Not held up") | 10 | `fct_mobilisation` | No delay code recorded |
| `dim_mobilisation_type` (junk) | plus code + deployed-from location + performance reporting | plus_code, plus_code_description, deployed_from_location (`Home Station`/`Other Station`), performance_reporting (`1st pump`/`2nd pump`/`Not used`) | 23 | `fct_mobilisation` | Unknown |

**Why a separate `dim_borough`?** Census and deprivation figures exist per borough. On `dim_location` they would repeat for
every ward, and adding them up would count each borough many times. `dim_borough` hangs off `dim_location` and
`dim_station` (a small snowflake), so each figure exists once.

**Home borough of a station:** not in the source. It is the borough with the most incidents in the station's area, and
`home_borough_share` says how large that part is. Below 0.6 it is treated as uncertain.

### Bus matrix

Which dimension describes which process. A row with two marks can be used to compare both facts.

| Dimension | `fct_incident` | `fct_mobilisation` |
|---|:---:|:---:|
| `dim_date` | ✓ call date | ✓ mobilised date |
| `dim_time_of_day` | ✓ | ✓ |
| `dim_location` (and through it `dim_borough`) | ✓ | ✓ via its incident |
| `dim_station` | ✓ ground, first pump, second pump | ✓ deployed from, ground |
| `dim_incident_type` | ✓ | ✓ via its incident |
| `dim_property` | ✓ | ✓ via its incident |
| `dim_delay_code` | | ✓ |
| `dim_mobilisation_type` | | ✓ |

✱ = **conformed** (shared by both facts with the same keys and meaning).

**Why a junk dimension?** Plus code, deployed-from location and performance reporting are three
small flags. Three separate dimensions would be overkill, and keeping them as text in the fact
would waste space. Combining them into one small table is a standard Kimball pattern.

**Why `dim_location` at borough + ward level and not snowflaked?** The data has wards that appear
in more than one borough (boundary changes, see profile §3). A separate `dim_borough` → `dim_ward`
hierarchy would break, while one flat location row per (borough, ward) combination stays correct
and keeps queries to a single join.

**Why hour and not minute for time of day?** Both datasets provide `HourOfCall`, and hourly
patterns answer the business questions. 24 rows are easy to read; 1,440 minute rows would add
nothing for this project.

## 4. Handling the date-range and coverage mismatches

The two datasets cover the same period (**2009-01-01 → 2026-09-30**) but do not match row for row
(profile §5). Nothing is dropped silently:

| Situation | Rows | Handling |
|---|---:|---|
| Mobilisation with **no matching incident** (incl. the whole day 2023-12-31, which is missing from the incident files) | 9,976 | `cur_mobilisations` is built with a **LEFT JOIN** to `cur_incidents`. The row is kept: its own FKs (date, hour, station, delay, type) are filled from the mobilisation, while the incident-derived FKs (`location_key`, `incident_type_key`, `property_key`, `ground_station_key`) are `-1`. `has_incident_record = false`. |
| Incident with **no mobilisations** | 150,958 | Kept in `fct_incident` with `mobilisation_count = 0` and `has_mobilisation_records = false`. |
| A day with no incidents (2023-12-31) | 1 day | `dim_date` is a **generated calendar**, not derived from facts, so the day exists and shows 0 incidents (not a missing row). |
| Future end of data | – | `dim_date` runs to 2026-12-31, so newer LFB downloads still fit. Dates outside the spine map to `-1`. |
| `DateAndTimeReturned` only filled until 2017 | – | Not used as a measure. |

A dbt test will also check that **row counts are preserved**: every row of `cur_incidents`
is in `fct_incident`, and every row of `cur_mobilisations` is in `fct_mobilisation`.

## 5. ER diagram

```mermaid
erDiagram
    dim_date              ||--o{ fct_incident     : "call_date_key"
    dim_time_of_day       ||--o{ fct_incident     : "call_hour_key"
    dim_incident_type     ||--o{ fct_incident     : "incident_type_key"
    dim_property          ||--o{ fct_incident     : "property_key"
    dim_location          ||--o{ fct_incident     : "location_key"
    dim_station           ||--o{ fct_incident     : "ground / first_pump / second_pump station_key"

    dim_date              ||--o{ fct_mobilisation : "mobilised_date_key"
    dim_time_of_day       ||--o{ fct_mobilisation : "call_hour_key"
    dim_incident_type     ||--o{ fct_mobilisation : "incident_type_key"
    dim_property          ||--o{ fct_mobilisation : "property_key"
    dim_location          ||--o{ fct_mobilisation : "location_key"
    dim_station           ||--o{ fct_mobilisation : "deployed_from / ground station_key"
    dim_delay_code        ||--o{ fct_mobilisation : "delay_code_key"
    dim_mobilisation_type ||--o{ fct_mobilisation : "mobilisation_type_key"

    dim_borough           ||--o{ dim_location     : "borough_key"
    dim_borough           ||--o{ dim_station      : "home_borough_key"

    fct_incident {
        text incident_number PK
        number call_date_key FK
        number call_hour_key FK
        number incident_type_key FK
        number property_key FK
        number location_key FK
        number ground_station_key FK
        number first_pump_station_key FK
        number second_pump_station_key FK
        text address_qualifier
        text postcode_district
        number first_pump_attendance_seconds
        number second_pump_attendance_seconds
        number num_stations_with_pumps_attending
        number num_pumps_attending
        number pump_count
        number pump_minutes_rounded
        number notional_cost_gbp
        number num_calls
        number mobilisation_count
        bool has_mobilisation_records
        bool is_pump_minutes_outlier
    }
    fct_mobilisation {
        number resource_mobilisation_id PK
        text incident_number
        text resource_code
        number mobilised_date_key FK
        number call_hour_key FK
        number deployed_from_station_key FK
        number ground_station_key FK
        number incident_type_key FK
        number property_key FK
        number location_key FK
        number delay_code_key FK
        number mobilisation_type_key FK
        number pump_order
        timestamp mobilised_at
        timestamp arrived_at
        timestamp left_at
        number turnout_time_seconds
        number travel_time_seconds
        number attendance_time_seconds
        number on_scene_seconds
        number mobilisation_count
        bool has_incident_record
        bool is_zero_attendance
    }
    dim_borough {
        number borough_key PK
        text borough_code
        text borough_name
        text inner_outer_london
        number population
        number households
        number pct_households_no_car
        number pct_social_rented
        number pct_households_deprived
        number imd_average_score
    }
    dim_date {
        number date_key PK
        date full_date
        number year
        number quarter
        number month
        text month_name
        text year_month
        number iso_week
        number day_of_week
        text day_name
        bool is_weekend
    }
    dim_delay_code {
        number delay_code_key PK
        number delay_code_id
        text delay_description
        bool is_delayed
    }
    dim_incident_type {
        number incident_type_key PK
        text incident_group
        text stop_code_description
        text special_service_type
    }
    dim_location {
        number location_key PK
        number borough_key FK
        text borough_code
        text borough_name
        text ward_code
        text ward_name
    }
    dim_mobilisation_type {
        number mobilisation_type_key PK
        text plus_code
        text plus_code_description
        text deployed_from_location
        text performance_reporting
    }
    dim_property {
        number property_key PK
        text property_category
        text property_type
    }
    dim_station {
        number station_key PK
        text station_name
        text station_code
        bool is_lfb_station
        number home_borough_key FK
        number home_borough_share
    }
    dim_time_of_day {
        number hour_key PK
        text hour_label
        text day_period
    }
```

## 6. Tables per question

Answers are in [`FINDINGS.md`](FINDINGS.md). Every column is described in `dbt/models/marts/reports/_reports.yml`.

| Question | Table | Based on |
|---|---|---|
| Q1 | `rpt_q01_attendance_by_borough_year`, `rpt_q01_attendance_trend` | `fct_incident` |
| Q2 | `rpt_q02_target_by_area` | `fct_incident` |
| Q3 | `rpt_q03_delay_reasons`, `rpt_q03_delay_reasons_by_engine` | `fct_mobilisation` |
| Q4 | `rpt_q04_hourly_profile` | `fct_incident` |
| Q5 | `rpt_q05_seasonality` | `fct_incident` |
| Q6 | `rpt_q06_station_load_by_hour`, `rpt_q06_station_peak_vs_night` | `fct_mobilisation` |
| Q6 | `rpt_q06_ground_load_by_hour` | `fct_incident` |
| Q7 | `rpt_q07_deprivation` | `fct_incident`, `dim_borough` |
| Q8 | `rpt_q08_social_housing` | `fct_incident`, `dim_borough` |
| Q9 | `rpt_q09_car_ownership` | `fct_incident`, `dim_borough` |
| Q7-Q9 | `rpt_borough_correlations` | the three tables above |
| Q10 | `rpt_q10_pumps_by_incident_type`, `rpt_q10_pumps_by_fire_property` | `fct_incident` |
| Q11 | `rpt_q11_out_of_borough`, `rpt_q11_out_of_borough_by_year` | `fct_mobilisation` |
| Q12 | `rpt_q12_pump_order_by_type` | `fct_mobilisation` |

## 7. dbt tests

- `unique` + `not_null` on every dimension surrogate key and both fact PKs (`incident_number`, `resource_mobilisation_id`).
- `not_null` + `relationships` from **every** fact FK to its dimension (they pass because of the `-1` rows).
- `accepted_values` on small domains.
- Custom tests in `dbt/tests/`: no rows or dates lost in staging, fact row counts = curated row counts,
  `turnout + travel = attendance`, mobilisation date = call date (except around midnight), and question tables add up to
  the facts.
