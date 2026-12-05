# Star Model (Constellation) — LFB Incidents & Mobilisations

Design proposal for Phase 2. It is based on the findings in [`data_profile.md`](data_profile.md).

## 1. Layers

```
data/raw/*.csv|xlsx ──load_raw (Python, COPY)──► raw ──► staging ──► curated ──► marts
```

| Layer | Materialisation | What happens there | Why |
|---|---|---|---|
| `raw` | tables, **all columns TEXT**, + `_source_file`, `_source_row`, `_loaded_at` | 1:1 copy of the files (2 tables: `raw.incidents`, `raw.mobilisations`). Column names are lower-cased with non-alphanumerics replaced by `_`. | We never lose data to a failed cast. If something looks wrong we can always compare with the file. |
| `staging` | **views** | rename to meaningful snake_case, `NULL`/empty → NULL, cast types, parse every date format, normalise `IncidentNumber`. **No rows removed.** | Cheap (no storage) and always in sync with `raw`. One place where "text → types" happens. |
| `curated` | tables | clean & conform: de-duplicate, trim, standardise names, fix anomalies, add quality flags, link mobilisations to incidents. | Business-ready, trusted data. Heavy logic runs once and is stored. |
| `marts` | tables | star schema: dimensions with surrogate keys + 2 fact tables. | Fast, simple queries for BI / analysts. |

**Idempotency:** `load_raw` truncates and reloads each `raw` table inside one transaction, and
dbt rebuilds the downstream tables. Re-running the DAG therefore always gives the same result and never duplicates rows.

### Planned dbt models

| staging (views) | curated (tables) | marts (tables) |
|---|---|---|
| `stg_incidents` | `cur_incidents` (1 row / incident) | `dim_date`, `dim_time_of_day`, `dim_location`, `dim_station`, `dim_incident_type`, `dim_property` |
| `stg_mobilisations` | `cur_mobilisations` (1 row / mobilisation, de-duplicated, linked to incident) | `dim_delay_code`, `dim_mobilisation_type` |
| | `cur_stations` (union of all station names / codes) | `fct_incident`, `fct_mobilisation` |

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
| `mobilised_at`, `arrived_at`, `left_at` | timestamp | degenerate timestamps (for detail drill-down) |
| `turnout_time_seconds` | int | measure, non-additive (AVG) |
| `travel_time_seconds` | int | measure, non-additive (AVG) |
| `attendance_time_seconds` | int | measure, non-additive (AVG) |
| `on_scene_seconds` | int | measure (`left_at − arrived_at`), non-additive |
| `mobilisation_count` | int (= 1) | measure, additive (makes `SUM` work in BI tools) |
| `has_incident_record` | bool | data-quality flag (false for orphan mobilisations) |
| `is_zero_attendance` | bool | data-quality flag |

**Why two facts and not one?** They have **different grains**: one incident has 0…951 pumps.
Putting mobilisation measures on the incident row (or vice versa) would either lose detail or
double-count incident measures such as cost and number of calls. Two facts that share dimensions form a
**constellation**, and we compare them by *drilling across*: aggregate each fact separately
to the same dimension level, then join the results.

## 3. Dimensions

Every dimension has an integer **surrogate key** (`*_key`) and a **`-1` sentinel row**. A fact FK
is therefore never NULL, and the `relationships` tests can be strict.

- Surrogate keys: `row_number()` over the sorted natural key in dbt (marts are fully rebuilt on each run, so keys stay consistent with the facts).
- `dim_date` uses a "smart" key `YYYYMMDD` and `dim_time_of_day` uses the hour (0–23). Both are readable and stable.

