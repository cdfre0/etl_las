#!/usr/bin/env bash
# Run dbt with the project's settings, e.g. scripts/dbt.sh build --select staging
set -euo pipefail
cd "$(dirname "$0")/.."
cmd="$1"; shift
exec uv run --frozen --env-file .env dbt "$cmd" --project-dir dbt --profiles-dir dbt "$@"
