"""The one-page Life Journey summary is derived from the prediction, so it must
agree with it, render every panel, and escape user-supplied text."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from astro.chart_engine import BirthData
from astro.journey import ALL_PANELS, build_journey, journey_html, standalone_html
from astro.prediction import predict_from_birth


def _pred(name="Test Native"):
    b = BirthData(name=name, year=2002, month=8, day=19, hour=23, minute=5,
                  latitude=24.186, longitude=84.304, tz_offset=5.5, place="Daltonganj")
    return predict_from_birth(b, "General reading")


def test_summary_agrees_with_report_verdicts():
    pred = _pred()
    j = build_journey(pred)
    by_area = {lp["area"]: lp for lp in pred["life_predictions"]}
    assert len(j["areas"]) == 6
    for a in j["areas"]:
        assert a["verdict"] == by_area[a["area"]]["verdict"]
        assert a["score"] == by_area[a["area"]]["score"]
    assert len(j["focus5"]) == 5
    # the weakest verdicts come first in the "focus now" list
    rank = {"Challenged": 0, "Mixed": 1, "Supported": 2}
    ranks = [rank[f["verdict"]] for f in j["focus5"]]
    assert ranks == sorted(ranks)
    assert "**" not in j["summary"]


def test_all_panels_render_and_page_is_self_contained():
    j = build_journey(_pred())
    html = journey_html(j, ALL_PANELS, cols=4)
    for title in ("Life at a Glance", "Life Compass", "Planetary Team", "Current Life Chapter",
                  "Next Chapters", "Year-by-Year Map", "Strengths and Challenges", "Five Things"):
        assert title in html
    page = standalone_html(j)
    assert page.startswith("<!DOCTYPE html>") and "<script" not in page.lower()


def test_user_text_is_escaped():
    j = build_journey(_pred(name="<script>alert(1)</script>"))
    page = standalone_html(j)
    assert "<script>alert(1)" not in page
    assert "&lt;script&gt;" in page
