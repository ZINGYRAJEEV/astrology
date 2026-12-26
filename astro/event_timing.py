"""Event timing — "When will X happen?" for the most-asked life events.

For each event (marriage, career change, children, foreign travel, property,
education, wealth) the engine:

1. Decides which houses and natural significators (karakas) stand for it.
2. Scores every Mahadasha / Antardasha pair in the look-ahead window by how
   strongly *both* lords are linked to those houses (lordship, occupation,
   aspect, karaka) - the classical rule that the event needs the dasha lords
   to "promise" it.
3. Cross-checks with transits: Jupiter (and Saturn for career/property) must
   pass over or aspect the event houses. Only those months are reported as the
   likely window inside a supportive dasha.

Output is a ranked list of windows - a tendency, not a guarantee.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from . import reference as ref
from .chart_engine import Chart
from .dasha_calc import _pratyantardashas, compute_vimshottari
from .gochar import transit_positions

# houses: first = primary house. karakas: natural significators.
# transit: planets whose transit must support the window.
EVENTS: Dict[str, Dict] = {
    "Marriage": {
        "houses": [7, 2, 11], "karakas": ["Venus", "Jupiter"],
        "transit": ["Jupiter", "Saturn"], "bad": [6, 8, 12],
        "blurb": "Partnership and marriage",
    },
    "Career change / growth": {
        "houses": [10, 6, 11], "karakas": ["Sun", "Saturn"],
        "transit": ["Jupiter", "Saturn"], "bad": [8, 12],
        "blurb": "Job, promotion or a new direction",
    },
    "Children": {
        "houses": [5, 2, 9], "karakas": ["Jupiter"],
        "transit": ["Jupiter"], "bad": [6, 8, 12],
        "blurb": "Having a child",
    },
    "Foreign travel / settlement": {
        "houses": [12, 9, 3], "karakas": ["Rahu"],
        "transit": ["Jupiter", "Saturn"], "bad": [],
        "blurb": "Living or working abroad",
    },
    "Property / vehicle": {
        "houses": [4, 11, 2], "karakas": ["Mars", "Venus"],
        "transit": ["Jupiter", "Saturn"], "bad": [8, 12],
        "blurb": "Buying a home, land or vehicle",
    },
    "Education": {
        "houses": [4, 5, 9], "karakas": ["Mercury", "Jupiter"],
        "transit": ["Jupiter"], "bad": [8, 12],
        "blurb": "Higher studies, exams, degrees",
    },
    "Wealth gain": {
        "houses": [11, 2, 9], "karakas": ["Jupiter"],
        "transit": ["Jupiter", "Saturn"], "bad": [8, 12],
        "blurb": "A real rise in income or savings",
    },
}

# Special (extra) aspects counted from a planet's own house; all planets get 7.
_ASPECTS = {"Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10),
            "Rahu": (5, 7, 9), "Ketu": (5, 7, 9)}

_STEP_DAYS = 15
_MIN_DASHA_SCORE = 3.0


def _aspected_houses(planet: str, from_house: int) -> List[int]:
    return [((from_house - 1 + k - 1) % 12) + 1 for k in _ASPECTS.get(planet, (7,))]


def planet_link(chart: Chart, planet: str, spec: Dict) -> Dict:
    """How strongly one planet is tied to an event. Returns score + reasons."""
    houses: List[int] = spec["houses"]
    score = 0.0
    why: List[str] = []
    lords = {h: chart.house_lord(h) for h in range(1, 13)}
    for i, h in enumerate(houses):
        w = 3.0 if i == 0 else 1.5
        if lords[h] == planet:
            score += w
            why.append(f"rules house {h}")
        if planet in chart.planets and chart.planets[planet].house == h:
            score += w - 0.5
            why.append(f"sits in house {h}")
    if planet in chart.planets:
        ph = chart.planets[planet].house
        if houses[0] in _aspected_houses(planet, ph) and ph != houses[0]:
            score += 1.5
            why.append(f"aspects house {houses[0]}")
    if planet in spec["karakas"]:
        score += 2.0
        why.append("natural significator")
    # Dasha lord that also rules an obstructing house loses some force.
    pen = [h for h in spec["bad"] if lords.get(h) == planet and h not in houses]
    if pen and score:
        score -= 1.0 * len(pen)
        why.append("also rules house " + "/".join(str(h) for h in pen) + " (friction)")
    if planet in chart.planets and score:
        sign = chart.planets[planet].sign
        if planet in ref.DEBILITATION and ref.DEBILITATION[planet][0] == sign:
            score -= 1.0
            why.append("debilitated")
        elif planet in ref.EXALTATION and ref.EXALTATION[planet][0] == sign:
            score += 1.0
            why.append("exalted")
    return {"planet": planet, "score": max(score, 0.0), "why": why}


def _transit_support(chart: Chart, spec: Dict, pos: Dict[str, Dict]) -> List[str]:
    """Which transiting planets are on or aspecting the event's main houses."""
    hits: List[str] = []
    lagna = chart.lagna_sign_index
    targets = set(spec["houses"][:2])
    for name in spec["transit"]:
        th = (pos[name]["sign_index"] - lagna) % 12 + 1
        covered = {th, *_aspected_houses(name, th)}
        if covered & targets:
            hits.append(name)
    return hits


