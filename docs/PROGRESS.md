# Progress log

Newest entry first. Each entry says what changed, which check ran, and its real output.

## 2027-01-01: Automation and setup steps

**Done:** Airflow runs the whole pipeline (`lfb_pipeline`), a script creates the Snowflake objects, a script downloads the
Census and deprivation files, and the README covers every step from an empty computer to the dashboard.

**Not tested yet: a full run against Snowflake,** including `setup_snowflake.sql`. There was no account available.

| Check, without Snowflake | Result |
|---|---|
| Airflow starts from nothing and finds no errors in the pipeline | works |
| The three build steps together against `dbt build` | the same 141 models and tests, each exactly once |
| Source files missing | `load_raw` fails and lists them, and no later step runs |
| Wrong path to the key | start stops with a clear message |
| Reading the largest Excel file in the container | works, 2.2 GB of memory |
| Downloaded Census files | 33 boroughs, population 8,799,728 |
| Q7-Q9 correlations, recomputed from the source files | match `FINDINGS.md` |

**Next:** a person with a Snowflake account triggers one full run, and handles the open points in `BLOCKED.md`.

## 2026-12-31: Fix after looking at the live dashboard

The line charts of Q1, Q2, Q4 and Q5 were drawn wrong in Snowflake: the lines jumped back and forth. The data and the
text were right. Snowflake returns rows in any order, and the older Streamlit version there joins points in row order,
while the newer local version hid the problem. The rows are now sorted before drawing.

**Lesson:** the automated checks cannot see a badly drawn chart. After a change to the dashboard, look at it with
Streamlit 1.52.2, the version used in Snowflake.

## 2026-12-31: Phase 4, dashboard and documentation

**Done:** a dashboard with all 12 questions, running in Snowflake as `lfb_role`; `star_model.md` with the diagram and bus
matrix as built; README.

```
== dbt build
Done. PASS=141 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=141
== Phase 1 acceptance tests: 25 passed
== Phase 2 acceptance tests: 51 passed
== Phase 3 acceptance tests: 17 passed
== Phase 4 acceptance tests: 7 passed
RESULT: PASSED (phase 4)
```

**Reviewer:** found no wrong numbers. It found that delay codes follow a rule (Q3), that the 90th percentile (Q1) and
the home or other station (Q12) were hard to find on the dashboard, and two false sentences in the model document. All
are fixed.

**Next:** the owner reviews `FINDINGS.md`, `DECISIONS.md`, `BLOCKED.md` and the dashboard. Nothing has been pushed.

## 2026-12-31: Phase 3, the 12 questions

**Done:** 18 result tables, one or more per question, and the written answers in `FINDINGS.md`.

```
== dbt build
Done. PASS=140 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=140
== Phase 1 acceptance tests: 25 passed
== Phase 2 acceptance tests: 51 passed
== Phase 3 acceptance tests: 17 passed
RESULT: PASSED (phase 3)
```

**Reviewer:** recomputed every table from the facts and found no error in them. In the written answers it found one
wrong average (Q6), a missing result (Q9 without the City of London), and statements that went further than the data.
All are fixed. One note about the 1,200-second limit is waiting for the owner in `BLOCKED.md`.

**Also:** a query left over from my Phase 2 checks ran for 27 minutes before I noticed and stopped it. It cost at most
about 0.45 of the 20 monthly credits.

## 2026-12-31: Phase 2, dbt models

**Done:** 8 staging views, 4 curated tables, 9 dimensions and 2 facts, all described and tested.

```
== dbt build
Done. PASS=121 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=121
== Phase 1 acceptance tests
25 passed, 2 warnings in 13.41s
== Phase 2 acceptance tests
51 passed, 2 warnings in 12.41s
RESULT: PASSED (phase 2)
```

**Reviewer:** compared both facts with raw row by row. It found one real error that all tests had missed:
mobilisation times are GMT, incident times are London time. It also found one misspelled ward name. Both are
fixed, and a new test guards the dates. Dates that disagree fell from about 59,000 to 774, all around midnight.

**Next:** Phase 3, the 12 questions.

## 2026-12-31: Phase 1, raw data

**Done:** one loader for all sources, and eight tables in `raw`: 2,044,056 incidents, 2,889,263 mobilisations,
four Census tables, deprivation scores and borough profiles.

```
== Protected files are unchanged since human approval
OK
== Snowflake connection
OK
25 passed, 2 warnings in 13.38s
RESULT: PASSED (phase 1)
```

**Reviewer:** compared every row with the source files using separate code. The only difference is coordinates
rounded to 9 decimals, which was accepted (see `DECISIONS.md`). Vehicle types are confirmed as not in the data.

**Next:** Phase 2, the dbt models.

## 2026-12-31: Phase 0, setup

**Done:** Python environment, dbt project with key-pair login, 100 acceptance tests, `scripts/verify.sh`,
a reviewer agent, and rules that lock the spec, the tests and the rules themselves.

| Check | Result |
|---|---|
| Clean install from the lock file | works |
| `dbt debug` | all checks passed |
| `scripts/verify.sh 4` | fails as intended, because nothing is built: 94 tests fail, 6 error |
| Reason for the failures | missing tables and files, no SQL syntax errors |
| Expected figures recomputed from the source files | match (see `DECISIONS.md`) |
| Safety hook | 23 of 23 cases correct; a real edit to the spec was refused |
| `scripts/verify.sh 0` | **bug:** also runs the Phase 1 tests (see `BLOCKED.md`) |

**Not proven yet:** that the tests *pass* on correct data. Phase 1 is the first real proof.

**Next:** a human reviews the acceptance tests, fixes `verify.sh` and creates the approval tag.
