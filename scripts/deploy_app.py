"""Deploy app/ to Streamlit in Snowflake: uv run --env-file .env scripts/deploy_app.py

The warehouse runtime is set explicitly. Without it, Snowflake picked a container, which runs on a compute
pool that the credit limit does not cover.
"""
import os
from pathlib import Path

from snowflake_connection import connect

APP = Path(__file__).resolve().parent.parent / "app"
FILES = ["streamlit_app.py", "environment.yml", ".streamlit/config.toml"]


# "execute streamlit" succeeds even when the app crashes. So this runs the uploaded file inside Snowflake,
# with the same packages and role, and fails on any error.
SMOKE_TEST = """
create or replace temporary procedure lfb_dev.app.smoke_test()
returns string language python runtime_version = '3.11' handler = 'run'
packages = ('snowflake-snowpark-python', 'streamlit==1.52.2', 'altair', 'pandas')
imports = ('@lfb_dev.app.source/streamlit_app.py')
as $$
import os, sys
def run(session):
    from streamlit.testing.v1 import AppTest
    path = os.path.join(sys._xoptions["snowflake_import_directory"], "streamlit_app.py")
    app = AppTest.from_file(path, default_timeout=120).run()
    problems = [e.value for e in app.exception] + [e.value for e in app.error]
    if problems:
        raise RuntimeError(str(problems))
    # The first answer contains numbers from the tables, so it shows that the data was read.
    return f"{len(app.subheader)} questions. First answer: {app.markdown[1].value}"
$$"""


def main() -> None:
    with connect() as connection:
        run = connection.cursor().execute
        run("create schema if not exists lfb_dev.app")
        run("create stage if not exists lfb_dev.app.source")
        for name in FILES:
            folder = "/".join(["@lfb_dev.app.source", *Path(name).parts[:-1]])
            run(f"put 'file://{APP / name}' '{folder}' auto_compress = false overwrite = true")
        run(f"""create or replace streamlit lfb_dev.app.lfb_dashboard
                from '@lfb_dev.app.source'
                main_file = 'streamlit_app.py'
                runtime_name = 'SYSTEM$WAREHOUSE_RUNTIME'
                query_warehouse = {os.environ['SNOWFLAKE_WAREHOUSE']}
                title = 'London Fire Brigade'""")
        run("execute streamlit lfb_dev.app.lfb_dashboard()")  # checks that the packages install
        run(SMOKE_TEST)
        result = run("call lfb_dev.app.smoke_test()").fetchone()[0]
    print(f"Deployed lfb_dev.app.lfb_dashboard. Ran inside Snowflake without errors: {result}")


if __name__ == "__main__":
    main()
