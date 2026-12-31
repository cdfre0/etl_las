"""Phase 1: the raw tables are complete copies of the source files."""
import pytest

FILES = {
    "incidents": {
        "LFB Incident data from 2009 - 2017.csv": 988_279,
        "LFB Incident data from 2018 - 2023.xlsx": 670_635,
        "LFB Incident data from 2024 onwards.xlsx": 385_142,
    },
    "mobilisations": {
        "LFB Mobilisation data from January 2009 - 2014.xlsx": 901_788,
        "LFB Mobilisation data from 2015 - 2020.xlsx": 883_641,
        "LFB Mobilisation data from 2021 - 2024.csv": 727_857,
        "LFB Mobilisation data from 2025.csv": 375_977,
    },
}
OTHER_TABLES = ["census_ts001", "census_ts011", "census_ts045", "census_ts054",
                "imd_2025", "borough_profiles"]
METADATA = {"_SOURCE_FILE", "_SOURCE_ROW", "_LOADED_AT"}


@pytest.mark.parametrize("table", FILES)
def test_row_count_per_file(rows, table):
    """Every row of every file arrived, and nothing was loaded twice."""
    loaded = rows(f"select _source_file, count(*) from raw.{table} group by 1")
    # Accept either a bare file name or a path that ends in it.
    assert {f.split("/")[-1]: n for f, n in loaded} == FILES[table]


@pytest.mark.parametrize("table", [*FILES, *OTHER_TABLES])
def test_no_row_loaded_twice(value, table):
    assert value(f"""select count(*) - count(distinct _source_file, _source_row)
                     from raw.{table}""") == 0


@pytest.mark.parametrize("table", [*FILES, *OTHER_TABLES])
def test_all_source_columns_are_text(rows, table):
    columns = rows(f"""select column_name, data_type from information_schema.columns
                       where table_schema = 'RAW' and table_name = '{table.upper()}'""")
    names = {name for name, _ in columns}
    assert METADATA <= names
    assert len(names - METADATA) >= 3
    assert [n for n, t in columns if n not in METADATA and t != "TEXT"] == []


@pytest.mark.parametrize("table", OTHER_TABLES)
def test_all_33_boroughs_present(rows, table):
    """Look for E09 codes in any column, so column naming doesn't matter."""
    found = rows(f"""select count(distinct f.value::string)
                     from (select object_construct(*) o from raw.{table}) t,
                          lateral flatten(input => t.o) f
                     where regexp_like(f.value::string, 'E09[0-9]{{6}}')""")
    assert found[0][0] == 33


def test_literal_null_text_is_preserved(value):
    """raw holds exactly what is in the files; cleaning happens in staging."""
    assert value("select count(*) from raw.mobilisations where delaycodeid = 'NULL'") > 0
