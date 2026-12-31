# Specification: LFB Data Warehouse

**Status: APPROVED on 2026-12-31.** Agents must not edit this file.
If something here turns out to be wrong, the agent logs it in `docs/BLOCKED.md`.

## 1. Goal

A dimensional (Kimball) warehouse on London Fire Brigade data with two fact tables, and a
Streamlit dashboard that answers the 12 questions in the project brief (proposition 1).

**Stack:** Snowflake, dbt Core, Streamlit in Snowflake, and a Python loader.

**Related documents**
- `docs/data_profile.md`: facts about the LFB source files.
- `docs/star_model.md`: detailed table design. Where it differs from this file, **this file wins**.

## 2. Sources

All files are under `data/raw/` (not in git).

| Source | Files | Raw table(s) |
|---|---|---|
| LFB incidents | 3 files in `incidents/` | `raw.incidents` |
| LFB mobilisations | 4 files in `mobilisations/` | `raw.mobilisations` |
| Census 2021 | `census2021/<table>/*-ltla.csv` for TS001, TS011, TS045, TS054 | one per table |
| Deprivation (IoD 2025) | `imd2025/`, sheet `IMD` | `raw.imd_2025` |
| London Borough Profiles | `borough_profiles/` (unofficial copy) | `raw.borough_profiles` |

- The brief lists TS058 as household deprivation. It is actually *distance travelled to work*.
  Household deprivation is **TS011**, so TS011 is used.
- `Metadata.xlsx` files are reference material and are not loaded.
- From Borough Profiles, only the Inner/Outer London column is used. Its other figures are old.

## 3. Architecture

`files -> raw -> staging -> curated -> marts -> Streamlit`, all in database `lfb_dev`.

| Schema | Built by | Content |
|---|---|---|
| `raw` | Python loader | Exact copy, all columns text, plus `_source_file`, `_source_row`, `_loaded_at` |
| `staging` | dbt views | Renamed and typed. No rows removed |
| `curated` | dbt tables | De-duplicated, standardised, flagged. Plays the role of `intermediate/` in the brief |
| `marts` | dbt tables | Facts and dimensions |

- Re-running the loader or dbt must give the same result and never duplicate rows.
- A failed load must leave the previous version of the table intact.
- dbt schema names must be exactly those above, without a target prefix.

## 4. Changes to `star_model.md`

1. **New `dim_borough`**: one row per borough (33, plus the `-1` row), keyed by borough code.
   Holds Inner/Outer London, population, households, % households without a car, % social rented,
   % households deprived in at least one dimension, and IMD average score.
2. **`dim_location` gets `borough_key`**, pointing to `dim_borough`. Borough figures are never stored
   on ward rows, because summing them would multiply the population.
3. **`dim_station` gets `home_borough_key` and `home_borough_share`** (see Q11).
4. The target platform is Snowflake. Any wording that implies another database is obsolete.

## 5. Questions and definitions

"Attendance time" is the first pump's attendance time. Rows without one are excluded from averages.
LFB caps it at 1,200 seconds, so the dashboard must say that averages are of capped values.

| # | Question | How it is answered |
|---|---|---|
| 1 | Attendance time by borough over 15 years | Mean and 90th percentile per borough and year, with a trend slope per borough |
| 2 | Share meeting the 6-minute target, Inner vs Outer | Share of incidents with attendance time <= 360 s |
| 3 | Delay reasons and their effect | Mean travel time per delay code compared with code 12, "Not held up". Rows with no code are excluded and counted. **Limitation:** the source merges traffic and roadworks into one code, so roadworks cannot be isolated |
| 4 | Incidents by hour of day | Hourly profile (% of the group's total) for dwelling fires and for false alarms |
| 5 | Seasonality | Monthly average for outdoor fires and dwelling fires, full years only |
| 6 | Station load, peak vs night | Pumps mobilised per deploying station by hour and day period, plus `num_pumps_attending` by station ground |
| 7 | Deprivation vs incidents per 1,000 residents | IMD average score vs annual average incidents 2019-2023 / TS001 population |
| 8 | Social housing vs dwelling fires | % social rented (TS054) vs annual average dwelling fires 2019-2023 per 1,000 households |
| 9 | Car ownership vs attendance time | % households without a car (TS045) vs mean attendance time 2019-2023 |
| 10 | Pumps sent per incident type | Mean `num_pumps_attending` by incident type, and for fires by property category |
| 11 | Stations working outside their home borough | Share of mobilisations to an incident outside the station's home borough |
| 12 | Vehicle types (Pump / Aerial / FRU) | **Expected not answerable**, see below |

- **Dwelling fire:** `incident_group = 'Fire'` and `property_category = 'Dwelling'`.
  **Outdoor fire:** the same with category `Outdoor`.
- **Q7-Q9:** 2019-2023 is centred on the 2021 Census. With only 33 boroughs these are correlations, not
  causes, and the dashboard must say so. The City of London has very few residents, so results are
  shown with and without it.
- **Q11:** the source does not give a station's borough. It is derived as the borough with the most
  incidents in that station's ground. In 2009-2017 data, 8 of 102 station grounds had under 60 % of
  incidents in one borough, so `home_borough_share` is shown. Neighbouring brigades are excluded.
- **Q12:** the source describes pumps only and has no vehicle-type column. Resource codes in the 2021+
  files end only in 1 or 2. Task 1.5 checks the older files. If confirmed, the dashboard explains the
  limitation and shows pump order and home/other station by incident type instead.
  Vehicle types must never be guessed.

## 6. Required results

Checked by automated acceptance tests. Counts come from `data_profile.md`.

| Check | Expected |
|---|---:|
| `raw.incidents` rows | 2,044,056 |
| `raw.mobilisations` rows | 2,889,263 |
| `marts.fct_incident` rows | 2,044,056 |
| `marts.fct_mobilisation` rows | 2,883,026 |
| Mobilisations with `has_incident_record = false` | 9,976 |
| Incidents with `mobilisation_count = 0` | 150,958 |
| `dim_borough` rows excluding `-1` | 33, with no missing figures |
| Total borough population | equals the TS001 London total |
| `turnout + travel = attendance` where all are present | no exceptions |

Also required:
- Every key is `unique` and `not_null`; every fact foreign key has a `relationships` test.
- Each of the 12 questions has a dashboard section with a chart or stated limitation, and a short finding.
- Numbers on the dashboard match a direct SQL query on `marts`.

## 7. Rules for agents

- Use only role `lfb_role`, warehouse `lfb_wh` and database `lfb_dev`. Never use `ACCOUNTADMIN`.
- Never create or enable Snowflake features billed outside the warehouse (Snowpipe, serverless tasks,
  search optimization, query acceleration, Cortex AI functions, and similar). The 20-credit monitor
  does not cover them.
- Read connection details from environment variables. This repo is **public**: never commit the
  account identifier, keys or `.env`, and never print the private key.
- Work on a branch. Never push to `main`.
- Never weaken, skip or delete a test to make it pass.
- Never invent data or fill gaps with guesses.
- Aggregate each fact separately before joining the two.

## 8. Out of scope

Scheduling/orchestration, incremental loads, predictive models, ward-level Census data, and the
optional Census tables (TS007A, TS044, TS058, TS067).
