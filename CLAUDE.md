# Commands
- Install: `uv sync --locked`
- dbt: `scripts/dbt.sh build --select <model>`
- Read-only query: `uv run --env-file .env scripts/query.py "select ..."`
- Full pipeline: `docker compose up -d --build`, then trigger `lfb_pipeline` on http://localhost:8080
- Check a phase: `scripts/verify.sh <0-4>`. This decides whether a phase is done.

# Working rules
- Follow the steps at the top of `docs/TASKS.md`. Requirements are in `docs/SPEC.md`, section 7 has the rules.
- `docs/SPEC.md`, `tests/acceptance/`, `scripts/verify.sh` and `.claude/` are locked. If one looks wrong,
  log it in `docs/BLOCKED.md`; don't work around it.
- The acceptance tests fix some table and column names. Read the tests for a phase before starting it.
- Explain choices in `docs/DECISIONS.md` in plain language: the owner is learning from this project.

# Gotchas
- `docs/star_model.md` predates the spec. Where they differ, the spec wins.
- Census household totals differ by 1-2 between tables. Use each table's own total for percentages.
- The Borough Profiles CSV is cp1252, not UTF-8, and has five rows without a borough code.
- The safety hook blocks any shell command that both names a locked file and could write something, including
  the `>` in a commit signature. Run checks on their own, and don't name locked files in commit messages.
- 2025+ mobilisation timestamps have no seconds. Use the `*Seconds` columns, never timestamp differences.
