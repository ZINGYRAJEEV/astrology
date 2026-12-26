"""The report must not contradict itself: one verdict per life area, and every
sentence, score and timing line must agree with it."""

import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from astro.chart_engine import BirthData
from astro.friendly_report import SCORE_BANDS
from astro.prediction import predict_from_birth, prediction_markdown

PEOPLE = [
    ("A", 1990, 5, 15, 14, 30, 28.6139, 77.2090),
    ("B", 1985, 11, 2, 6, 10, 19.07, 72.87),
    ("C", 1972, 1, 26, 23, 45, 13.08, 80.27),
    ("D", 2001, 8, 9, 3, 20, 22.57, 88.36),
    ("E", 1963, 3, 30, 12, 0, 26.12, 85.39),
]


@pytest.fixture(scope="module", params=PEOPLE, ids=[p[0] for p in PEOPLE])
def report(request):
    n, y, m, d, h, mi, la, lo = request.param
    b = BirthData(name=n, year=y, month=m, day=d, hour=h, minute=mi,
                  latitude=la, longitude=lo, tz_offset=5.5, place="Test")
    pred = predict_from_birth(b, "General reading")
    return pred, prediction_markdown(pred)


def test_scores_match_verdict_bands(report):
    pred, _ = report
    for lp in pred["life_predictions"]:
        lo, hi = SCORE_BANDS[lp["verdict"]]
        assert lo <= lp["score"] <= hi, (lp["area"], lp["verdict"], lp["score"])


def test_higher_score_never_has_harsher_label(report):
    pred, _ = report
    rank = {"Challenged": 0, "Mixed": 1, "Supported": 2}
    lps = pred["life_predictions"]
    for a in lps:
        for b in lps:
            if a["score"] > b["score"]:
                assert rank[a["verdict"]] >= rank[b["verdict"]], (a["area"], b["area"])


def test_personality_verdict_is_single(report):
    pred, _ = report
    who = pred["life_predictions"][0]["verdict"]
    for fl in pred["focus_friendly"]:
        if fl["plain"].startswith("**Personality & Self**"):
            short = {"Supported": "works in your favor", "Mixed": "depends on your choices",
                     "Challenged": "needs conscious effort"}[who]
            assert short in fl["plain"]


def test_explanations_agree_with_verdict(report):
    _, md = report
    for m in re.finditer(r"Your ([\w &]+) area is \*\*(\w+)\*\*([^\n]*)", md):
        verdict, body = m.group(2), m.group(3)
        if verdict != "Supported":
            assert "so this reads as a natural strength" not in body, m.group(1)
        if verdict == "Challenged":
            assert "works in your favour" not in body
    # Never call a strong ruler "stressed"/"weak" in the health paragraph.
    for m in re.finditer(r"ruled by \*\*([^*]+)\*\*, which is (Own Sign|Exalted)([^\n]*)", md):
        assert "A stressed" not in m.group(3)
        assert "even where the ruling planet is weak" not in m.group(3)
    assert "is high of support" not in md and "helps of support" not in md


def test_timing_lines_match_chapter_takeaways(report):
    pred, _ = report
    for ch in pred["chart_explain"]["timing_chapters"]:
        for area, take in ch["takeaways"].items():
            lines = " ".join(
                " ".join(ph["areas"][area]) for ph in ch["phases"]
            )
            if take.startswith("Challenged"):
                assert "clearer money window" not in lines
                assert "Strong window for mantra" not in lines
                assert "Openings via skill" not in lines
                assert "well supported" not in lines
            if take.startswith("Favourable"):
                assert "Pressure or role uncertainty" not in lines
                assert "budget tightly" not in lines
                assert "needs extra care" not in lines


def test_working_vs_effort_follow_area_verdicts(report):
    pred, _ = report
    ex = pred["chart_explain"]
    good = {a["name"] for a in ex["life_areas"] if a["tone"] == "good"}
    other = {a["name"] for a in ex["life_areas"] if a["tone"] != "good"}
    wve = ex["working_vs_effort"]
    assert set(wve["working"]) == good
    assert set(wve["effort"]) == other


def test_report_includes_doshas_and_event_timing():
    from astro.chart_engine import BirthData, compute_chart
    from astro.report import build_markdown, build_pdf
    c = compute_chart(BirthData(name="t", year=1990, month=5, day=15, hour=10, minute=30,
                                latitude=28.6139, longitude=77.2090, tz_offset=5.5, place="Delhi"))
    md = build_markdown(c)
    assert "Doshas and Specific Remedies" in md and "Event Timing" in md
    assert "Marriage - " in md and "Shrapit dosha" in md
    pdf = build_pdf(c)
    assert pdf[:4] == b"%PDF" and len(pdf) > 5000
