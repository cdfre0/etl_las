# Data Profile — London Fire Brigade (LFB) Incidents & Mobilisations

Profiled on 2026-12-05 from the files in `data/raw/`. Every row of every file and sheet
was read with `polars` + `fastexcel` (calamine) in a throwaway Docker container.
`openpyxl` was not used.

## 1. Source files the pipeline expects

The source has **two datasets**, each split into several yearly files. The pipeline expects
**exactly** these paths and names. The loader fails with a clear error if one is missing.

| # | Path (relative to repo root) | Format | Sheet | Rows | Columns | Years (`CalYear`) |
|---|---|---|---|---:|---:|---|
| 1 | `data/raw/incidents/LFB Incident data from 2009 - 2017.csv` | CSV, UTF-8 **with BOM**, CRLF | – | 988,279 | 39 | 2009–2017 |
| 2 | `data/raw/incidents/LFB Incident data from 2018 - 2023.xlsx` | XLSX | `Sheet1` (only sheet) | 670,635 | 39 | 2018–2023 |
| 3 | `data/raw/incidents/LFB Incident data from 2024 onwards.xlsx` | XLSX | `Sheet1` (only sheet) | 385,142 | 39 | 2024–2026 |
| 4 | `data/raw/mobilisations/LFB Mobilisation data from January 2009 - 2014.xlsx` | XLSX | `Sheet1` (only sheet) | 901,788 | 22 | 2009–2014 |
| 5 | `data/raw/mobilisations/LFB Mobilisation data from 2015 - 2020.xlsx` | XLSX | `Sheet1` (only sheet) | 883,641 | 22 | 2015–2020 |
| 6 | `data/raw/mobilisations/LFB Mobilisation data from 2021 - 2024.csv` | CSV, UTF-8 **with BOM**, CRLF | – | 727,857 | **24** | 2021–2024 |
| 7 | `data/raw/mobilisations/LFB Mobilisation data from 2025.csv` | CSV, UTF-8 **with BOM**, CRLF | – | 375,977 | **24** | 2025–2026 |

**Totals:** 2,044,056 incident rows · 2,889,263 mobilisation rows.

Column dictionaries from LFB are kept in `docs/metadata/` (`Incidents Metadata.xlsx`,
`Mobilisations Metadata.xlsx`). They are for reference only and are **not** loaded into the database.

> Note: the "2024 onwards" and "2025" files are updated over time by LFB. The current copies run
> to **2026-09-30**. Anyone who downloads a newer copy will get more rows; the file names stay the same.

## 2. Format differences between files (why everything is loaded as text)

The same logical column is stored differently depending on the file:

| Column | CSV file(s) | XLSX file(s) |
|---|---|---|
| `IncidentNumber` (old format, ≤ early 2015) | `"235138081.00"` (decimal text) | numeric cell → `235138081` |
| `IncidentNumber` (new format) | `"000008-01012018"` | `"000008-01012018"` |
| `DateOfCall` | `"01-Jan-09"` (`DD-Mon-YY`) | date cell → `2018-01-01 00:00:00` |
| `TimeOfCall` | `"00:00:37"` | time cell → `1899-12-31 00:04:25` (Excel "time-only" epoch) |
| `DateAndTime*` (mobilisations) | 2021–24: `"01/01/2021 00:06:47"` (`DD/MM/YYYY HH:MI:SS`); **2025: `"01/01/2025 00:02"` (no seconds!)** | datetime cell |
| Missing values | literal text `NULL` **or** empty string | literal text `NULL` **or** empty cell |
| Integers (`CalYear`, counts) | `"2009"` | float cells (`2018.0`) |

**Decision:** the loader reads **every column as text**, from CSV and from XLSX (calamine
`dtypes="string"`). `raw` therefore holds exactly what is in the files, and all parsing happens
in dbt `staging`, where it is visible and testable. We verified that calamine's text output
is clean: integers come out without `.0`, datetimes as ISO `YYYY-MM-DD HH:MI:SS`, and `NULL`
text is preserved.

Mobilisation files 6 and 7 have **two extra columns**, `BoroughName` and `WardName`, which the
older files lack. `raw.mobilisations` uses the union of columns; older rows get NULL there.

