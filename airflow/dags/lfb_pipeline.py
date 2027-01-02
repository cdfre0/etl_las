"""
The whole LFB pipeline. Start it by hand with "Trigger DAG".

    load_raw -> build_staging -> build_curated -> build_marts -> generate_docs -> deploy_dashboard

* Each build step creates one layer and then tests it. If a test fails, the later steps don't run,
  so the dashboard is never redeployed on data that failed a test.
* Every step can be repeated safely: tables are replaced, never added to.
* Settings come from `.env`, through docker-compose.yml.
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

BIN = "/opt/lfb_venv/bin"
SCRIPTS = "/opt/lfb/scripts"


def build(layer: str) -> BashOperator:
    # "buildable" leaves out tests that also need a later layer. They run when that layer is built.
    return BashOperator(
        task_id=f"build_{layer}",
        bash_command=f"{BIN}/dbt build --select {layer} --indirect-selection buildable",
    )


with DAG(
    dag_id="lfb_pipeline",
    description="Source files -> Snowflake -> tested star schema -> dashboard",
    schedule=None,  # the source files are added by hand, so a fixed schedule would only cost credits
    catchup=False,
    start_date=datetime(2026, 1, 1),
    max_active_runs=1,
    default_args={"retries": 0, "execution_timeout": timedelta(minutes=60)},
    tags=["lfb"],
    doc_md=__doc__,
) as dag:
    load_raw = BashOperator(
        task_id="load_raw",
        bash_command=f"{BIN}/python {SCRIPTS}/load_raw.py",
    )
    generate_docs = BashOperator(
        task_id="generate_docs",
        bash_command=f"{BIN}/dbt docs generate",
    )
    deploy_dashboard = BashOperator(
        task_id="deploy_dashboard",
        bash_command=f"{BIN}/python {SCRIPTS}/deploy_app.py",
    )

    load_raw >> build("staging") >> build("curated") >> build("marts") >> generate_docs >> deploy_dashboard
