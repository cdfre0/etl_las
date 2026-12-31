"""Phase 2: the star schema is complete, consistent and matches the source files."""
import csv
import json

import fastexcel
import pytest
from conftest import ROOT

DIMENSIONS = {
    "dim_date": "date_key",
    "dim_time_of_day": "hour_key",
    "dim_location": "location_key",
    "dim_station": "station_key",
    "dim_incident_type": "incident_type_key",
    "dim_property": "property_key",
    "dim_delay_code": "delay_code_key",
    "dim_mobilisation_type": "mobilisation_type_key",
    "dim_borough": "borough_key",
}
# (table, foreign key, dimension)
FOREIGN_KEYS = [
    ("fct_incident", "call_date_key", "dim_date"),
    ("fct_incident", "call_hour_key", "dim_time_of_day"),
    ("fct_incident", "incident_type_key", "dim_incident_type"),
    ("fct_incident", "property_key", "dim_property"),
    ("fct_incident", "location_key", "dim_location"),
    ("fct_incident", "ground_station_key", "dim_station"),
    ("fct_incident", "first_pump_station_key", "dim_station"),
    ("fct_incident", "second_pump_station_key", "dim_station"),
    ("fct_mobilisation", "mobilised_date_key", "dim_date"),
    ("fct_mobilisation", "call_hour_key", "dim_time_of_day"),
    ("fct_mobilisation", "deployed_from_station_key", "dim_station"),
    ("fct_mobilisation", "ground_station_key", "dim_station"),
    ("fct_mobilisation", "incident_type_key", "dim_incident_type"),
    ("fct_mobilisation", "property_key", "dim_property"),
    ("fct_mobilisation", "location_key", "dim_location"),
    ("fct_mobilisation", "delay_code_key", "dim_delay_code"),
    ("fct_mobilisation", "mobilisation_type_key", "dim_mobilisation_type"),
    ("dim_location", "borough_key", "dim_borough"),
    ("dim_station", "home_borough_key", "dim_borough"),
]


# --- Facts -----------------------------------------------------------------------------------

@pytest.mark.parametrize("name, sql, expected", [
    ("incidents", "select count(*) from marts.fct_incident", 2_044_056),
    ("unique incidents", "select count(distinct incident_number) from marts.fct_incident", 2_044_056),
    ("mobilisations", "select count(*) from marts.fct_mobilisation", 2_883_026),
    ("unique mobilisations",
     "select count(distinct resource_mobilisation_id) from marts.fct_mobilisation", 2_883_026),
    ("mobilisations without an incident",
     "select count(*) from marts.fct_mobilisation where not has_incident_record", 9_976),
    ("incidents without mobilisations",
     "select count(*) from marts.fct_incident where mobilisation_count = 0", 150_958),
    ("incidents without a first pump time",
     "select count(*) from marts.fct_incident where first_pump_attendance_seconds is null", 150_252),
    ("mobilisations without an incident on 2023-12-31, the day missing from incidents",
     """select count(*) from marts.fct_mobilisation
        where mobilised_date_key = 20231231 and not has_incident_record""", 550),
    ("incidents on 2023-12-31",
     "select count(*) from marts.fct_incident where call_date_key = 20231231", 0),
    ("first call date", "select min(call_date_key) from marts.fct_incident", 20090101),
    ("last call date", "select max(call_date_key) from marts.fct_incident", 20260930),
    ("turnout + travel differs from attendance",
     """select count(*) from marts.fct_mobilisation
        where turnout_time_seconds + travel_time_seconds <> attendance_time_seconds""", 0),
    ("mobilisation counts agree between the two facts",
     """select (select sum(mobilisation_count) from marts.fct_incident)
             - (select count(*) from marts.fct_mobilisation where has_incident_record)""", 0),
])
def test_fact_figures(value, name, sql, expected):
    assert value(sql) == expected, name


# --- Keys ------------------------------------------------------------------------------------

@pytest.mark.parametrize("table, key", DIMENSIONS.items())
def test_dimension_key_is_unique_and_has_unknown_row(rows, table, key):
    total, distinct, missing, unknown = rows(f"""
        select count(*), count(distinct {key}), count_if({key} is null), count_if({key} = -1)
        from marts.{table}""")[0]
    assert total == distinct
    assert missing == 0
    assert unknown == 1


@pytest.mark.parametrize("table, fk, dimension", FOREIGN_KEYS)
def test_foreign_key_always_matches(value, table, fk, dimension):
    key = DIMENSIONS[dimension]
    assert value(f"""select count(*) from marts.{table} t
                     left join marts.{dimension} d on t.{fk} = d.{key}
                     where d.{key} is null""") == 0


