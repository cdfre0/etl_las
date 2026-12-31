# Tasks

**Status: APPROVED on 2026-12-31.** Requirements are in `docs/SPEC.md`.

## How to work through this list

1. Take the first unchecked task whose dependencies are done.
2. Build it, then run its check.
3. At the end of each phase, have a separate read-only reviewer compare the work with `SPEC.md`.
   Fix gaps that affect correctness; ignore style.
4. Add an entry to `docs/PROGRESS.md`: what changed, the check that ran, and its real output.
5. Log any choice the spec doesn't settle in `docs/DECISIONS.md`, with the reason.
6. Tick the task and commit. One commit per task.

After three failed attempts, record the task in `docs/BLOCKED.md` with the error and what was tried,
then continue with tasks that don't depend on it. A blocked task stays unticked.

`scripts/verify.sh <phase>` runs every check up to that phase and exits non-zero on any failure.

## Phase 0: Setup (ends with human approval)

- [x] **0.1** Python environment with pinned versions, `.env.example`, and README setup steps.
      *Check:* a clean install works.
- [x] **0.2** dbt project connected with key-pair login through environment variables.
      *Check:* `dbt debug` passes.
- [x] **0.3** Acceptance tests for every row in SPEC section 6, and `scripts/verify.sh`.
      *Check:* they run and **fail**, because nothing is built yet.
- [x] **0.4** Short `CLAUDE.md`, a read-only reviewer agent, and the progress files.
- [x] **0.5** Hook and deny rules protecting `SPEC.md`, the acceptance tests, `verify.sh` and the key.
      *Check:* a test edit to a protected file is refused.

**STOP. A human reviews the acceptance tests before any autonomous run.**

## Phase 1: Load raw data

- [x] **1.1** Loader that reads every column as text and loads through a Snowflake stage.
      *Check:* works on one small Census file; running it twice gives the same row count.
- [x] **1.2** Load incidents. *Check:* 2,044,056 rows, and per-file counts match the profile.
- [x] **1.3** Load mobilisations. *Check:* 2,889,263 rows, and per-file counts match the profile.
- [x] **1.4** Load Census, IMD and Borough Profiles. *Check:* all 33 `E09` codes in each table.
- [ ] **1.5** Check whether resource codes identify a vehicle type in any year (Q12).
      *Check:* query and result recorded in `DECISIONS.md`.

*Phase check:* `scripts/verify.sh 1`

## Phase 2: dbt models

- [ ] **2.1** Staging models for all sources, parsing every date format explicitly.
      *Check:* row counts equal raw; no non-empty date fails to parse.
- [ ] **2.2** Curated incidents, mobilisations and stations. Handle anomalies A1-A16 from the profile.
      *Check:* 2,883,026 unique mobilisations; 9,976 without an incident.
- [ ] **2.3** Curated borough table from Census, IMD and Borough Profiles.
      *Check:* 33 rows, no missing figures, population matches TS001.
- [ ] **2.4** Dimensions, each with a `-1` row. *Check:* keys unique and not null.
- [ ] **2.5** `fct_incident` and `fct_mobilisation`. *Check:* row counts and relationships pass.
- [ ] **2.6** Descriptions for every mart table and column. *Check:* `dbt docs generate` succeeds.

*Phase check:* `scripts/verify.sh 2`

## Phase 3: Answer the questions

- [ ] **3.1** One query or mart view per question, using the SPEC section 5 definitions.
      *Check:* each returns rows, and totals reconcile with the facts.
- [ ] **3.2** `docs/FINDINGS.md`: a short answer per question, with numbers and limitations.
      *Check:* the reviewer reruns each query and confirms every number.

*Phase check:* `scripts/verify.sh 3`

## Phase 4: Dashboard

- [ ] **4.1** Streamlit app with a section per question group (A-D) and all 12 questions.
      *Check:* runs locally without errors on every page.
- [ ] **4.2** Deploy to Streamlit in Snowflake. *Check:* the app exists and its queries run as `lfb_role`.
- [ ] **4.3** Update `star_model.md` with the ERD and bus matrix as built, and finish the README.
      *Check:* the documented tables and columns match `marts`.

*Phase check:* `scripts/verify.sh 4`

**STOP. A human reviews the findings, decisions and dashboard before anything is merged.**