def _transit_windows(chart: Chart, spec: Dict, start: datetime, end: datetime,
                     cache: Dict[datetime, Dict]) -> List[Dict]:
    """Contiguous stretches inside [start, end] with transit support."""
    wins: List[Dict] = []
    cur: Optional[Dict] = None
    t = start
    while t < end:
        key = t.replace(hour=12, minute=0, second=0, microsecond=0)
        if key not in cache:
            cache[key] = transit_positions(key)
        hits = _transit_support(chart, spec, cache[key])
        if "Jupiter" in hits:  # Jupiter's blessing is the trigger; Saturn adds weight
            if cur is None:
                cur = {"start": t, "end": t, "by": set(hits), "both": 0}
            cur["end"] = t
            cur["by"] |= set(hits)
            cur["both"] += 1 if len(hits) >= 2 else 0
        elif cur is not None:
            wins.append(cur)
            cur = None
        t += timedelta(days=_STEP_DAYS)
    if cur is not None:
        wins.append(cur)
    return wins


def _narrow(antar, links: Dict[str, Dict], win: Optional[Dict], lo: datetime, hi: datetime):
    """Tighten a transit window to the best Pratyantar (sub-sub period) inside it.

    Returns (start, end, planet, reasons) or None when no sub-period is linked.
    """
    if not win:
        return None
    w_s, w_e = win["start"], win["end"] + timedelta(days=_STEP_DAYS)
    best = None
    for pr in _pratyantardashas(antar.lord, antar.start, antar.years):
        s, e = max(pr.start, w_s, lo), min(pr.end, w_e, hi)
        if s >= e:
            continue
        sc = links[pr.lord]["score"]
        if sc >= 2.0 and (best is None or sc > best[0]):
            best = (sc, s, e, pr.lord, links[pr.lord]["why"])
    return best[1:] if best else None


def _fmt(d: datetime) -> str:
    return d.strftime("%b %Y")


