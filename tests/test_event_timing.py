"""Tests for event timing ("when will X happen?")."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime

from astro.chart_engine import BirthData, compute_chart
from astro.event_timing import EVENTS, build_event_timing, event_timing_markdown, planet_link

BIRTH = BirthData(
    name="Test", year=1990, month=5, day=15, hour=10, minute=30,
    latitude=28.6139, longitude=77.2090, tz_offset=5.5, place="New Delhi",
)
WHEN = datetime(2026, 1, 1)


def test_structure_and_order():
    chart = compute_chart(BIRTH)
    res = build_event_timing(chart, when=WHEN, horizon_years=12)
    assert [e["event"] for e in res["events"]] == list(EVENTS)
    for ev in res["events"]:
        assert ev["summary"]
        starts = [w["dasha_start"] for w in ev["windows"]]
        assert starts == sorted(starts)
        for w in ev["windows"]:
            assert w["dasha_start"] >= WHEN
            assert w["label"] in ("Strong", "Good", "Possible")
            if w["window_start"]:
                assert w["dasha_start"] <= w["window_start"] <= w["window_end"]
                assert "Jupiter" in w["transit_by"]


def test_some_event_has_windows_over_long_horizon():
    chart = compute_chart(BIRTH)
    res = build_event_timing(chart, when=WHEN, horizon_years=30, events=["Marriage"])
    assert res["events"][0]["windows"]


def test_planet_link_lord_and_karaka():
    chart = compute_chart(BIRTH)
    spec = EVENTS["Marriage"]
    lord7 = chart.house_lord(7)
    assert planet_link(chart, lord7, spec)["score"] > 0
    assert any("natural significator" in r for r in planet_link(chart, "Venus", spec)["why"])


def test_markdown_renders():
    chart = compute_chart(BIRTH)
    md = event_timing_markdown(build_event_timing(chart, when=WHEN, horizon_years=8, events=["Education"]))
    assert "Education" in md and "tendencies" in md


def test_narrow_window_inside_transit_window():
    chart = compute_chart(BIRTH)
    res = build_event_timing(chart, when=WHEN, horizon_years=12)
    seen = 0
    for ev in res["events"]:
        for w in ev["windows"]:
            if w["narrow_start"]:
                seen += 1
                assert w["window_start"] <= w["narrow_start"] < w["narrow_end"] <= w["window_end"]
                assert w["narrow_text"] and w["narrow_by"]
                assert (w["narrow_end"] - w["narrow_start"]).days <= (w["window_end"] - w["window_start"]).days
    assert seen >= 1
