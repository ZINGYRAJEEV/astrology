"""Visitors outside India: time zones, daylight saving and birth place."""

from datetime import datetime
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from astro import clock, geo

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.mark.parametrize("lat, lon, tz", [
    (-23.55, -46.63, "America/Sao_Paulo"),
    (55.75, 37.62, "Europe/Moscow"),
    (-36.85, 174.76, "Pacific/Auckland"),
    (-26.20, 28.05, "Africa/Johannesburg"),
])
def test_gps_gives_the_local_time_zone(lat, lon, tz):
    assert geo.place_from_coordinates(lat, lon).timezone == tz


def test_clock_changeover_hours_are_handled_and_flagged():
    for dt in (datetime(2025, 3, 30, 1, 30), datetime(2025, 10, 26, 1, 30)):
        assert geo.tz_offset_hours("Europe/London", dt) == 0.0
        assert geo.dst_note("Europe/London", dt)
    assert geo.dst_note("Europe/London", datetime(2025, 6, 1, 12, 0)) is None


def test_time_now_follows_the_place_not_the_server():
    gap = clock.now_at(offset_hours=5.5) - clock.now_at(offset_hours=0)
    assert abs(gap.total_seconds() - 5.5 * 3600) < 5


def test_calculate_waits_for_a_birth_place():
    at = AppTest.from_file(APP, default_timeout=90).run()
    button = next(b for b in at.button if b.label == "Calculate Chart")
    assert button.disabled
    at.text_input(key="landing_q").input("Leicester").run()
    assert not next(b for b in at.button if b.label == "Calculate Chart").disabled
    assert not at.exception


@pytest.mark.parametrize("page, prefix, button", [
    ("pages/today_dashboard.py", "td_loc", "Show my day"),
    ("pages/muhurta_finder.py", "mh_loc", "Find Muhurta"),
])
def test_day_screens_can_search_any_town(page, prefix, button):
    at = AppTest.from_file(APP, default_timeout=90).run()
    at.switch_page(page).run()
    if prefix == "td_loc":  # Today also needs a birth place before it can run
        at.text_input(key="td_b_q").input("Delhi").run()
    at.text_input(key=f"{prefix}_q").input("Berlin").run()
    assert "Berlin" in at.selectbox(key=f"{prefix}_pick").options[0]
    next(b for b in at.button if button in b.label).click().run()
    assert not at.exception
