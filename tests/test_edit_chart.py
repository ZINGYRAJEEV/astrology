"""Editing a chart keeps its place, and the birth time zone can be corrected."""

from datetime import time
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def _calculate(at):
    next(b for b in at.button if b.label == "Calculate Chart").click().run()
    assert not at.exception
    return at.session_state["chart"].birth


def _new_chart():
    """Calculate a Leicester chart, then open the reading page on it afresh."""
    first_visit = AppTest.from_file(APP, default_timeout=90).run()
    first_visit.text_input(key="landing_q").input("Leicester").run()
    birth = _calculate(first_visit)
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["chart"] = first_visit.session_state["chart"]
    return at.run(), birth


def test_editing_the_time_keeps_the_place():
    at, first = _new_chart()
    assert not next(b for b in at.button if b.label == "Calculate Chart").disabled
    at.time_input(key="edit_time").set_value(time(14, 30)).run()
    second = _calculate(at)
    assert (second.place, second.latitude, second.hour) == (first.place, first.latitude, 14)


def test_corrected_time_zone_is_used_and_kept():
    at, first = _new_chart()
    assert first.tz_offset == 0.0
    at.toggle(key="edit_tzfix").set_value(True).run()
    at.number_input(key="edit_tzval_0.0").set_value(1.0).run()
    assert _calculate(at).tz_offset == 1.0
    at.time_input(key="edit_time").set_value(time(9, 0)).run()
    assert _calculate(at).tz_offset == 1.0
