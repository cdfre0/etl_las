"""Shared connection for the acceptance tests.

PROTECTED: agents must not change anything in this folder. The tests query Snowflake directly
and do not use dbt, so the code being tested cannot influence them.
"""
import os
from pathlib import Path

import pytest
import snowflake.connector

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def connection():
    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        authenticator="SNOWFLAKE_JWT",
        private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"],
        role=os.environ["SNOWFLAKE_ROLE"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        login_timeout=30,
        server_session_keep_alive=False,
    )
    yield conn
    conn.close()


@pytest.fixture(scope="session")
def rows(connection):
    """Run SQL and return all rows."""
    return lambda sql: connection.cursor().execute(sql).fetchall()


@pytest.fixture(scope="session")
def value(rows):
    """Run SQL and return the single value it produces."""
    return lambda sql: rows(sql)[0][0]
