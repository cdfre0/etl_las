"""Phase 4: the dashboard runs, covers every question, and is deployed.

The entry page is app/streamlit_app.py; any further pages are in app/pages/.
"""
import re

import pytest
from conftest import ROOT
from streamlit.testing.v1 import AppTest

APP = ROOT / "app"
PAGES = [APP / "streamlit_app.py", *sorted((APP / "pages").glob("*.py"))]


@pytest.fixture(scope="session")
def rendered():
    """Run every page once and collect its visible text."""
    text = ""
    for page in PAGES:
        app = AppTest.from_file(str(page), default_timeout=120).run()
        assert not app.exception, (page.name, [e.value for e in app.exception])
        assert not app.error, (page.name, [e.value for e in app.error])
        for kind in ("title", "header", "subheader", "markdown", "caption", "info", "warning"):
            text += "\n".join(str(e.value) for e in getattr(app, kind)) + "\n"
    return text


def test_every_question_is_shown(rendered):
    assert {int(n) for n in re.findall(r"\bQ(\d+)\b", rendered)} >= set(range(1, 13))


@pytest.mark.parametrize("topic, pattern", [
    ("attendance times are capped", r"1,?200|20 min"),
    ("correlation is not causation", r"correlation"),
    ("roadworks cannot be isolated", r"roadworks"),
    ("vehicle types are not in the data", r"vehicle type"),
    ("City of London is a special case", r"City of London"),
])
def test_limitations_are_stated(rendered, topic, pattern):
    assert re.search(pattern, rendered, re.I), topic


def test_app_is_deployed(rows):
    assert len(rows("show streamlits in database lfb_dev")) >= 1
