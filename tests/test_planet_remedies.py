import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from astro import reference as ref
from astro.chart_engine import BirthData, compute_chart
from astro.planet_remedies import weak_planet_remedies
from astro.strength_calc import planet_strength


def test_weak_planets_have_real_reason_and_remedy():
    seen = 0
    for y in range(1960, 2010, 4):
        c = compute_chart(BirthData(name="t", year=y, month=3, day=9, hour=8, minute=0,
                                    latitude=28.6, longitude=77.2, tz_offset=5.5))
        rows = weak_planet_remedies(c)
        assert len(rows) <= 4
        assert [r["sev"] for r in rows] == sorted((r["sev"] for r in rows), reverse=True)
        for r in rows:
            seen += 1
            st = planet_strength(c, r["planet"])
            weak = st.dignity in ("Debilitated", "Enemy's Sign") or (
                r["planet"] in ref.NATURAL_BENEFICS and c.planets[r["planet"]].house in ref.DUSTHANA)
            assert weak and r["mantra"] and r["charity"] and r["areas"]
    assert seen >= 1
