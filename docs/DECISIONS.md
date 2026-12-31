# Decisions

Choices the spec left open, with the reason. Newest first.

## 2026-12-31: Phase 1

- **Q12 cannot be answered from this data (task 1.5).** The only possible hint of a vehicle type is the
  last character of the resource code. Checked for every year with:

  ```sql
  select calyear, count_if(right(resource_code, 1) = '1') as ends_1,
         count_if(right(resource_code, 1) = '2') as ends_2,
         count_if(right(resource_code, 1) not in ('1', '2')) as other
  from raw.mobilisations group by 1 order by 1
  ```

  `other` is 0 in all 18 years, and LFB's column guide does not explain the digit. So nothing separates
  Pump, Aerial and FRU. The dashboard will say so and show pump order and home/other station instead.
- **Tables are swapped in at the end of a load.** Files go into a temporary table first. The real table is
  replaced in one statement, only if the row counts match. A crash halfway changes nothing.
- **`NULL` as text stays as text in `raw`.** The files contain the word `NULL`; turning it into a real NULL is
  a cleaning step, so it happens in staging.
- **Coordinates from the Excel files are rounded to 9 decimals.** The Excel reader does this when it converts
  numbers to text. It is about 0.1 mm on the ground and no question uses coordinates, so it was accepted.
  It is the only difference the reviewer found when comparing every row with the source files.
- **Inner/Outer London follows the Borough Profiles file.** It puts Greenwich in Outer London, and Haringey and
  Newham in Inner London. Another official grouping does it differently, so Q2 must name the one used.
- **Column names** are lower case with other characters replaced by `_`, for example `Notional Cost (£)`
  becomes `notional_cost`.
- **All rows outside London are kept in the Census and deprivation tables.** `raw` is an exact copy; filtering to London
  happens later.

## 2026-12-31: Phase 0

- **Acceptance tests are Python, not dbt tests.** They query Snowflake directly, so the dbt code being
  tested cannot influence them. dbt has its own tests as well.
- **Expected numbers were recomputed from the source files**, not copied from `data_profile.md`.
  They all match, with one clarification: 552 mobilisations happened on 2023-12-31, of which 550 have no
  incident. The other two belong to one incident dated 2023-12-30 (pumps sent just after midnight).
- **Borough figures** use a 0-100 scale for percentages. Each percentage uses the household total of its own
  Census table. `households` comes from TS054.
- **Names fixed by the tests:** raw tables `census_ts001`, `census_ts011`, `census_ts045`, `census_ts054`,
  `imd_2025`, `borough_profiles`; one result per question named `marts.rpt_qNN_<name>`.
- **The approval tag `phase0-approved`** marks the version of the protected files a human reviewed.
  `scripts/verify.sh` fails if they differ from it.
