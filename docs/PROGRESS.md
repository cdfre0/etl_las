# Progress log

Newest entry first. Each entry says what changed, which check ran, and its real output.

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
