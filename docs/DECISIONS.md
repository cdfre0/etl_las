# Decisions

Choices the spec left open, with the reason. Newest first.

## 2027-01-01: Automation

- **Airflow runs the pipeline.** The spec lists orchestration as out of scope (section 8). One of the owners asked for it
  afterwards, so this is an addition. The steps use the same scripts and models as a run by hand.
- **Airflow runs in Docker on your own computer, not in Snowflake.** Snowflake's own scheduler can be billed outside the
  credit limit, and the source files are on your computer anyway.
- **It starts only by hand.** New source files have to be added by hand, so a fixed schedule would only cost credits.
- **Each layer is tested before the next one is built,** and the dashboard is deployed last. An error therefore never reaches
  the dashboard.
- **One list of package versions.** The Docker image installs from `uv.lock`, the same file as a local run.
- **The LFB files are not downloaded automatically.** LFB keeps updating them, and the tests expect the row counts of our
  copies. The Census and deprivation files are fixed publications, so a script downloads those.
- **The dashboard no longer says that attendance times are "capped".** The data shows that longer times are missing, not cut
  to 1,200 seconds. The spec still says "capped", because it is locked.

## 2026-12-31: Phase 4

- **The dashboard is one page with four tabs,** one per question group. It only reads the `rpt_` tables, and most
  numbers in its text are calculated from them, so text and charts agree.
- **It runs on the warehouse, not in a container.** Snowflake chose a container when I did not specify it. Containers
  are billed outside the credit limit. The app was a container app for about a minute. The container pool never started,
  so it cost nothing. The deploy script now sets the runtime explicitly.
- **The deploy script tests the app inside Snowflake.** The command `execute streamlit` reports success even for an app
  that crashes (I tried it with a broken one). So the script also runs the page in a temporary procedure, and stops on any
  error.
- **Q3 is split into first and second engines.** The final review found the rule behind the delay codes: first engines get
  one after 6 minutes, second engines after 8, later engines almost never. Mixing them compared unequal groups. Each
  group now has its own baseline. The main result stays: a wrong address costs about 95 s in both.
- **The app has its own schema, `app`,** so `marts` contains only data.
- **Streamlit is fixed at 1.52.2 in Snowflake,** the newest version listed there. The project uses a newer one locally.
- **Q7-Q9 hide the City of London by default.** Its extreme rate would squeeze all other boroughs together. A checkbox
  adds it, and the text always gives both results.

## 2026-12-31: Phase 3

- **For the owner: the Q3 baseline is weaker than the spec assumed.** (Phase 4 adds the exact rule.) The spec compares delays with code 12, "Not held
  up". It turns out that 99.8 % of trips with *any* code, including this one, took over 6 minutes. Codes seem to be
  recorded only for late arrivals. The approved definition is kept, and the finding says that it understates
  delays. Comparing with trips without a code would overstate them, because those are mostly on time.
- **Q1 uses full years only.** The trend covers 2011-2025, the last 15 full years. A second trend covers 2021-2025,
  because times went up and down (highest in 2015, lowest in 2020), which one straight line cannot show.
- **Q5 corrects for month length** by comparing fires per day, so February is not low just for being short.
- **Q6 covers 2015-2025**, after ten stations closed in 2014, so it describes the present network. The hour is the
  hour of the emergency call. "Peak" is each station's busiest six-hour period.
- **Q7-Q9 correlations** are Pearson correlations in one table, `rpt_borough_correlations`.
- **Q9 also looks inside Inner and Outer London.** The link is much weaker there, which suggests that central
  location explains a large part of it.
- **Q11 marks a home borough as uncertain below 60 %** of incidents, the limit named in the spec. Over all years that
  is seven stations (the spec counted eight in 2009-2017).
- **The reviewer made the findings more careful.** It confirmed all tables, but found one wrong average (Q6) and several
  statements that went further than the data. The correlations now also cover Inner and Outer London separately.
- **Results are stored as tables**, so that the dashboard loads quickly and cheaply.

## 2026-12-31: Phase 2

- **Strict parsing.** Staging stops with an error if a value has an unexpected format. The alternative, turning
  it into NULL, would hide problems.
- **Mobilisation times are converted from GMT to London time.** LFB records them in GMT all year, while incident
  times are local. In summer they were an hour behind, so 58,955 calls just after midnight had the previous
  day's date. The reviewer found this; the tests had not. A new dbt test compares both dates. Time on scene is
  calculated before converting, so jobs during a clock change stay correct.
- **One ward name is corrected by hand:** "Shirly South" is a typo for "Shirley South", but is the more frequent
  spelling in the source.
- **London stations are recognised by their code** (A, E, F, G or H plus two digits). `star_model.md` suggested
  "any 3-character code", but that would include Epsom (`S17`) and Staines (`N28`). The data has a clear gap:
  London stations have over 2,000 mobilisations each, the others 12 or fewer.
- **Ten stations closed in 2014 have no home borough:** Belsize, Bow, Clerkenwell, Downham, Kingsland,
  Knightsbridge, Silvertown, Southwark, Westminster and Woolwich. LFB's files have no station ground for them, so
  it cannot be derived. They are left out of Q11 rather than guessed.
- **Incidents without a ward keep their borough.** 744 incidents have a borough but no ward. They get an
  "Unknown ward" row, so borough totals stay complete.
- **Incidents without a group use the `-1` row** (175 rows), as planned in `data_profile.md` (A9).
- **Duplicate mobilisations:** repeated rows differ only in borough and ward columns that we don't use, so
  keeping the first copy loses nothing.
- **Borough names come from the Census**, because LFB's are in capitals or oddly cased ("City Of london").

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
