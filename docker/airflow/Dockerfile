# Official Airflow image (amd64 + arm64), pinned.
FROM apache/airflow:2.10.5-python3.12

USER root
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv

# The loader, dbt and the deploy script get their own environment, so they cannot clash with Airflow's packages.
# It is built from uv.lock, so the versions are the same as in a local run.
COPY pyproject.toml uv.lock /opt/lfb_build/
RUN cd /opt/lfb_build \
 && UV_PROJECT_ENVIRONMENT=/opt/lfb_venv uv sync --locked --no-dev --no-cache --python /usr/local/bin/python3.12 \
 && mkdir -p /opt/dbt_artifacts

USER airflow