@pytest.mark.parametrize("fk, limit", [
    ("call_date_key", 0), ("call_hour_key", 0), ("location_key", 744),
    ("property_key", 48), ("ground_station_key", 3), ("incident_type_key", 175),
])
def test_unknown_rows_are_not_hiding_failed_lookups(value, fk, limit):
    """-1 may only be used where the source value is really missing (see data_profile.md)."""
    assert value(f"select count(*) from marts.fct_incident where {fk} = -1") <= limit


# --- Borough figures, recomputed here from the source files ------------------------------------

def census(table):
    path = ROOT / f"data/raw/census2021/{table}/census2021-{table}-ltla.csv"
    with open(path, encoding="utf-8-sig") as f:
        return {r["geography code"]: r for r in csv.DictReader(f)
                if r["geography code"].startswith("E09")}


def column(row, ending):
    """Value of the column whose name ends with `ending`, ignoring the '; measures' suffix."""
    matches = [v for k, v in row.items() if k.removesuffix("; measures: Value").endswith(ending)]
    assert len(matches) == 1, ending
    return float(matches[0])


@pytest.fixture(scope="session")
def expected_boroughs():
    ts001, ts011, ts045, ts054 = (census(t) for t in ("ts001", "ts011", "ts045", "ts054"))
    sheet = fastexcel.read_excel(
        ROOT / "data/raw/imd2025/File_10_IoD2025_LAD_Summaries_lower-tier_v2.xlsx")
    imd = {r["Local Authority District code (2024)"]: float(r["IMD - Average score "])
           for r in sheet.load_sheet("IMD", dtypes="string").to_polars().to_dicts()}
    path = ROOT / "data/raw/borough_profiles/london-borough-profiles_unofficial-copy.csv"
    with open(path, encoding="cp1252") as f:
        area = {r["Code"]: r["Inner/_Outer_London"] for r in csv.DictReader(f)}

    # The Census household totals differ by 1-2 between tables, so each percentage uses the
    # total of its own table. `households` comes from TS054.
    result = {}
    for code in ts001:
        d, c, t = ts011[code], ts045[code], ts054[code]
        result[code] = {
            "inner_outer_london": area[code],
            "population": column(ts001[code], "Residence type: Total"),
            "households": column(t, "Total: All households"),
            "pct_households_no_car":
                100 * column(c, "No cars or vans in household") / column(c, "Total: All households"),
            "pct_social_rented":
                100 * column(t, "household: Social rented") / column(t, "Total: All households"),
            "pct_households_deprived":
                100 * (1 - column(d, "not deprived in any dimension")
                       / column(d, "Total: All households")),
            "imd_average_score": imd[code],
        }
    assert len(result) == 33
    return result


def test_borough_figures_match_source_files(rows, expected_boroughs):
    """Percentages are on a 0-100 scale."""
    fields = list(next(iter(expected_boroughs.values())))
    actual = {r[0]: r[1:] for r in rows(
        f"select borough_code, {', '.join(fields)} from marts.dim_borough where borough_key <> -1")}
    assert actual.keys() == expected_boroughs.keys()
    for code, expected in expected_boroughs.items():
        for field, got in zip(fields, actual[code]):
            want = expected[field]
            if isinstance(want, str):
                assert got == want, (code, field)
            else:
                assert got is not None and float(got) == pytest.approx(want, abs=0.05), (code, field)


def test_total_population_matches_census(value):
    assert value("select sum(population) from marts.dim_borough where borough_key <> -1") == 8_799_728


# --- Tests and documentation inside the dbt project ---------------------------------------------

@pytest.fixture(scope="session")
def manifest():
    return json.loads((ROOT / "dbt/target/manifest.json").read_text())


def dbt_tests(manifest):
    """(test type, model, column) for every generic dbt test that can fail the build."""
    for node in manifest["nodes"].values():
        meta = node.get("test_metadata")
        if meta and node.get("attached_node") and node["config"]["severity"].lower() == "error":
            yield meta["name"], node["attached_node"].split(".")[-1], node["column_name"].lower()


def test_dbt_tests_cover_all_keys(manifest):
    present = set(dbt_tests(manifest))
    keys = [*DIMENSIONS.items(), ("fct_incident", "incident_number"),
            ("fct_mobilisation", "resource_mobilisation_id")]
    required = {(t, model, col) for model, col in keys for t in ("unique", "not_null")}
    required |= {("relationships", t, fk) for t, fk, _ in FOREIGN_KEYS if t.startswith("fct_")}
    assert required - present == set()


def test_every_mart_table_and_column_is_described(manifest, rows):
    models = {n["name"]: n for n in manifest["nodes"].values()
              if n["resource_type"] == "model" and n["schema"].lower() == "marts"}
    actual = rows("""select lower(table_name), lower(column_name)
                     from information_schema.columns where table_schema = 'MARTS'""")
    assert actual
    missing = [f"{t}.{c}" for t, c in actual if t not in models
               or not models[t]["description"]
               or not {k.lower(): v for k, v in models[t]["columns"].items()}
                      .get(c, {}).get("description")]
    assert missing == []