def build_event_timing(
    chart: Chart,
    when: Optional[datetime] = None,
    horizon_years: int = 10,
    events: Optional[List[str]] = None,
    top_n: int = 3,
) -> Dict:
    """Ranked likely windows for each requested event."""
    when = when or datetime.now()
    end_all = when + timedelta(days=365.25 * horizon_years)
    periods = compute_vimshottari(chart, antardashas=True)
    cache: Dict[datetime, Dict] = {}
    out_events: List[Dict] = []

    for name in events or list(EVENTS):
        spec = EVENTS[name]
        links = {p: planet_link(chart, p, spec) for p in ref.PLANETS}
        cands: List[Dict] = []
        for maha in periods:
            if maha.end < when or maha.start > end_all:
                continue
            for antar in maha.antardashas:
                if antar.end < when or antar.start > end_all:
                    continue
                m, a = links[maha.lord], links[antar.lord]
                dscore = m["score"] * 0.8 + a["score"] * 1.2
                if dscore < _MIN_DASHA_SCORE or a["score"] <= 0:
                    continue
                s, e = max(antar.start, when), min(antar.end, end_all)
                wins = _transit_windows(chart, spec, s, e, cache)
                best = max(wins, key=lambda w: (len(w["by"]), w["both"],
                                                (w["end"] - w["start"]).days),
                           default=None)
                score = dscore + (3.0 if best else 0.0) + (1.5 if best and len(best["by"]) > 1 else 0.0)
                nar = _narrow(antar, links, best, s, e)
                if nar:
                    score += 1.5
                cands.append({
                    "narrow_start": nar[0] if nar else None,
                    "narrow_end": nar[1] if nar else None,
                    "narrow_by": nar[2] if nar else "",
                    "narrow_why": nar[3] if nar else [],
                    "maha": maha.lord, "antar": antar.lord,
                    "dasha_start": s, "dasha_end": e,
                    "score": round(score, 1),
                    "dasha_score": round(dscore, 1),
                    "why_maha": m["why"], "why_antar": a["why"],
                    "window_start": best["start"] if best else None,
                    "window_end": (best["end"] + timedelta(days=_STEP_DAYS)) if best else None,
                    "transit_by": sorted(best["by"]) if best else [],
                })
        cands.sort(key=lambda c: -c["score"])
        top = cands[:top_n]
        top.sort(key=lambda c: c["dasha_start"])
        for c in top:
            c["label"] = _label(c["score"], bool(c["transit_by"]))
            c["period"] = f"{c['maha']} / {c['antar']}"
            c["dasha_text"] = f"{_fmt(c['dasha_start'])} – {_fmt(c['dasha_end'])}"
            c["narrow_text"] = (
                f"{c['narrow_start']:%d %b %Y} – {c['narrow_end']:%d %b %Y} ({c['narrow_by']} sub-period)"
                if c["narrow_start"] else "")
            c["window_text"] = (f"{_fmt(c['window_start'])} – {_fmt(c['window_end'])}"
                                if c["window_start"] else "No strong transit trigger in this period")
        out_events.append({
            "event": name, "blurb": spec["blurb"], "houses": spec["houses"],
            "windows": top, "summary": _summary(name, top, when),
        })
    return {"as_of": when, "horizon_years": horizon_years, "events": out_events}


def _label(score: float, transit: bool) -> str:
    if score >= 12 and transit:
        return "Strong"
    if score >= 8:
        return "Good"
    return "Possible"


def _summary(name: str, top: List[Dict], when: datetime) -> str:
    if not top:
        return (f"No clear dasha support for {name.lower()} in this look-ahead. "
                "That means no strong indication, not a denial; try a longer horizon.")
    best = max(top, key=lambda c: c["score"])
    when_txt = best["window_text"] if best["window_start"] else best["dasha_text"]
    return (f"Strongest indication: {when_txt} "
            f"({best['period']} period, {best['label'].lower()}).")


def event_timing_markdown(res: Dict) -> str:
    lines = ["# When will it happen? Event timing", ""]
    for ev in res["events"]:
        lines += [f"## {ev['event']} - {ev['blurb']}", ev["summary"], ""]
        for w in ev["windows"]:
            lines.append(f"- **{w['label']}** · {w['period']} ({w['dasha_text']}) · "
                         f"likely window: {w['window_text']}"
                         + (f" · sharpest: {w['narrow_text']}" if w["narrow_text"] else ""))
        lines.append("")
    lines.append("_These are tendencies from dasha and transit alignment, not guarantees._")
    return "\n".join(lines)
