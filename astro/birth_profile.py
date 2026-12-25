"""Structured birth profile for the report (shared by the page and the download).

Returns plain data, no Streamlit, so it is easy to test and to export.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

Row = Tuple[str, str, str]  # (item, value, what it means)


def takeaways(pred: Dict) -> List[str]:
    groups = pred.get("groups", {})
    name = lambda lp: lp.get("friendly_name") or lp.get("area", "")
    strong = [name(lp) for lp in groups.get("working_well", [])]
    effort = [name(lp) for lp in groups.get("needs_effort", [])]
    cur = (pred.get("chart_explain") or {}).get("current_chapter") or {}
    out: List[str] = []
    if strong:
        out.append(f"**Working well:** {', '.join(strong)}")
    if effort:
        out.append(f"**Needs patience and effort:** {', '.join(effort)}")
    if cur.get("maha"):
        line = f"**Current chapter:** {cur['maha']} / {cur.get('antar', '')}"
        if cur.get("antar_until"):
            line += f" until {cur['antar_until']}"
        if cur.get("sade_sati_active") and cur.get("sade_sati"):
            line += f" \u00b7 Sade Sati: {cur['sade_sati']}"
        out.append(line)
    return out


def _split_trait(text: str):
    """'Aquarius (x) (Dhanishta, pada 3) \u2014 independent, ...' -> ('Aquarius (x)', 'independent, ...')."""
    import re
    if not text:
        return None, ""
    head, _, trait = str(text).partition(" \u2014 ")
    head = re.sub(r"\s*\([A-Za-z ]+, pada \d\)", "", head).strip()
    return head, trait.strip()


def profile_sections(pred: Dict) -> List[Tuple[str, List[Row]]]:
    """Four titled groups of rows; rows with no value are dropped."""
    b = pred.get("birth", {})
    pb = pred.get("panchang_at_birth", {})
    ce = pred.get("chart_explain") or {}
    ident = ce.get("identity", {})
    cur = ce.get("current_chapter", {})
    rk = pred.get("rishikesh") or {}
    nav = rk.get("navaratna") or {}

    asc, asc_trait = _split_trait(ident.get("ascendant"))
    moon, moon_trait = _split_trait(ident.get("moon"))
    star = None
    if pb.get("nakshatra"):
        star = f"{pb['nakshatra']} \u00b7 pada {pb.get('nakshatra_pada')} \u00b7 lord {pb.get('nakshatra_lord')}"
    quality = f"{nav['percent']:.0f}% \u2014 {nav.get('verdict')}" if nav.get("percent") is not None else None

    sections = [
        ("1. Birth details", [
            ("Name", pred.get("name"), "The chart is calculated for this person"),
            ("Date", b.get("date"), "Day-month-year of birth"),
            ("Time", b.get("time"), "Local clock time; the rising sign changes about every 2 hours"),
            ("Place", b.get("place"), "Sets the sky's view and the time zone"),
            ("Weekday", pb.get("vaara"), "The day's ruling planet colours your daily rhythm"),
            ("Sunrise that day", rk.get("sunrise_at_birth"), "The Vedic day starts at sunrise"),
        ]),
        ("2. Core signs", [
            ("Ascendant (Lagna)", asc, "Rising sign: how you come across. " + (asc_trait.capitalize() + "." if asc_trait else "")),
            ("Moon sign (Rashi)", moon, "Inner emotional nature. " + (moon_trait.capitalize() + "." if moon_trait else "")),
            ("Birth star (Nakshatra)", star, "The Moon's lunar mansion; sets your dasha sequence"),
            ("Chart ruler", ident.get("chart_ruler"), "Lord of the Ascendant; the chart's key planet"),
        ]),
        ("3. Panchang at birth", [
            ("Tithi (lunar day)", pb.get("tithi"), "The Moon's phase when you were born"),
            ("Yoga", pb.get("yoga"), "Sun\u2013Moon combination; shapes vitality and character"),
            ("Karana", pb.get("karana"), "Half of a tithi; hints at how you act on things"),
            ("Hindu month", pb.get("hindu_month"), "Lunar month of birth"),
            ("Birth quality", quality, "Overall Panchang score; 70% and above is strong"),
        ]),
        ("4. Current period", [
            ("Mahadasha", cur.get("maha"), cur.get("maha_theme") or "The major life chapter"),
            ("Antardasha",
             f"{cur['antar']} (until {cur.get('antar_until')})" if cur.get("antar") else None,
             cur.get("antar_theme") or "The sub-chapter inside the major one"),
            ("Sade Sati",
             (cur.get("sade_sati") if cur.get("sade_sati_active") else "Not active now") if cur else None,
             "Saturn's 7\u00bd-year transit around your Moon sign; a time of testing and maturity"),
        ]),
    ]
    return [(t, [r for r in rows if r[1]]) for t, rows in sections]


def _cell(text) -> str:
    return str(text).replace("|", "/").replace("**", "").replace("\n", " ").strip()


def profile_markdown_table(rows: List[Row]) -> str:
    lines = ["| Item | Detail | What it means |", "|---|---|---|"]
    lines += [f"| {_cell(i)} | **{_cell(v)}** | {_cell(h)} |" for i, v, h in rows]
    return "\n".join(lines)