## 3. Incidents dataset (files 1–3)

One row per incident (a 999 call LFB responded to or logged).

| Column | Inferred type | Nulls / `NULL` (all files) | Notes / anomalies |
|---|---|---:|---|
| `IncidentNumber` | text (key) | 0 | **Unique across all 3 files (2,044,056 distinct).** Two formats: digits (2009 – part of 2015) and `NNNNNN-DDMMYYYY` (from 2015). Strip trailing `.0`/`.00` before use. |
| `DateOfCall` | date | 0 | Range **2009-01-01 → 2026-09-30**. ⚠ **2023-12-31 has zero incidents** (file 2 ends 2023-12-30, file 3 starts 2024-01-01). |
| `CalYear` | int | 0 | Always equals `year(DateOfCall)` ✔ |
| `TimeOfCall` | time | 0 | See formats above. |
| `HourOfCall` | int 0–23 | 0 | Always equals `hour(TimeOfCall)` ✔ |
| `IncidentGroup` | text (3 values) | 175 | `Fire`, `False Alarm`, `Special Service`. The 175 NULLs are all in 2024+ (`StopCodeDescription` = `Alleged Fire Risk` / `Standby`). |
| `StopCodeDescription` | text (12 values) | 0 | `AFA`, `Special Service`, `False alarm - Good intent`, `Primary Fire`, `Secondary Fire`, … `Alleged Fire Risk` and `Standby` only appear from 2024. |
| `SpecialServiceType` | text (21 values) | 1,356,612 | Filled only when `IncidentGroup = 'Special Service'` (by design, not missing data). |
| `PropertyCategory` | text (9 values) | 48 | Each `PropertyType` belongs to exactly one category ✔ |
| `PropertyType` | text (293 values) | 48 | ⚠ **1.7 M values have trailing spaces** (`'Mosque '`) → trim. |
| `AddressQualifier` | text (11 values) | 1 | |
| `Postcode_full` | text | 1,054,783 | Redacted for dwellings (by design). |
| `Postcode_district` | text | 0 | e.g. `N2`. |
| `UPRN`, `USRN` | bigint | 141k / 163k `NULL` + **1.05 M zeros** | `0` means "not available" → treat as NULL. Not needed for analysis. |
| `IncGeo_BoroughCode` / `IncGeo_BoroughName` / `ProperCase` | text | 0 | 33 London boroughs; code ↔ name ↔ ProperCase is strictly 1:1 ✔ |
| `IncGeo_WardCode` | text | 744 | 899 distinct codes: old (pre-2014/2018/2022 boundary) and new ward codes are mixed. ⚠ 332 ward codes appear under >1 borough, so ward is **not** strictly nested in borough in this data. |
| `IncGeo_WardName` / `IncGeo_WardNameNew` | text | 744 | ⚠ Same ward in different **case** (`BECONTREE` / `Becontree`) and spelling (`ST. MARY'S` / `ST MARY'S`, typo `SHIRLY SOUTH`). The two columns differ in only 6 rows. |
| `Easting_m`, `Northing_m`, `Latitude`, `Longitude` | numeric | 1,054,783 | Redacted for dwellings. ⚠ **1,427 rows have `Latitude = 0`** (invalid). |
| `Easting_rounded`, `Northing_rounded` | numeric | 0 | ⚠ 1 row outside Greater London (611150 / 302450). |
| `FRS` | text | 0 | Always `London` → constant, dropped. |
| `IncidentStationGround` | text (103 values) | 3 | Station area the incident is in. `Beyond Home Counties` is not a real station. |
| `FirstPumpArriving_AttendanceTime` | int seconds | 150,252 | 1–1200. **No values above 1200 s (20 min), see A16.** Matches the mobilisation data for 99.9996 % of incidents ✔ |
| `FirstPumpArriving_DeployedFromStation` | text | 150,264 | |
| `SecondPumpArriving_AttendanceTime` / `…DeployedFromStation` | int / text | ~1.31 M | NULL when only one pump attended (normal). |
| `NumStationsWithPumpsAttending`, `NumPumpsAttending` | int | 17,082 | Max 46 / 106 (major incidents). |
| `PumpCount` | int | 0 | Max 951 (2014-02-06). 5,350 rows have `PumpCount < NumPumpsAttending`. |
| `PumpMinutesRounded` | int | 0 | ⚠ **Outlier:** incident `6109` (2009-06-25) has 1 pump for 525,629 min (≈ 1 year). A handful of others have > 1,440 min per pump. |
| `Notional Cost (£)` | int | 0 | = pump-hours × yearly hourly rate (£255/h in 2009 → £503/h in 2026). |
| `NumCalls` | int | 1,862 | Max 369. |

