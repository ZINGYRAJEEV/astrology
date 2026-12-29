"""Typed coordinates get a suggested time zone, which a typed value overrides."""

from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def _manual():
    at = AppTest.from_file(APP, default_timeout=90).run()
    at.radio(key="landing_place_mode").set_value("Manual lat/long").run()
    return at


def _enter(at, lat, lon):
    at.number_input(key="landing_lat").set_value(lat).run()
    at.number_input(key="landing_lon").set_value(lon).run()
    assert not at.exception
    return at.number_input(key="landing_tz").value


def test_time_zone_fills_in_for_the_birth_date():
    at = _manual()
    at.number_input(key="landing_lat").set_value(51.5074).run()
    assert at.number_input(key="landing_tz").value is None  # one coordinate is not enough
    assert any("India 5.5 (not 5.30)" in c.value for c in at.caption)
    assert _enter(at, 51.5074, -0.1278) == 0.0
    at.date_input(key="landing_date").set_value(date(1990, 7, 1)).run()
    assert at.number_input(key="landing_tz").value == 1.0


def test_a_typed_time_zone_is_not_overwritten():
    at = _manual()
    assert _enter(at, 28.6139, 77.2090) == 5.5
    at.number_input(key="landing_tz").set_value(6.5).run()
    assert _enter(at, 51.5074, -0.1278) == 6.5
