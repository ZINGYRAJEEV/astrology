"""Well-documented births: engine positions match published data, and the
10th-house (career) verdict credits growth-house malefics and strong karakas."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from astro.chart_engine import BirthData, compute_chart
from astro.interpret import analyse_all_houses

EINSTEIN = BirthData(name="Einstein", year=1879, month=3, day=14, hour=11, minute=30,
                     latitude=48.4011, longitude=9.9876, tz_offset=0.6667, place="Ulm")
OBAMA = BirthData(name="Obama", year=1961, month=8, day=4, hour=19, minute=24,
                  latitude=21.3069, longitude=-157.8583, tz_offset=-10.0, place="Honolulu")
INDIRA = BirthData(name="Indira", year=1917, month=11, day=19, hour=23, minute=11,
                   latitude=25.4358, longitude=81.8463, tz_offset=5.5, place="Prayagraj")


def test_einstein_positions_match_published():
    c = compute_chart(EINSTEIN)
    assert c.lagna_sign == "Gemini"
    assert c.planets["Moon"].sign == "Scorpio"
    assert c.planets["Moon"].nakshatra == "Jyeshtha"


def test_indira_gandhi_lagna_and_moon():
    c = compute_chart(INDIRA)
    assert c.lagna_sign == "Cancer"
    assert c.planets["Moon"].sign == "Capricorn"
    assert c.planets["Moon"].nakshatra == "Uttara Ashadha"


def test_career_not_condemned_by_growth_house_malefics_or_karaka_saturn():
    # Einstein: Sun/Saturn in the 10th (growth house) used to count as afflictions.
    assert analyse_all_houses(compute_chart(EINSTEIN))[10].verdict != "Challenged"
    # Obama: strong own-sign Saturn aspects the 10th (career karaka).
    assert analyse_all_houses(compute_chart(OBAMA))[10].verdict != "Challenged"
    assert analyse_all_houses(compute_chart(INDIRA))[10].verdict != "Challenged"
