# What is still missing

Checked on 2027-01-02. Tick a box when it is done.

**In short:** the code for all 12 questions is finished and in `main`. What is missing is merging two branches, one full run with
Airflow, and a few approvals and answers that only people can give.

## Must do, in this order

### 1. Merge the two open branches

- [ ] [`feature/snowflake-airflow`](https://github.com/cdfre0/etl_las/pull/new/feature/snowflake-airflow): runs the whole
      pipeline automatically, and explains every setup step in the README
- [ ] [`docs/semantic-layer`](https://github.com/cdfre0/etl_las/pull/new/docs/semantic-layer): the semantic layer document and
      this list

They don't conflict. The steps below need the first one.

### 2. Get the missing source file (Wojciech)

- [ ] Share `london-borough-profiles_unofficial-copy.csv`, for example in the SharePoint folder. It goes in
      `data/raw/borough_profiles/`. A full load stops without it.
- [ ] Write in the README where the file came from. We know no download link.

### 3. Fix the Claude Code hook on Windows (a person, not an agent)

It calls `python3`, which Windows usually does not have. Claude Code then blocks every edit and command.

- [ ] Make the two changes described in `docs/BLOCKED.md` and merge them into `main`.

Nobody uses Claude Code on Windows? Then skip this step.

### 4. Create the approval tag (a person, not an agent)

`scripts/verify.sh` fails without it on every computer but Wojciech's.

- [ ] Read the protected files: `docs/SPEC.md`, `tests/acceptance/`, `scripts/verify.sh`, `.claude/settings.json` and
      `.claude/hooks/`.
- [ ] Create the tag on the commit that has the hook fix. If you skipped step 3, use `b6f7015`.

```bash
git tag phase0-approved <commit>
git push origin phase0-approved
```

If Wojciech already has this tag on his computer, he has to delete it there first: `git tag -d phase0-approved`.

### 5. Do one full run with Airflow

The pipeline has run on Snowflake by hand, on Wojciech's computer. The Airflow version has never run against Snowflake.

- [ ] Choose who runs it. **Wojciech is quickest:** he already has the account, the key and all files. Anyone else first
      follows "Setup" in the README, including `scripts/setup_snowflake.sql`, which is also untested.
- [ ] Start Airflow, trigger `lfb_pipeline`, and wait until all six steps are green.
- [ ] Run `scripts/verify.sh 4`. The last line must say `RESULT: PASSED (phase 4)`.
- [ ] Open the dashboard in Snowflake and look at all four tabs. The tests cannot see a badly drawn chart.
- [ ] Add the result to `docs/PROGRESS.md`.

## Ask the teacher

- [ ] **Is Snowflake allowed,** or does the course require another database?
- [ ] **Is the extra borough table allowed?** `dim_borough` is linked to two other dimensions, so the model is not a pure star.
      The reason is in `docs/star_model.md`, section 3.
- [ ] **Is it fine that question 12 has no answer?** The data has no vehicle types. We show the order of the engines instead.
- [ ] **How will the project be checked?** If the teacher wants to open the dashboard, they need access to the Snowflake account.
- [ ] **What do we hand in besides the code,** for example a presentation or a report?

## Before the presentation

- [ ] Check that the Snowflake account still works on that day. Trial accounts expire.
- [ ] Take screenshots of the dashboard, the Airflow run and the dbt docs, in case something does not open.
- [ ] Both of us can explain the star schema, the semantic layer, and the most important data problems. Good examples are
      the GMT times and the duplicate mobilisations.

## Only needed for newer data

Not needed if we hand in the project with the present files, which run to 2026-09-30.

- [ ] `dim_date.sql`: the calendar ends on 2026-12-31. Later rows would get an unknown date.
- [ ] `rpt_q01`, `rpt_q05`, `rpt_q06` and the dashboard: the last year, 2025, is written in the code.
- [ ] `rpt_q05` and `rpt_q06`: the number of years (17) and days (4018) are written in the code too.
- [ ] `tests/acceptance/`: the tests expect the present row counts. A person has to update them and move the approval tag.

## Not planned

These are choices, not gaps: loading only new rows, a fixed schedule, predictions, ward-level Census data, and a separate
semantic layer tool.