| Dimension | Grain / natural key | Key attributes | Rows ≈ | Used by | `-1` row means |
|---|---|---|---:|---|---|
| **`dim_date`** ✱ | calendar day; generated spine **2009-01-01 → 2026-12-31** (not taken from the data) | date, year, quarter, month, month_name, year_month, ISO week, day_of_week, day_name, is_weekend | 6,574 | both | Unknown date |
| **`dim_time_of_day`** ✱ | hour 0–23 | hour_label (`08:00–08:59`), day_period (Night 0–5 / Morning 6–11 / Afternoon 12–17 / Evening 18–23) | 24 | both | Unknown hour |
| **`dim_location`** ✱ | borough code + ward code, as recorded | borough_code, borough_name, ward_code, ward_name (one standardised name per ward code) | ~1,000 | both (`fct_mobilisation` via its incident) | Unknown location (incident not in dataset) |
| **`dim_station`** ✱ (role-playing) | station **name** (incidents only have names) | station_name, station_code (NULL if unknown), is_lfb_station (3-character LFB code vs neighbouring brigade) | ~131 | both, 5 roles | Unknown / not applicable |
| **`dim_incident_type`** ✱ | group + stop code + special service type | incident_group, stop_code_description, special_service_type (`Not applicable` when not a special service) | ~40 | both | Unknown type |
| **`dim_property`** ✱ | property category + type | property_category, property_type (trimmed) | ~293 | both | Unknown property |
| `dim_delay_code` | `DelayCodeId` | delay_code_id, delay_description, is_delayed (false for code 12 "Not held up") | 10 | `fct_mobilisation` | No delay code recorded |
| `dim_mobilisation_type` (junk) | plus code + deployed-from location + performance reporting | plus_code, plus_code_description, deployed_from_location (`Home Station`/`Other Station`), performance_reporting (`1st pump`/`2nd pump`/`Not used`) | ~20 | `fct_mobilisation` | Unknown |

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
| Future end of data | – | `dim_date` runs to 2026-12-31, so newer LFB downloads still fit. Dates outside the spine map to `-1` (and a dbt test warns about it). |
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

    fct_incident {
        text incident_number PK
        int call_date_key FK
        int call_hour_key FK
        int incident_type_key FK
        int property_key FK
        int location_key FK
        int ground_station_key FK
        int first_pump_station_key FK
        int second_pump_station_key FK
        text address_qualifier
        text postcode_district
        int first_pump_attendance_seconds
        int second_pump_attendance_seconds
        int num_pumps_attending
        int pump_count
        int pump_minutes_rounded
        numeric notional_cost_gbp
        int num_calls
        int mobilisation_count
        bool has_mobilisation_records
        bool is_pump_minutes_outlier
    }
    fct_mobilisation {
        bigint resource_mobilisation_id PK
        text incident_number
        text resource_code
        int mobilised_date_key FK
        int call_hour_key FK
        int deployed_from_station_key FK
        int ground_station_key FK
        int incident_type_key FK
        int property_key FK
        int location_key FK
        int delay_code_key FK
        int mobilisation_type_key FK
        int pump_order
        timestamp mobilised_at
        int turnout_time_seconds
        int travel_time_seconds
        int attendance_time_seconds
        int on_scene_seconds
        int mobilisation_count
        bool has_incident_record
        bool is_zero_attendance
    }
    dim_date {
        int date_key PK
        date full_date
        int year
        int quarter
        int month
        text month_name
        text day_name
        bool is_weekend
    }
    dim_time_of_day {
        int hour_key PK
        text hour_label
        text day_period
    }
    dim_location {
        int location_key PK
        text borough_code
        text borough_name
        text ward_code
        text ward_name
    }
    dim_station {
        int station_key PK
        text station_name
        text station_code
        bool is_lfb_station
    }
    dim_incident_type {
        int incident_type_key PK
        text incident_group
        text stop_code_description
        text special_service_type
    }
    dim_property {
        int property_key PK
        text property_category
        text property_type
    }
    dim_delay_code {
        int delay_code_key PK
        int delay_code_id
        text delay_description
        bool is_delayed
    }
    dim_mobilisation_type {
        int mobilisation_type_key PK
        text plus_code
        text deployed_from_location
        text performance_reporting
    }
```

## 6. Business questions the model answers

1. **Response performance by area:** How has the average (and 90th percentile) *first-pump
   attendance time* changed per borough and year, and which boroughs most often miss LFB's
   6-minute target?
   `fct_incident` × `dim_location` × `dim_date`
2. **Cost of false alarms:** What share of incidents are false alarms (especially `AFA`,
   automatic fire alarms) per property type, and how much notional cost do they generate each year?
   `fct_incident` × `dim_incident_type` × `dim_property` × `dim_date`
3. **Delays and time of day:** What are the most common delay reasons, and how much longer is
   the travel time of delayed pumps, per day period (night / morning / afternoon / evening)?
   `fct_mobilisation` × `dim_delay_code` × `dim_time_of_day`
4. **Cross-boundary support:** Which stations most often send pumps into *other* stations'
   grounds (`deployed_from_station ≠ ground_station`), and what is their average travel time
   compared with home-ground attendances?
   `fct_mobilisation` × `dim_station` (two roles) × `dim_mobilisation_type`
5. **Drill-across workload:** Per borough and month, how many incidents occurred, how many pumps
   were mobilised, and what is the average number of pumps per incident? This combines both facts
   through the conformed `dim_location` and `dim_date`.

## 7. Planned dbt tests (Phase 2)

- `unique` + `not_null` on every dimension surrogate key and both fact PKs (`incident_number`, `resource_mobilisation_id`).
- `not_null` + `relationships` from **every** fact FK to its dimension (they pass because of the `-1` rows).
- `accepted_values` on small domains (`incident_group`, `day_period`, `performance_reporting`).
- Custom tests: `turnout + travel = attendance` when all are present; fact row counts = curated row counts.
