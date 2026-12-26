"""Dosha detection with problem-specific remedies.

Detects the doshas people ask about most: Kaal Sarp, Pitra, Manglik (Kuja),
Guru Chandal, Shrapit and Grahan. Each finding states the exact chart fact
that triggered it, how strong it is, what it tends to affect, and traditional
remedies tied to that dosha (not a generic planet list).

A dosha is a tendency to be managed, never a verdict. Remedies are
traditional practices and charity; none requires spending money on gems.
"""

from __future__ import annotations

from typing import Dict, List

from . import reference as ref
from .chart_engine import Chart

_CLASSICAL = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
_MANGLIK_HOUSES = {1, 4, 7, 8, 12}

REMEDIES: Dict[str, List[str]] = {
    "Kaal Sarp": [
        "Chant 'Om Namah Shivaya' or the Maha Mrityunjaya mantra daily (11 or 108 times).",
        "Offer water or milk on a Shiva lingam on Mondays; observe Nag Panchami.",
        "Feed birds and ants; donate on Saturdays to the needy.",
    ],
    "Pitra": [
        "Offer water and sesame to the ancestors (Tarpan) on Amavasya and during Pitru Paksha.",
        "Feed the needy or a Brahmin in the ancestors' name; plant a peepal tree.",
        "Honour and look after elders; complete any pending family duties.",
    ],
    "Manglik": [
        "Chant 'Om Kraam Kreem Kraum Sah Bhaumaya Namah' on Tuesdays; Hanuman Chalisa.",
        "Donate red lentils or sweets on Tuesdays; keep anger and haste in check.",
        "Best handled by matching with another Manglik chart or a cancellation check.",
    ],
    "Guru Chandal": [
        "Respect teachers and elders; donate yellow items (turmeric, gram dal) on Thursdays.",
        "Chant 'Om Gram Greem Graum Sah Gurave Namah'; avoid shortcuts in ethics and advice.",
    ],
    "Shrapit": [
        "Chant 'Om Namah Shivaya' and serve the poor or disabled on Saturdays.",
        "Light a sesame-oil lamp under a peepal tree on Saturdays; clear old debts and promises.",
    ],
    "Grahan": [
        "Chant the mantra of the eclipsed luminary (Sun: Aditya Hridayam; Moon: Om Chandraya Namah).",
        "Donate on eclipse days and on the luminary's weekday (Sunday or Monday).",
    ],
}


def _conj(chart: Chart, a: str, b: str) -> bool:
    return chart.planets[a].sign_index == chart.planets[b].sign_index


def kaal_sarp(chart: Chart) -> Dict:
    r = chart.planets["Rahu"].longitude
    inside = []
    for p in _CLASSICAL:
        if ((chart.planets[p].longitude - r) % 360) < 180:
            inside.append(p)
    n = len(inside)
    if n == 7 or n == 0:
        return {"present": True, "strength": "Full",
                "detail": "All seven planets lie on one side of the Rahu-Ketu axis."}
    if n in (1, 6):
        odd = inside[0] if n == 1 else next(p for p in _CLASSICAL if p not in inside)
        return {"present": True, "strength": "Partial",
                "detail": f"Six planets lie on one side of the Rahu-Ketu axis; only {odd} is outside."}
    return {"present": False, "strength": "None", "detail": ""}


def pitra(chart: Chart) -> Dict:
    pl = chart.planets
    facts: List[str] = []
    for n in ("Rahu", "Ketu"):
        if _conj(chart, "Sun", n):
            facts.append(f"Sun is with {n} in {pl['Sun'].sign}")
    for n in ("Rahu", "Ketu", "Saturn"):
        if pl[n].house == 9:
            facts.append(f"{n} sits in the 9th house (house of ancestors and father)")
    lord9 = chart.house_lord(9)
    for n in ("Rahu", "Ketu", "Saturn"):
        if n != lord9 and _conj(chart, lord9, n):
            facts.append(f"9th lord {lord9} is with {n}")
    if not facts:
        return {"present": False, "strength": "None", "detail": ""}
    return {"present": True, "strength": "Strong" if len(facts) >= 2 else "Mild",
            "detail": "; ".join(facts) + "."}


