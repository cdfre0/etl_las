#!/usr/bin/env bash
# Run every acceptance check up to a phase. Exits non-zero if anything fails.
# Usage: scripts/verify.sh <0|1|2|3|4>   (0 checks only the setup)
# PROTECTED: agents must not change this file.
set -uo pipefail
cd "$(dirname "$0")/.."

phase="${1:-}"
[[ "$phase" =~ ^[0-4]$ ]] || { echo "Usage: scripts/verify.sh <0|1|2|3|4>"; exit 2; }

BASELINE="phase0-approved"
PROTECTED=(docs/SPEC.md tests/acceptance scripts/verify.sh .claude/settings.json .claude/hooks)
failed=0

echo "== Protected files are unchanged since human approval"
if ! git rev-parse -q --verify "refs/tags/$BASELINE" >/dev/null; then
  echo "FAIL: tag '$BASELINE' not found. A human creates it after reviewing the tests."
  failed=1
elif ! git diff --stat --exit-code "$BASELINE" -- "${PROTECTED[@]}" \
    || [[ -n "$(git ls-files --others -- "${PROTECTED[@]}" ':!*.pyc')" ]]; then
  echo "FAIL: protected files were changed or added."
  failed=1
else
  echo "OK"
fi

echo "== Snowflake connection"
if scripts/dbt.sh debug >/dev/null 2>&1; then echo "OK"; else echo "FAIL: run scripts/dbt.sh debug"; failed=1; fi

# dbt runs first because the phase 2+ tests read its results.
if (( phase >= 2 )); then
  echo "== dbt build"
  scripts/dbt.sh build || failed=1
fi

# The test files don't depend on each other, so they run at the same time.
logs="$(mktemp -d)"
trap 'rm -rf "$logs"' EXIT
pids=()
for ((n = 1; n <= phase; n++)); do
  PYTHONDONTWRITEBYTECODE=1 uv run --frozen --env-file .env pytest -c tests/acceptance/pytest.ini \
    --rootdir tests/acceptance tests/acceptance/test_phase"$n"_*.py >"$logs/$n" 2>&1 &
  pids[n]=$!
done
for ((n = 1; n <= phase; n++)); do
  wait "${pids[n]}"; code=$?
  echo "== Phase $n acceptance tests"
  cat "$logs/$n"
  (( code == 0 )) || failed=1
done

echo
if (( failed )); then echo "RESULT: FAILED (phase $phase)"; else echo "RESULT: PASSED (phase $phase)"; fi
exit "$failed"
