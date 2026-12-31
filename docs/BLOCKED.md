# Blocked

Anything that needs a human: the task, the error, and what was tried.

## `scripts/verify.sh 0` also runs the Phase 1 tests

- **Cause:** on macOS, `seq 1 0` counts down (1, 0) instead of producing nothing.
- **Effect:** only phase 0 is affected. Phases 1 to 4 work.
- **Fix:** replace both `for n in $(seq 1 "$phase"); do` lines with `for ((n = 1; n <= phase; n++)); do`.
- **Why it is here:** the file is locked, so a human has to apply the fix.
