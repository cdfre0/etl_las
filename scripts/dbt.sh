#!/usr/bin/env bash
# Run dbt with the project's settings, e.g. scripts/dbt.sh build --select staging
set -euo pipefail
cd "$(dirname "$0")/.."
export DBT_PROJECT_DIR="$PWD/dbt" DBT_PROFILES_DIR="$PWD/dbt"
exec uv run --frozen --env-file .env dbt "$@"
