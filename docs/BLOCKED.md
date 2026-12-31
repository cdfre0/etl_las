# Blocked

Anything that needs a human: the task, the error, and what was tried.

Nothing is blocked.

## Resolved

- **2026-12-31:** the phase 0 check also ran the Phase 1 tests. A human applied the fix (commit `b6f7015`).

## 2026-12-31: note for the owner, nothing is blocked
**"Capped at 1,200 seconds" is probably not accurate.** The specification (section 5) says that LFB caps attendance times.
If long times were cut to 1,200, many rows would have exactly that value. Only 27 incidents do, so rows with longer
times seem to be missing instead. The dashboard and findings say this. Averages are slightly too low either way.
**Your decision:** correct the wording in the specification, or leave it.
