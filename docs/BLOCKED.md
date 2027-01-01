# Blocked

Anything that needs a human: the task, the error, and what was tried.

- **The safety hook does not work on Windows.** `.claude/settings.json` starts it with `python3`. On Windows that is
  usually only a link to the Microsoft Store, so the hook fails, and a failing hook blocks every edit and command.
  These files are locked, so an agent may not fix them. Suggested changes, for a person to make:
  1. In `.claude/settings.json`, replace `python3` with `uv run --no-project python`.
  2. In `.claude/hooks/protect.py`, end the line that sets `relative` with `.replace(os.sep, "/")`. Without this the hook
     runs on Windows but lets edits to locked files through, because Windows paths use `\`.
  3. Commit, and put the tag `phase0-approved` on that commit instead of `b6f7015`.
- **The tag `phase0-approved` is not on GitHub,** so `scripts/verify.sh` fails on every other computer. Only a person may
  create it. The protected files have not changed since commit `b6f7015`. The commands are in the README, under "Checks".
- **The origin of the Borough Profiles file is unknown.** The README can't say where to download it. Whoever has the file
  should add the source, or put it in the SharePoint folder.

## Resolved

- **2026-12-31:** the phase 0 check also ran the Phase 1 tests. A human applied the fix (commit `b6f7015`).
- **2026-12-31:** the specification says attendance times are "capped" at 1,200 seconds, but longer times seem to be
  missing instead. The owner decided to leave the wording as it is. No results are affected.