def manglik(chart: Chart) -> Dict:
    m = chart.planets["Mars"]
    moon = chart.planets["Moon"]
    h_l = m.house
    h_m = (m.sign_index - moon.sign_index) % 12 + 1
    src = []
    if h_l in _MANGLIK_HOUSES:
        src.append(f"house {h_l} from Lagna")
    if h_m in _MANGLIK_HOUSES:
        src.append(f"house {h_m} from Moon")
    if not src:
        return {"present": False, "strength": "None", "detail": ""}
    reducers = []
    if m.sign in ("Aries", "Scorpio", "Capricorn"):
        reducers.append(f"Mars is strong in {m.sign}")
    if chart.planets["Jupiter"].house == h_l:
        reducers.append("Jupiter shares Mars's house")
    strength = "Full" if len(src) == 2 else "Partial"
    if reducers:
        strength = "Reduced"
    detail = f"Mars is in {', '.join(src)}."
    if reducers:
        detail += " Softening factors: " + "; ".join(reducers) + "."
    return {"present": True, "strength": strength, "detail": detail}


def _pair(chart: Chart, a: str, b: str, label: str) -> Dict:
    if _conj(chart, a, b):
        return {"present": True, "strength": "Full",
                "detail": f"{a} and {b} are together in {chart.planets[a].sign}."}
    return {"present": False, "strength": "None", "detail": ""}


def grahan(chart: Chart) -> Dict:
    hits = [f"{l} with {n}" for l in ("Sun", "Moon") for n in ("Rahu", "Ketu") if _conj(chart, l, n)]
    if not hits:
        return {"present": False, "strength": "None", "detail": ""}
    return {"present": True, "strength": "Full", "detail": "; ".join(hits) + "."}


_AFFECTS = {
    "Kaal Sarp": "Delays, sudden ups and downs; results come late but often big.",
    "Pitra": "Family-line burdens: obstacles in career, children or peace of mind.",
    "Manglik": "Intensity or friction in marriage; matters most when matching charts.",
    "Guru Chandal": "Confused judgement or unorthodox beliefs; watch advice and ethics.",
    "Shrapit": "Karmic delays and heavy responsibilities, often around debts and duty.",
    "Grahan": "Pressure on self-confidence (Sun) or emotional peace (Moon).",
}


def detect_doshas(chart: Chart) -> Dict:
    """All six checks. Returns {'doshas': [...present...], 'clear': [names]}."""
    checks = {
        "Kaal Sarp": kaal_sarp(chart),
        "Pitra": pitra(chart),
        "Manglik": manglik(chart),
        "Guru Chandal": _pair(chart, "Jupiter", "Rahu", "Guru Chandal"),
        "Shrapit": _pair(chart, "Saturn", "Rahu", "Shrapit"),
        "Grahan": grahan(chart),
    }
    found, clear = [], []
    for name, r in checks.items():
        if r["present"]:
            found.append({"name": name, **r, "affects": _AFFECTS[name],
                          "remedies": REMEDIES[name]})
        else:
            clear.append(name)
    return {"doshas": found, "clear": clear}


def doshas_markdown(res: Dict) -> str:
    lines = ["# Doshas and remedies", ""]
    for d in res["doshas"]:
        lines += [f"## {d['name']} dosha - {d['strength']}", d["detail"],
                  f"**Tends to affect:** {d['affects']}", "**Remedies:**"]
        lines += [f"- {r}" for r in d["remedies"]]
        lines.append("")
    if res["clear"]:
        lines.append("**Not found:** " + ", ".join(res["clear"]))
    lines.append("\n_A dosha is a tendency to manage, not a fixed fate._")
    return "\n".join(lines)
