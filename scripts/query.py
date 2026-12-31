"""Run one read-only SQL query and print the result.

Usage: uv run --env-file .env scripts/query.py "select count(*) from marts.fct_incident"
"""
import sys

from snowflake_connection import connect

ALLOWED = ("select", "with", "show", "describe", "desc")


def main() -> None:
    sql = sys.argv[1].strip().rstrip(";")
    if ";" in sql or sql.split(None, 1)[0].lower() not in ALLOWED:
        sys.exit("Only a single SELECT, WITH, SHOW or DESCRIBE statement is allowed.")
    with connect() as conn:
        cur = conn.cursor().execute(sql)
        print(" | ".join(c[0] for c in cur.description))
        for row in cur.fetchmany(500):
            print(" | ".join(str(v) for v in row))


if __name__ == "__main__":
    main()
