"""Problem-specific remedies for weak planets.

Instead of a generic planet list, each finding says *which* planet is weak,
*why* (dignity or house), *which life area* it touches in this chart (the
houses it rules and sits in), and gives the mantra and charity for it.
Gemstones are deliberately left out: practices first, no spending needed.
"""

from __future__ import annotations

from typing import Dict, List

from . import reference as ref
from .chart_engine import Chart
from .strength_calc import planet_strength

_SEVERITY = {"Debilitated": 3, "Enemy's Sign": 2}


def weak_planet_remedies(chart: Chart, limit: int = 4) -> List[Dict]:
    rows: List[Dict] = []
    for name in ref.PLANETS:
        if name in ("Rahu", "Ketu"):
            continue
        st = planet_strength(chart, name)
        p = chart.planets[name]
        reasons: List[str] = []
        sev = _SEVERITY.get(st.dignity, 0)
        if st.dignity in _SEVERITY:
            reasons.append(f"in an enemy sign ({p.sign})" if st.dignity == "Enemy's Sign"
                           else f"debilitated in {p.sign}")
        if name in ref.NATURAL_BENEFICS and p.house in ref.DUSTHANA:
            sev += 1
            reasons.append(f"placed in the {ref.ordinal(p.house)} house of difficulty")
        if not reasons:
            continue
        ruled = [h for h in range(1, 13) if chart.house_lord(h) == name]
        areas = sorted({ref.HOUSE_THEME[h] for h in ruled + [p.house]})
        softened = "Neecha Bhanga" in st.notes or (
            st.dignity == "Debilitated" and "strong in Navamsha" in st.notes)
        if softened:
            sev -= 1
        rem = ref.REMEDIES.get(name, {})
        rows.append({
            "planet": name, "sev": sev, "house": p.house, "ruled": ruled,
            "issue": f"{name} is {' and '.join(reasons)}, in house {p.house}",
            "areas": areas,
            "note": "Navamsha shows hidden resilience, so effects are softer." if softened else "",
            "mantra": rem.get("mantra", ""), "charity": rem.get("charity", ""),
        })
    rows.sort(key=lambda r: -r["sev"])
    return rows[:limit]
