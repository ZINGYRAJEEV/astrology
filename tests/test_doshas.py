"""Tests for dosha detection."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from astro.chart_engine import BirthData, compute_chart
from astro.doshas import detect_doshas, doshas_markdown, kaal_sarp, manglik, pitra

NAMES = {"Kaal Sarp", "Pitra", "Manglik", "Guru Chandal", "Shrapit", "Grahan"}


def _chart(y, m, d, h=10):
    return compute_chart(BirthData(name="t", year=y, month=m, day=d, hour=h, minute=0,
                                   latitude=28.6139, longitude=77.2090, tz_offset=5.5))


def test_partition_and_remedies():
    for args in [(1990, 5, 15), (1985, 3, 2), (2001, 11, 9), (1975, 8, 21)]:
        res = detect_doshas(_chart(*args))
        names = {d["name"] for d in res["doshas"]} | set(res["clear"])
        assert names == NAMES
        for d in res["doshas"]:
            assert d["detail"] and d["remedies"] and d["strength"] != "None"
    assert "tendency" in doshas_markdown(res)


def test_manglik_matches_mars_house():
    for args in [(1990, 5, 15), (1985, 3, 2), (2001, 11, 9), (1975, 8, 21), (1992, 1, 30)]:
        c = _chart(*args)
        moon_h = (c.planets["Mars"].sign_index - c.planets["Moon"].sign_index) % 12 + 1
        expect = c.planets["Mars"].house in {1, 4, 7, 8, 12} or moon_h in {1, 4, 7, 8, 12}
        assert manglik(c)["present"] == expect


def test_kaal_sarp_rule_consistent():
    found = 0
    for y in range(1960, 2010, 3):
        c = _chart(y, 6, 15)
        r = c.planets["Rahu"].longitude
        n = sum(((c.planets[p].longitude - r) % 360) < 180
                for p in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"])
        ks = kaal_sarp(c)
        assert ks["present"] == (n in (0, 1, 6, 7))
        if ks["present"] and n in (0, 7):
            assert ks["strength"] == "Full"
        found += ks["present"]
    assert found >= 1


def test_pitra_requires_fact():
    for y in range(1970, 2005, 2):
        p = pitra(_chart(y, 4, 10))
        assert p["present"] == bool(p["detail"])
