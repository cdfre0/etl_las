"""Run one read-only SQL query and print the result.

Usage: uv run --env-file .env scripts/query.py "select count(*) from marts.fct_incident"
"""
import os
import sys

import snowflake.connector

ALLOWED = ("select", "with", "show", "describe", "desc")


def main() -> None:
    sql = sys.argv[1].strip().rstrip(";")
    if ";" in sql or sql.split(None, 1)[0].lower() not in ALLOWED:
        sys.exit("Only a single SELECT, WITH, SHOW or DESCRIBE statement is allowed.")
    with snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        authenticator="SNOWFLAKE_JWT",
        private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"],
        role=os.environ["SNOWFLAKE_ROLE"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        server_session_keep_alive=False,
    ) as conn:
        cur = conn.cursor().execute(sql)
        print(" | ".join(c[0] for c in cur.description))
        for row in cur.fetchmany(500):
            print(" | ".join(str(v) for v in row))


if __name__ == "__main__":
    main()