Duplicates: **0** full-row duplicates and **0** duplicate `IncidentNumber`s.

## 4. Mobilisations dataset (files 4–7)

One row per **resource mobilisation**: one fire engine (pump) sent to one incident.

| Column | Inferred type | Nulls / `NULL` | Notes / anomalies |
|---|---|---:|---|
| `IncidentNumber` | text (FK → incidents) | 0 | Same two formats as incidents (normalise the same way). |
| `CalYear`, `HourOfCall` | int | 0 | `CalYear` matches the year of `DateAndTimeMobilised` except for 3 rows (New Year's midnight). |
| `BoroughName`, `WardName` | text | only in files 6–7 | Redundant with the incident's location; includes a few non-London areas (`SURREY`, `SLOUGH`). |
| `ResourceMobilisationId` | int (key) | 0 | ⚠ **Not unique in files 6–7**, see duplicates below. Unique across files. |
| `Resource_Code` | text | 0 | Appliance id, e.g. `A392`. Prefix = home station code for 96.6 % of rows. |
| `PerformanceReporting` | text | 0 | `1` = first pump, `2` = second pump, `Not Used` = 3rd+ pump. Always consistent with `PumpOrder`. |
| `DateAndTimeMobilised` | timestamp | 0 | Range **2009-01-01 00:02 → 2026-09-29 23:58**. |
| `DateAndTimeMobile` | timestamp | 30,256 | |
| `DateAndTimeArrived` | timestamp | 0 | |
| `TurnoutTimeSeconds` | int | ~30 k | `Turnout + Travel = Attendance` in **every** row where both exist ✔ |
| `TravelTimeSeconds` | int | ~30 k | |
| `AttendanceTimeSeconds` | int | 0 | 0–1200 (**none above 20 min**, see A16). 8 rows = 0 (suspicious). |
| `DateAndTimeLeft` | timestamp | 46,669 | 3 rows with > 24 h on scene. |
| `DateAndTimeReturned` | timestamp | 1,916,104 | ⚠ **Only recorded until 2017-05-27** (plus one 2025 row) → not usable as a trend measure. |
| `DeployedFromStation_Code` / `_Name` | text | 28 | 130 stations, code ↔ name strictly 1:1 ✔ Includes neighbouring brigades (`Surrey`, `Kent`, `Dartford`, `Watford`, …), some with 4–5 character codes. |
| `DeployedFromLocation` | text | 1,787 | `Home Station` / `Other Station`. |
| `PumpOrder` | int | 0 | 1–14. |
| `PlusCode_Code` / `_Description` | text (3 values) | 0 | `Initial`, `add` (addition), `rca` (running call); 1:1 ✔ Files 6–7 contain only `Initial`. |
| `DelayCodeId` / `DelayCode_Description` | int / text (10 values) | 2,153,750 | 1:1 ✔ NULL = no delay code recorded. |

**Timestamp precision:** file 7 (2025+) only has **minutes**, so `Arrived − Mobilised` ≠
`AttendanceTimeSeconds` for 98 % of its rows. **Always use the `*Seconds` columns from the source**;
never recompute them from timestamps.

### Duplicates (files 6–7 only)

| | Count |
|---|---:|
| Exact full-row duplicates | 6,183 |
| `ResourceMobilisationId`s repeated (2–44 times) | 4,204 ids |
| Ids whose duplicate rows **differ** | 54, and they differ **only** in `BoroughName` / `WardName` |
| Rows removed by de-duplicating on `ResourceMobilisationId` | **6,237** → 2,883,026 unique mobilisations |

Interpretation: LFB's export joined each mobilisation to a geography table, which fanned some rows
out. Location comes from the **incident** in our model, so these two columns can be dropped and the
rows de-duplicated safely.

## 5. Joining the two datasets (`IncidentNumber`)

After normalising `IncidentNumber` (trim, strip `.0…`):

| Check | Result |
|---|---|
| Mobilisations whose incident exists | **99.65 %** (2,873,050 of 2,883,026 unique) |
| Mobilisations **without** an incident ("orphans") | **9,976 rows / 8,357 incidents**, 0.2–0.7 % every year. Includes **all 550 mobilisations of 2023-12-31** (the missing incident day). |
| Incidents **without** any mobilisation | **150,958 (7.4 %)**, 5–10 % every year. Mostly incidents with no pump attendance (`FirstPumpArriving_AttendanceTime` is NULL). 714 of them (2024 & 2026) do have a first-pump time. |
| `CalYear` mismatch between incident and its mobilisations | 0 ✔ |
| Max first-pump (`PerformanceReporting = 1`) rows per incident, after de-duplication | 1 ✔ |

**Consequence for the model:** an inner join would silently drop 9,976 mobilisations and
150,958 incidents. The model keeps both sides; see `docs/star_model.md` §4.

## 6. Potential keys & conformed attributes

| Concept | Natural key | Found in | Quality |
|---|---|---|---|
| Incident | `IncidentNumber` (normalised) | both | unique in incidents ✔ |
| Mobilisation | `ResourceMobilisationId` | mobilisations | unique after de-duplication |
| Date | `DateOfCall` / `date(DateAndTimeMobilised)` | both | clean, but 2023-12-31 is missing in incidents |
| Hour of day | `HourOfCall` | both | clean 0–23 ✔ |
| Station | station **name** (incidents only have names; mobilisations have code + name, 1:1) | both | all incident names except `Beyond Home Counties` exist in mobilisations ✔ |
| Borough / ward | `IncGeo_BoroughCode` + `IncGeo_WardCode` | incidents | names need standardising |
| Incident type | `IncidentGroup` + `StopCodeDescription` + `SpecialServiceType` | incidents | 175 NULL groups |
| Property | `PropertyCategory` + `PropertyType` | incidents | trim needed |
| Delay reason | `DelayCodeId` | mobilisations | clean ✔ |

## 7. Anomaly summary → handling in `curated`

| # | Anomaly | Rows | Handling |
|---|---|---:|---|
| A1 | Two `IncidentNumber` formats, `.00` suffix in CSV | all old rows | Normalise to text without decimals |
| A2 | Mixed date/time formats, Excel `1899-12-31` time epoch, minute-only timestamps in 2025+ | all | Parse each format explicitly in staging |
| A3 | Literal `NULL` / empty strings | many | `NULLIF` → real NULL in staging |
| A4 | Trailing spaces in `PropertyType` | 1.7 M | `trim()` |
| A5 | Ward-name case/spelling variants | most wards (mixed UPPER / Title case across files) | One name per ward code (most frequent, title-cased) |
| A6 | `Latitude = 0` | 1,427 | Set coordinates to NULL |
| A7 | Easting/Northing outside London | 1 | Set to NULL |
| A8 | `UPRN = 0` | 1.05 M | Set to NULL |
| A9 | NULL `IncidentGroup` / `PropertyCategory` | 175 / 48 | Map to the `-1 Unknown` dimension row |
| A10 | Duplicate mobilisations (files 6–7) | 6,237 | De-duplicate on `ResourceMobilisationId` |
| A11 | `PumpMinutesRounded` outliers (> 1,440 min per pump) | handful | Keep, add `is_pump_minutes_outlier` flag |
| A12 | `AttendanceTimeSeconds = 0` | 8 | Keep, add `is_zero_attendance` flag |
| A13 | 2023-12-31 missing from incidents | 1 day (550 mobilisations) | Keep mobilisations; incident-derived FKs = `-1` |
| A14 | Orphan mobilisations / incidents without mobilisations | 9,976 / 150,958 | Keep both (left joins + flags) |
| A15 | `DateAndTimeReturned` empty after mid-2017 | 66 % | Keep as nullable attribute, no measure built on it |
| A16 | Attendance times capped at 1,200 s by LFB | n/a | Documented limitation: averages are slightly too low. Longer times seem to be left out, not cut to 1,200: only 27 incidents have exactly 1,200 s |
