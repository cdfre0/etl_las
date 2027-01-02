"""Load the source files into the `raw` schema, exactly as they are, with every column as text.

Usage: uv run --env-file .env scripts/load_raw.py [table ...]     (no table = load everything)

One known difference: the Excel reader rounds coordinates to 9 decimals (about 0.1 mm).

A table is replaced only after all its files have been uploaded and counted, in one statement.
A failed run therefore leaves the previous version in place, and a repeated run gives the same rows.
"""
import re
import sys
import tempfile
from pathlib import Path

import fastexcel
import polars as pl
from snowflake_connection import connect

DATA = Path(__file__).resolve().parents[1] / "data/raw"

# table -> its files. The names must match exactly; a missing file stops the load.
SOURCES = {
    "incidents": [
        "incidents/LFB Incident data from 2009 - 2017.csv",
        "incidents/LFB Incident data from 2018 - 2023.xlsx",
        "incidents/LFB Incident data from 2024 onwards.xlsx",
    ],
    "mobilisations": [
        "mobilisations/LFB Mobilisation data from January 2009 - 2014.xlsx",
        "mobilisations/LFB Mobilisation data from 2015 - 2020.xlsx",
        "mobilisations/LFB Mobilisation data from 2021 - 2024.csv",
        "mobilisations/LFB Mobilisation data from 2025.csv",
    ],
    "census_ts001": ["census2021/ts001/census2021-ts001-ltla.csv"],
    "census_ts011": ["census2021/ts011/census2021-ts011-ltla.csv"],
    "census_ts045": ["census2021/ts045/census2021-ts045-ltla.csv"],
    "census_ts054": ["census2021/ts054/census2021-ts054-ltla.csv"],
    "imd_2025": ["imd2025/File_10_IoD2025_LAD_Summaries_lower-tier_v2.xlsx"],
    "borough_profiles": ["borough_profiles/london-borough-profiles_unofficial-copy.csv"],
}
SHEETS = {"imd_2025": "IMD"}  # other workbooks have a single sheet
ENCODINGS = {"borough_profiles": "cp1252"}  # other CSV files are UTF-8


def column_name(header: str) -> str:
    """'IncGeo_BoroughCode' -> 'incgeo_boroughcode', 'Notional Cost (£)' -> 'notional_cost'."""
    return re.sub(r"[^a-z0-9]+", "_", header.lower()).strip("_")


def read_as_text(table: str, path: Path) -> pl.DataFrame:
    if path.suffix == ".csv":
        df = pl.read_csv(
            path,
            infer_schema=False,
            encoding=ENCODINGS.get(table, "utf8"),
        )
    else:
        sheet = fastexcel.read_excel(path).load_sheet(SHEETS.get(table, 0), dtypes="string")
        df = sheet.to_polars()

    names = [column_name(c) for c in df.columns]
    if len(set(names)) != len(names) or "" in names:
        raise ValueError(f"{path.name}: column names are empty or repeated after cleaning")
    df.columns = names
    return df.with_columns(
        pl.lit(path.name).alias("_source_file"),
        pl.int_range(1, pl.len() + 1).alias("_source_row"),  # 1 = first row under the header
    )


def load_table(conn, table: str) -> None:
    paths = [DATA / name for name in SOURCES[table]]
    cur = conn.cursor()
    cur.execute("create or replace temporary stage raw.load_stage file_format = (type = parquet)")

    columns: dict[str, None] = {}  # union of the columns of all files, in order
    expected = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i, path in enumerate(paths):
            df = read_as_text(table, path)
            print(f"{table}: read {df.height:,} rows from {path.name}", flush=True)
            expected += df.height
            columns |= dict.fromkeys(df.columns)
            file = Path(tmp) / f"{table}_{i}.parquet"
            df.write_parquet(file, compression="snappy", row_group_size=100_000)
            del df
            cur.execute(f"put 'file://{file}' @raw.load_stage auto_compress = false")

    types = {"_source_row": "number"}
    definition = ", ".join(f'"{c.upper()}" {types.get(c, "text")}' for c in columns)
    cur.execute(f"create or replace temporary table raw.{table}__new ({definition})")
    cur.execute(f"""copy into raw.{table}__new from @raw.load_stage
                    match_by_column_name = case_insensitive on_error = abort_statement""")

    loaded = cur.execute(f"select count(*) from raw.{table}__new").fetchone()[0]
    if loaded != expected:
        raise RuntimeError(f"{table}: expected {expected:,} rows but loaded {loaded:,}")
    cur.execute(f"""create or replace table raw.{table} as
                    select *, current_timestamp()::timestamp_ntz as _loaded_at
                    from raw.{table}__new""")
    print(f"{table}: loaded {loaded:,} rows", flush=True)


def main() -> None:
    tables = sys.argv[1:] or list(SOURCES)
    if unknown := set(tables) - set(SOURCES):
        sys.exit(f"Unknown table: {', '.join(sorted(unknown))}. Choose from: {', '.join(SOURCES)}")
    missing = [str(DATA / f) for t in tables for f in SOURCES[t] if not (DATA / f).is_file()]
    if missing:
        sys.exit("Missing source files:\n  " + "\n  ".join(missing))
    with connect() as conn:
        for table in tables:
            load_table(conn, table)


if __name__ == "__main__":
    main()
