"""The app shell and the reading page render, with the shorter menu and tabs."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from astro.chart_engine import BirthData, compute_chart

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_first_screen_renders():
    at = AppTest.from_file(APP, default_timeout=90).run()
    assert not at.exception
    assert [e.label for e in at.sidebar.expander] == ["More tools"]


def test_reading_has_three_top_tabs():
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["chart"] = compute_chart(BirthData(
        name="Test", year=1990, month=1, day=2, hour=3, minute=4,
        latitude=28.6, longitude=77.2, tz_offset=5.5, place="Delhi",
    ))
    at.run()
    assert not at.exception
    labels = [t.label.split(" ", 1)[-1] for t in at.tabs]
    assert {"reading", "Why", "Details"} <= {l.replace("Your ", "") for l in labels}
