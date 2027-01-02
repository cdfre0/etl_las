"""Phase 3: every question has a result, and the key figures reconcile with the facts.

Each question N is answered by at least one view or table `marts.rpt_qNN_<name>`.
The tests for questions 2, 7, 8 and 9 also need the names and columns used below.
"""
import re

import pytest
from conftest import ROOT

QUESTIONS = range(1, 13)


@pytest.mark.parametrize("n", QUESTIONS)
def test_question_has_a_result(rows, value, n):
    names = [r[0] for r in rows(f"""select table_name from information_schema.tables
        where table_schema = 'MARTS' and startswith(table_name, 'RPT_Q{n:02d}_')""")]
    assert names
    for name in names:
        assert value(f"select count(*) from marts.{name}") > 0, name


def test_q02_target_share_reconciles(rows):
    """rpt_q02_target_by_area: inner_outer_london, incidents, incidents_within_target."""
    reported = rows("""select inner_outer_london, sum(incidents), sum(incidents_within_target)
                       from marts.rpt_q02_target_by_area group by 1 order by 1""")
    direct = rows("""
        select b.inner_outer_london, count(*), count_if(f.first_pump_attendance_seconds <= 360)
        from marts.fct_incident f
        join marts.dim_location l on l.location_key = f.location_key
        join marts.dim_borough b on b.borough_key = l.borough_key
        where f.first_pump_attendance_seconds is not null and b.borough_key <> -1
        group by 1 order by 1""")
    assert [r[0] for r in reported] == ["Inner London", "Outer London"]
    assert reported == direct


# Annual averages for 2019-2023, recomputed from the facts.
RATE_TESTS = {
    # rpt_q07_deprivation: borough_code, imd_average_score, incidents_per_1000_residents
    "q07": ("rpt_q07_deprivation", "incidents_per_1000_residents",
            "count(*) / 5 / max(b.population) * 1000", "true"),
    # rpt_q08_social_housing: borough_code, pct_social_rented, dwelling_fires_per_1000_households
    "q08": ("rpt_q08_social_housing", "dwelling_fires_per_1000_households",
            "count(*) / 5 / max(b.households) * 1000",
            "t.incident_group = 'Fire' and p.property_category = 'Dwelling'"),
    # rpt_q09_car_ownership: borough_code, pct_households_no_car, mean_attendance_seconds
    "q09": ("rpt_q09_car_ownership", "mean_attendance_seconds",
            "avg(f.first_pump_attendance_seconds)", "true"),
}


@pytest.mark.parametrize("question", RATE_TESTS)
def test_borough_rates_reconcile(rows, question):
    view, measure, formula, condition = RATE_TESTS[question]
    reported = dict(rows(f"select borough_code, {measure} from marts.{view}"))
    direct = dict(rows(f"""
        select b.borough_code, {formula}
        from marts.fct_incident f
        join marts.dim_location l on l.location_key = f.location_key
        join marts.dim_borough b on b.borough_key = l.borough_key
        join marts.dim_incident_type t on t.incident_type_key = f.incident_type_key
        join marts.dim_property p on p.property_key = f.property_key
        where f.call_date_key between 20190101 and 20231231 and b.borough_key <> -1 and {condition}
        group by 1"""))
    assert len(direct) == 33
    assert reported.keys() == direct.keys()
    for code, want in direct.items():
        assert float(reported[code]) == pytest.approx(float(want), rel=0.001), code


def test_findings_cover_every_question():
    """docs/FINDINGS.md has a heading such as '## Q7 ...' for each question, with a number in it."""
    text = (ROOT / "docs/FINDINGS.md").read_text()
    sections = dict(re.findall(r"^#+ Q(\d+)\b(.*?)(?=^#+ Q\d+\b|\Z)", text, re.M | re.S))
    assert {int(n) for n in sections} == set(QUESTIONS)
    assert [n for n, body in sections.items() if len(body.split()) < 25 or not re.search(r"\d", body)] == []
