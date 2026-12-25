"""One-page "Life Journey" visual summary.

Everything here is *derived from the finished prediction dict* (the same
verdicts, scores and timing the rest of the report uses), so the summary can
never contradict the detailed sections. Rendering is plain HTML/CSS (no images,
no scripts) so it works inside Streamlit and as a standalone downloadable page.

Public API
    build_journey(pred)            -> dict of display-ready data
    journey_html(j, panels, cols)  -> HTML fragment
    standalone_html(j)             -> full light-theme page (download / print)
    render_journey(pred, panels)   -> draws it in Streamlit
"""

from __future__ import annotations

from datetime import datetime
from html import escape as _e
from typing import Dict, Iterable, List, Optional

from . import reference as ref

ALL_PANELS = (1, 2, 3, 4, 5, 6, 7, 8)

# --------------------------------------------------------------------------
# Wording (short, non-fatalistic). Keyed by area then verdict so the text
# always agrees with the verdict shown next to it.
# --------------------------------------------------------------------------
AREA_ICON = {
    "Personality & nature": "🧑", "Wealth & income": "💰", "Career & status": "💼",
    "Marriage & love": "❤️", "Health & vitality": "🌿", "Spiritual path": "🪷",
}
AREA_SHORT = {
    "Personality & nature": "Personality & Nature", "Wealth & income": "Wealth & Income",
    "Career & status": "Career & Status", "Marriage & love": "Marriage & Love",
    "Health & vitality": "Health & Vitality", "Spiritual path": "Spirituality",
}
AREA_COPY = {
    "Personality & nature": {
        "Supported": ("Confident and well-rounded", "Overconfidence or impatience", "Lead with your strengths and stay open to feedback"),
        "Mixed": ("Balanced, with moods that shift", "Overthinking and mood swings", "Keep a steady routine and stay grounded"),
        "Challenged": ("Self-belief needs building", "Self-doubt and inconsistency", "Build small habits that grow confidence"),
    },
    "Wealth & income": {
        "Supported": ("Income pathways look steady", "Overspending when things go well", "Save a fixed share and plan for the long term"),
        "Mixed": ("Money flows, but unevenly", "Impulsive spending", "Budget, build savings and avoid risky bets"),
        "Challenged": ("Money needs careful handling", "Unplanned expenses and delays", "Track spending and build a safety reserve"),
    },
    "Career & status": {
        "Supported": ("Strong foundation and recognition", "Complacency and office politics", "Build skills and grow your professional network"),
        "Mixed": ("Steady progress with some pressure", "Competition and role uncertainty", "Keep learning; avoid sudden job changes"),
        "Challenged": ("Progress needs extra effort", "Pressure, delays and role changes", "Focus on skills and patient, steady work"),
    },
    "Marriage & love": {
        "Supported": ("Relationships tend to flow well", "Taking harmony for granted", "Make time for honest conversations"),
        "Mixed": ("Good bonds that need attention", "Miscommunication and mixed signals", "Communicate openly and keep a balance"),
        "Challenged": ("Relationships need patience", "Misunderstandings and distance", "Slow down, listen first, keep expectations realistic"),
    },
    "Health & vitality": {
        "Supported": ("Good natural vitality", "Ignoring routine because you feel fine", "Keep sleep, meals and movement regular"),
        "Mixed": ("Fair health that follows your routine", "Stress, inflammation and tiredness", "Regular sleep, balanced meals and exercise"),
        "Challenged": ("Health needs steady care", "Fatigue and stress-related issues", "Prioritise sleep, rest and regular check-ups"),
    },
    "Spiritual path": {
        "Supported": ("A natural inner pull", "Rigid beliefs or spiritual pride", "Make time for reflection and study"),
        "Mixed": ("Interest comes in waves", "Inconsistent practice", "Start with a small daily practice"),
        "Challenged": ("Needs conscious effort", "Restlessness and doubt", "Meditate or reflect for a few minutes daily"),
    },
}
FOCUS_LINE = {
    "Personality & nature": ("Inner balance", "Build habits that strengthen confidence and calm"),
    "Wealth & income": ("Money", "Follow a budget, build savings and assess risks before investing"),
    "Career & status": ("Career", "Invest in skills and professional relationships"),
    "Marriage & love": ("Relationships", "Make time for honest conversations and listening"),
    "Health & vitality": ("Health", "Maintain regular sleep, balanced meals and movement"),
    "Spiritual path": ("Reflection", "Make time for prayer, meditation or quiet reflection"),
}
PLANET_ROLE = {
    "Sun": "Confidence, authority", "Moon": "Emotions, adaptability", "Mars": "Drive, courage",
    "Mercury": "Analysis, communication", "Jupiter": "Wisdom, learning", "Venus": "Relationships, comfort",
    "Saturn": "Discipline, patience", "Rahu": "Ambition, unconventional paths", "Ketu": "Detachment, inner wisdom",
}
PLANET_ICON = {"Sun": "☀️", "Moon": "🌙", "Mars": "🔥", "Mercury": "🧠", "Jupiter": "📚",
               "Venus": "💞", "Saturn": "⏳", "Rahu": "🌀", "Ketu": "🕊️"}
DIGNITY_PLAIN = {
    "Exalted": "Very strong", "Own Sign": "Strong (own sign)", "Moolatrikona": "Strong",
    "Friend's Sign": "Supported", "Neutral's Sign": "Neutral", "Neutral": "Neutral",
    "Enemy's Sign": "Under strain", "Debilitated": "Weak",
}
DIGNITY_TONE = {"Exalted": "good", "Own Sign": "good", "Moolatrikona": "good",
                "Friend's Sign": "good", "Enemy's Sign": "warn", "Debilitated": "bad"}
PHASE_COPY = {
    "Open": ("Open", "Set priorities and build a stable foundation"),
    "Peak": ("Peak", "Manage competing demands and protect rest and relationships"),
    "Settle": ("Settle", "Focus on stabilisation, learning and skill development"),
}
TIMING_AREA_LABEL = {"Career": "Career", "Wealth": "Wealth", "Family": "Relationships",
                     "Health": "Health", "Spiritual": "Spirituality"}
VERDICT_TONE = {"Supported": "good", "Mixed": "warn", "Challenged": "bad"}
VERDICT_RANK = {"Challenged": 0, "Mixed": 1, "Supported": 2}


def _d(iso: str) -> str:
    try:
        x = datetime.fromisoformat(iso)
        return f"{x.day} {x:%b %Y}"
    except Exception:
        return iso or ""


def _first_sentence(text: str, limit: int = 90) -> str:
    text = (text or "").strip()
    cut = text.split(". ")[0].rstrip(".")
    return cut if len(cut) <= limit else cut[: limit - 1].rstrip() + "…"


def _join(items: List[str]) -> str:
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------
def build_journey(pred: Dict) -> Dict:
    """Collect display-ready data for every panel from a finished prediction."""
    birth = pred.get("birth", {})
    pan = pred.get("panchang_at_birth", {})
    nav = pred.get("rishikesh", {}).get("navaratna", {})
    ts = pred.get("timing_summary", {}) or {}
    cur = ts.get("current") or {}
    ex = pred.get("chart_explain", {}) or {}
    chapters_ex = ex.get("timing_chapters") or []
    chapters_ts = ts.get("chapters") or []

    areas = []
    for lp in pred.get("life_predictions", []):
        area = lp["area"]
        areas.append({"area": area, "label": AREA_SHORT.get(area, area), "icon": AREA_ICON.get(area, "•"),
                      "verdict": lp["verdict"], "score": lp["score"],
                      "copy": AREA_COPY.get(area, {}).get(lp["verdict"], ("", "", ""))})

    # Current chapter
    cur_ch = chapters_ex[0] if chapters_ex else None
    cur_ts = chapters_ts[0] if chapters_ts else None
    takeaways = (cur_ch or {}).get("takeaways", {})
    good = [TIMING_AREA_LABEL[a].lower() for a, t in takeaways.items() if t.startswith("Favourable")]
    bad = [TIMING_AREA_LABEL[a].lower() for a, t in takeaways.items() if t.startswith("Challenged")]
    if good and bad:
        message = f"Focus on {_join(good)}; take extra care with {_join(bad)}. Avoid making major decisions impulsively."
    elif good:
        message = f"A supportive stretch for {_join(good)}. Use it steadily rather than rushing."
    elif bad:
        message = f"Go gently with {_join(bad)}, keep routines steady and avoid major decisions made in haste."
    else:
        message = "A balanced stretch. Steady effort and patience will serve you best."

    phases = []
    for ph in (cur_ch or {}).get("phases", []):
        key = ph["name"].split("—")[-1].strip()
        title, text = PHASE_COPY.get(key, (key, ph.get("theme", "")))
        phases.append({"n": len(phases) + 1, "title": title, "dates": ph.get("dates", ""), "text": text})

    # Next chapters
    nxt = []
    for i, ch in enumerate(chapters_ex[1:4]):
        tk = ch.get("takeaways", {})
        lean = [TIMING_AREA_LABEL[a] for a, t in tk.items() if t.startswith("Favourable")]
        care = [TIMING_AREA_LABEL[a] for a, t in tk.items() if t.startswith("Challenged")]
        themes = [t.strip().capitalize() for t in (ch.get("intro", "") and
                  _antar_themes(ch)) if t.strip()][:4]
        focus = []
        if lean:
            focus.append("Lean into " + _join([x.lower() for x in lean]))
        if care:
            focus.append("go gently with " + _join([x.lower() for x in care]))
        nxt.append({"letter": "ABC"[i], "label": ch["label"].replace(" / ", " + "),
                    "until": ch["dates"].split("–")[-1].strip() if ch.get("dates") else "",
                    "themes": themes, "focus": "; ".join(focus).capitalize() + "." if focus else "Steady, balanced effort."})

    # Year map
    years = []
    for y in (ts.get("years") or [])[:6]:
        sc = y.get("scores", {})
        ranked = sorted(sc.items(), key=lambda kv: kv[1]["score"], reverse=True)
        good_y = [TIMING_AREA_LABEL.get(a, a) for a, s in ranked if s["tone"] == "good"][:3]
        bad_y = [TIMING_AREA_LABEL.get(a, a) for a, s in sc.items() if s["tone"] == "bad"][:3]
        if not good_y:
            good_y = [TIMING_AREA_LABEL.get(a, a) for a, _ in ranked[:2]]
        if not bad_y:
            bad_y = [TIMING_AREA_LABEL.get(a, a) for a, _ in ranked[-1:]]
        years.append({"year": y["year"], "tag": y.get("tag", ""), "focus": good_y, "mind": bad_y})

    # Planets
    planets = []
    for pl in (pred.get("nature_profile") or {}).get("placements", []):
        name = pl["planet"]
        planets.append({
            "planet": name, "label": pl["label"], "icon": PLANET_ICON.get(name, "•"),
            "role": PLANET_ROLE.get(name, ""), "house": pl["house"], "sign": pl["sign_label"],
            "dignity": pl["dignity"], "dignity_plain": DIGNITY_PLAIN.get(pl["dignity"], pl["dignity"]),
            "tone": DIGNITY_TONE.get(pl["dignity"], "neutral"),
            "strength": _first_sentence(pl.get("behaviour_strengths", ""), 60),
            "watch": _first_sentence(pl.get("behaviour_cautions", ""), 60),
        })

    # Strengths & challenges (area verdicts + planet dignity)
    strengths = [f"{a['label']} — {a['copy'][0].lower()}" for a in areas if a["verdict"] == "Supported"]
    challenges = [f"{a['label']} — {a['copy'][1].lower()}" for a in areas if a["verdict"] != "Supported"]
    for p in planets:
        if p["tone"] == "good" and p["dignity"] in ("Exalted", "Own Sign", "Moolatrikona") and p["strength"]:
            strengths.append(f"{p['planet']} is {p['dignity_plain'].lower()} — {p['strength'].lower().rstrip('.')}")
        if p["tone"] == "bad" and p["watch"]:
            challenges.append(f"{p['planet']} is weak — {p['watch'].lower().rstrip('.')}")

    # Five things to focus on now
    order = sorted(areas, key=lambda a: (VERDICT_RANK[a["verdict"]], a["score"]))
    # keep Career/Money/Relationships/Health near the top when tied on verdict
    focus5 = []
    for a in order:
        title, line = FOCUS_LINE.get(a["area"], (a["label"], a["copy"][2]))
        focus5.append({"title": title, "line": line, "icon": a["icon"], "verdict": a["verdict"]})
    focus5 = focus5[:5]

    return {
        "name": pred.get("name") or birth.get("name") or "Your",
        "quality": int(round(nav.get("percent", 0) or 0)), "quality_verdict": nav.get("verdict", ""),
        "birth": {"date": birth.get("date", ""), "time": birth.get("time", ""), "place": birth.get("place", "")},
        "lagna": ref.sign_label(birth.get("lagna", "")) if birth.get("lagna") else "",
        "moon": ref.sign_label(pred.get("moon_sign", "")) if pred.get("moon_sign") else "",
        "nakshatra": f"{pan.get('nakshatra', '')} pada {pan.get('nakshatra_pada', '')}".strip(),
        "maha": ref.planet_label(cur["maha"]) if cur.get("maha") else "—",
        "antar": ref.planet_label(cur["antar"]) if cur.get("antar") else "—",
        "maha_theme": cur.get("maha_theme", ""), "antar_theme": cur.get("antar_theme", ""),
        "period": (f"{_d(cur_ch_start(cur_ts))} – {_d(cur_ch_end(cur_ts))}" if cur_ts else ""),
        "sade_sati": cur.get("sade_sati", ""),
        "summary": (pred.get("summary", "") or "").replace("**", ""),
        "areas": areas, "message": message, "phases": phases, "next": nxt, "years": years,
        "planets": planets, "strengths": strengths[:5], "challenges": challenges[:5], "focus5": focus5,
        "intro": _intro(areas),
    }


def cur_ch_start(ch: Dict) -> str:
    return ch.get("full_start") or ch.get("start") or ""


def cur_ch_end(ch: Dict) -> str:
    return ch.get("full_end") or ch.get("end") or ""


def _antar_themes(ch: Dict) -> List[str]:
    from .chart_explain import DASHA_THEME
    return DASHA_THEME.get(ch.get("antar", ""), "").split(",")


def _intro(areas: List[Dict]) -> str:
    sup = sum(1 for a in areas if a["verdict"] == "Supported")
    chal = sum(1 for a in areas if a["verdict"] == "Challenged")
    if sup > chal:
        return "Your journey is about building on real strengths, with steady effort where the chart asks for it."
    if chal > sup:
        return "Your journey is about patience and steady growth — small, consistent steps pay off most."
    return "Your journey is about building stability, creating opportunities and growing step by step with patience."


# --------------------------------------------------------------------------
# HTML
# --------------------------------------------------------------------------
def _pill(text: str, tone: str) -> str:
    return f'<span class="jy-pill jy-{tone}">{_e(text)}</span>'


def _panel(n: int, title: str, sub: str, body: str, cls: str = "") -> str:
    return (f'<section class="jy-panel {cls}"><div class="jy-ph"><span class="jy-num">{n}</span>'
            f'<div><h3>{_e(title)}</h3>{f"<p>{_e(sub)}</p>" if sub else ""}</div></div>{body}</section>')


def _p1(j: Dict) -> str:
    b = j["birth"]
    chips = (
        f'<div class="jy-grid3"><div class="jy-chip"><small>Birth snapshot</small><b>{_e(b["date"])} · {_e(b["time"])}</b>'
        f'<span>{_e(b["place"])}</span></div>'
        f'<div class="jy-chip"><small>Ascendant</small><b>{_e(j["lagna"])}</b></div>'
        f'<div class="jy-chip"><small>Moon sign</small><b>{_e(j["moon"])}</b><span>{_e(j["nakshatra"])}</span></div></div>'
        f'<div class="jy-grid2"><div class="jy-chip jy-t-bad"><small>Current major period</small><b>{_e(j["maha"])}</b></div>'
        f'<div class="jy-chip jy-t-blue"><small>Current sub-period</small><b>{_e(j["antar"])}</b></div></div>'
        f'<div class="jy-note">{_e(j["summary"])}</div>'
    )
    cards = "".join(
        f'<div class="jy-area jy-t-{VERDICT_TONE[a["verdict"]]}"><span class="jy-ai">{a["icon"]}</span>'
        f'<div><b>{_e(a["label"])}</b><div class="jy-score">{a["score"]}<small>/100</small> '
        f'{_pill(a["verdict"], VERDICT_TONE[a["verdict"]])}</div></div></div>' for a in j["areas"])
    legend = ('<div class="jy-legend">' + _pill("Supported", "good") + " tends to work in your favour · "
              + _pill("Mixed", "warn") + " choices and timing matter · "
              + _pill("Challenged", "bad") + " needs patience and effort</div>")
    return _panel(1, "Your Life at a Glance", "", chips + '<h4>Six key life areas <small>(scores &amp; verdicts)</small></h4>'
                  f'<div class="jy-grid2">{cards}</div>{legend}')


def _p2(j: Dict) -> str:
    tiles = "".join(
        f'<div class="jy-tile jy-t-{VERDICT_TONE[a["verdict"]]}"><div class="jy-th"><span>{a["icon"]}</span>'
        f'<b>{_e(a["label"])}</b></div><p class="jy-status">{_e(a["copy"][0])}</p>'
        f'<p><em>Watch:</em> {_e(a["copy"][1])}</p><p><em>Action:</em> {_e(a["copy"][2])}</p></div>' for a in j["areas"])
    return _panel(2, "Your Life Compass", "Six directions: what's working, what to watch, and one action.",
                  f'<div class="jy-grid2">{tiles}</div>'
                  '<div class="jy-note">Remember: your life is a balance of strengths and challenges. '
                  'Small, steady actions create big changes.</div>')


def _p3(j: Dict) -> str:
    cards = "".join(
        f'<div class="jy-planet"><div class="jy-th"><span>{p["icon"]}</span><b>{_e(p["label"])}</b></div>'
        f'<p class="jy-role">{_e(p["role"])}</p>'
        f'<p class="jy-meta">House {p["house"]} · {_e(p["sign"])}</p>'
        f'<p>{_pill(p["dignity_plain"], p["tone"])}</p>'
        + (f'<p class="jy-s"><em>Strength:</em> {_e(p["strength"])}</p>' if p["strength"] else "")
        + (f'<p><em>Watch-out:</em> {_e(p["watch"])}</p>' if p["watch"] else "") + '</div>'
        for p in j["planets"])
    return _panel(3, "Meet Your Planetary Team", "Nine planets. Nine roles. One unique you.",
                  f'<div class="jy-planets">{cards}</div>', "jy-wide")


def _p4(j: Dict) -> str:
    phases = "".join(
        f'<div class="jy-phase"><span class="jy-pn">{p["n"]}</span><b>{_e(p["title"])}</b>'
        f'<small>{_e(p["dates"])}</small><p>{_e(p["text"])}</p></div>' for p in j["phases"])
    body = (
        f'<div class="jy-chip"><small>Period (detailed)</small><b>{_e(j["period"])}</b></div>'
        f'<div class="jy-grid2"><div class="jy-tile jy-t-bad"><b>{_e(j["maha"])}</b><p>{_e(j["maha_theme"].capitalize())}</p></div>'
        f'<div class="jy-tile jy-t-blue"><b>{_e(j["antar"])}</b><p>{_e(j["antar_theme"].capitalize())}</p></div></div>'
        '<p class="jy-gloss"><b>Mahadasha</b> = longer planetary period · <b>Antardasha</b> = shorter sub-period</p>'
        f'<div class="jy-note"><b>Your key message:</b> {_e(j["message"])}</div>'
        + (f'<h4>Three stages of this chapter</h4><div class="jy-grid3">{phases}</div>' if phases else ""))
    return _panel(4, "Your Current Life Chapter", f'{j["maha"]} Mahadasha + {j["antar"]} Antardasha', body)


def _p5(j: Dict) -> str:
    cards = "".join(
        f'<div class="jy-chapter"><div class="jy-ch-h"><span class="jy-letter">{c["letter"]}</span>'
        f'<div><b>{_e(c["label"])}</b><small>Ends {_e(c["until"])}</small></div></div>'
        + ('<p><em>Themes:</em></p><ul>' + "".join(f"<li>{_e(t)}</li>" for t in c["themes"]) + '</ul>' if c["themes"] else "")
        + f'<p><em>Focus:</em> {_e(c["focus"])}</p></div>' for c in j["next"])
    return _panel(5, "Your Next Chapters", "Three periods. Different themes. Same you.",
                  f'<div class="jy-auto">{cards}</div>'
                  '<div class="jy-note">These are traditional astrological interpretations, not guaranteed future events.</div>')


def _p6(j: Dict) -> str:
    rows = "".join(
        f'<tr><th>{y["year"]}</th><td>{"<br>".join("✔ " + _e(x) for x in y["focus"])}</td>'
        f'<td>{"<br>".join("• " + _e(x) for x in y["mind"])}</td></tr>' for y in j["years"])
    return _panel(6, "Your Year-by-Year Map", "Where to focus. Where to be mindful.",
                  '<table class="jy-table"><thead><tr><th>Year</th><th>Where to focus</th><th>Where to be mindful</th></tr></thead>'
                  f'<tbody>{rows}</tbody></table><div class="jy-note">The report describes broad themes, not certain events.</div>')


def _p7(j: Dict) -> str:
    s = "".join(f'<li>✔ {_e(x)}</li>' for x in j["strengths"]) or "<li>Steady, balanced profile.</li>"
    c = "".join(f'<li>⚠ {_e(x)}</li>' for x in j["challenges"]) or "<li>No major cautions stand out.</li>"
    return _panel(7, "Your Strengths and Challenges", "",
                  f'<div class="jy-grid2"><div class="jy-tile jy-t-good"><b>Your strengths</b><ul>{s}</ul></div>'
                  f'<div class="jy-tile jy-t-bad"><b>Areas requiring attention</b><ul>{c}</ul></div></div>'
                  '<div class="jy-note">Your strengths create opportunities. Your attention areas, with small steps, turn challenges into progress.</div>')


def _p8(j: Dict) -> str:
    items = "".join(
        f'<div class="jy-focus jy-t-{VERDICT_TONE[f["verdict"]]}"><span class="jy-fn">{i}</span><span class="jy-ai">{f["icon"]}</span>'
        f'<div><b>{_e(f["title"])}</b><p>{_e(f["line"])}</p></div></div>' for i, f in enumerate(j["focus5"], 1))
    return _panel(8, "Five Things to Focus on Now", "Simple steps. Real progress.", f'<div class="jy-auto jy-f">{items}</div>' +
                  '<div class="jy-note">Use your strengths, approach challenges with patience and make thoughtful choices. '
                  'Astrology can offer a traditional framework for reflection, but your future is not fixed by a chart.</div>', "jy-wide")


_PANEL_FN = {1: _p1, 2: _p2, 3: _p3, 4: _p4, 5: _p5, 6: _p6, 7: _p7, 8: _p8}


def _header(j: Dict) -> str:
    q = j["quality"]
    return (
        '<header class="jy-head"><div><h2>' f'{_e(j["name"])} — Your Life Journey</h2>'
        '<p>A snapshot of your birth chart and overall life picture</p></div>'
        f'<div class="jy-q"><div class="jy-donut" style="--p:{q}"><b>{q}%</b></div>'
        f'<div><small>Birth-chart quality</small><b>{_e(j["quality_verdict"])}</b></div></div>'
        f'<div class="jy-hchip"><small>Ascendant</small><b>{_e(j["lagna"])}</b></div>'
        f'<div class="jy-hchip"><small>Moon sign</small><b>{_e(j["moon"])}</b></div>'
        f'<div class="jy-hchip"><small>Current major period</small><b>{_e(j["maha"])}</b></div>'
        f'<div class="jy-hchip"><small>Current sub-period</small><b>{_e(j["antar"])}</b></div>'
        f'<div class="jy-intro">{_e(j["intro"])}</div></header>')


def journey_html(j: Dict, panels: Iterable[int] = ALL_PANELS, cols: int = 2, header: bool = True) -> str:
    body = "".join(_PANEL_FN[n](j) for n in panels if n in _PANEL_FN)
    return f'<div class="jy jy-c{cols}">{_header(j) if header else ""}<div class="jy-board">{body}</div></div>'


# --------------------------------------------------------------------------
# CSS (dark for the app, light for the downloadable page)
# --------------------------------------------------------------------------
_CSS_BASE = """
.jy{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:var(--ink);line-height:1.45}
.jy *{box-sizing:border-box}
.jy h2{margin:0;font-size:1.55rem;color:var(--ink)} .jy h3{margin:0;font-size:1.15rem;color:var(--head)}
.jy h4{margin:14px 0 8px;font-size:.95rem;color:var(--ink)} .jy h4 small{color:var(--muted);font-weight:400}
.jy p{margin:3px 0;font-size:.84rem} .jy ul{margin:4px 0 0 0;padding-left:0;list-style:none;font-size:.84rem}.jy ul li{margin:3px 0}.jy-chapter ul li:before{content:'• '}
.jy small{color:var(--muted)} .jy em{color:var(--muted);font-style:normal;font-weight:600}
.jy-head{display:flex;flex-wrap:wrap;gap:12px;align-items:center;background:var(--card);border:1px solid var(--border);
 border-radius:16px;padding:16px 18px;margin-bottom:14px}
.jy-head>div:first-child{flex:1 1 100%}.jy-c4 .jy-head>div:first-child{flex:1 1 260px} .jy-head p{color:var(--muted)}
.jy-q{display:flex;gap:10px;align-items:center}
.jy-q small,.jy-hchip small{display:block;font-size:.72rem} .jy-q b,.jy-hchip b{font-size:.95rem}
.jy-donut{width:62px;height:62px;border-radius:50%;display:grid;place-items:center;
 background:conic-gradient(var(--accent) calc(var(--p)*1%),var(--track) 0)}
.jy-donut b{width:46px;height:46px;border-radius:50%;background:var(--card);display:grid;place-items:center;font-size:.95rem}
.jy-hchip{padding:6px 12px;border-left:2px solid var(--border)}
.jy-intro{flex:1 1 100%;color:var(--muted);font-size:.9rem;border-top:1px dashed var(--border);padding-top:8px}
.jy-board{display:grid;gap:14px}
.jy-c2 .jy-board{grid-template-columns:repeat(2,minmax(0,1fr))} .jy-c4 .jy-board{grid-template-columns:repeat(4,minmax(0,1fr))}
.jy-c1 .jy-board{grid-template-columns:1fr}
.jy-wide{grid-column:1/-1}.jy-c4 .jy-wide{grid-column:auto}
.jy-f{grid-template-columns:repeat(auto-fit,minmax(260px,1fr))!important}.jy-focus{margin-bottom:0}
.jy-auto{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin:6px 0}
.jy-c2 .jy-planets{grid-template-columns:repeat(3,minmax(0,1fr))}.jy-c4 .jy-planets{grid-template-columns:repeat(3,minmax(0,1fr))}.jy-c4 .jy-planet{padding:6px 7px}.jy-c4 .jy-planet p{font-size:.72rem}.jy-c4 .jy-planet .jy-s{display:none}.jy-c4 .jy-th b{font-size:.8rem}
.jy-panel{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:14px 16px}
.jy-ph{display:flex;gap:10px;align-items:center;margin-bottom:10px}
.jy-ph p{color:var(--muted);margin:0}
.jy-num{width:30px;height:30px;border-radius:50%;background:var(--accent);color:var(--accent-ink);display:grid;place-items:center;font-weight:700;flex:none}
.jy-grid2,.jy-grid3{display:grid;gap:8px;margin:6px 0}
.jy-grid2{grid-template-columns:repeat(2,minmax(0,1fr))} .jy-grid3{grid-template-columns:repeat(3,minmax(0,1fr))}
.jy-chip,.jy-tile,.jy-area,.jy-planet,.jy-chapter,.jy-phase,.jy-focus{border:1px solid var(--border);border-radius:12px;padding:8px 10px;background:var(--soft)}
.jy-chip small{display:block;font-size:.7rem} .jy-chip b{font-size:.9rem} .jy-chip span{display:block;font-size:.76rem;color:var(--muted)}
.jy-note{margin-top:10px;padding:9px 12px;border-radius:12px;background:var(--note);font-size:.84rem}
.jy-gloss{color:var(--muted);font-size:.76rem!important}
.jy-th{display:flex;gap:7px;align-items:center} .jy-th span{font-size:1.15rem}
.jy-status{font-weight:600}
.jy-area{display:flex;gap:8px;align-items:center} .jy-ai{font-size:1.4rem}
.jy-score{font-size:1.05rem;font-weight:700} .jy-score small{font-size:.72rem;font-weight:400;margin-right:4px}
.jy-legend{margin-top:10px;font-size:.76rem;color:var(--muted)}
.jy-pill{display:inline-block;padding:1px 8px;border-radius:999px;font-size:.7rem;font-weight:600;border:1px solid transparent}
.jy-good{background:var(--good-bg);color:var(--good);border-color:var(--good-bd)}
.jy-warn{background:var(--warn-bg);color:var(--warn);border-color:var(--warn-bd)}
.jy-bad{background:var(--bad-bg);color:var(--bad);border-color:var(--bad-bd)}
.jy-neutral{background:var(--soft);color:var(--muted);border-color:var(--border)}
.jy-t-good{background:var(--good-bg);border-color:var(--good-bd)} .jy-t-warn{background:var(--warn-bg);border-color:var(--warn-bd)}
.jy-t-bad{background:var(--bad-bg);border-color:var(--bad-bd)} .jy-t-blue{background:var(--blue-bg);border-color:var(--blue-bd)}
.jy-planets{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px}
.jy-role{color:var(--muted)} .jy-meta{font-size:.78rem!important}
.jy-phase{text-align:left} .jy-pn{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:50%;
 background:var(--accent);color:var(--accent-ink);font-size:.75rem;font-weight:700;margin-right:6px}
.jy-phase small{display:block} .jy-phase p{font-size:.78rem}
.jy-ch-h{display:flex;gap:8px;align-items:center;margin-bottom:4px}
.jy-ch-h small{display:block}
.jy-letter{width:28px;height:28px;border-radius:8px;background:var(--accent);color:var(--accent-ink);display:grid;place-items:center;font-weight:700}
.jy-table{width:100%;border-collapse:collapse;font-size:.82rem}
.jy-table th,.jy-table td{border-bottom:1px solid var(--border);padding:6px 8px;text-align:left;vertical-align:top}
.jy-table thead th{color:var(--muted);font-weight:600} .jy-table tbody th{color:var(--accent)}
.jy-focus{display:flex;gap:8px;align-items:center;margin-bottom:6px} .jy-focus p{margin:0}
.jy-fn{width:22px;height:22px;border-radius:50%;background:var(--accent);color:var(--accent-ink);display:grid;place-items:center;font-size:.75rem;font-weight:700;flex:none}
@media (max-width:900px){.jy-c2 .jy-planets{grid-template-columns:repeat(2,minmax(0,1fr))}.jy-c4 .jy-board,.jy-c2 .jy-board{grid-template-columns:1fr}.jy-grid3{grid-template-columns:1fr}}
@media (max-width:520px){.jy-c2 .jy-planets,.jy-c4 .jy-planets{grid-template-columns:1fr}.jy-grid2{grid-template-columns:1fr}.jy h2{font-size:1.25rem}}
@media print{.jy-panel{break-inside:avoid}}
"""

_DARK_VARS = """.jy{--ink:#f1f5f9;--head:#e4defe;--muted:#a3b0c6;--card:#121826;--soft:#1a2236;--border:#263149;--track:#263149;
--accent:#a78bfa;--accent-ink:#0b0f19;--note:rgba(167,139,250,.12);
--good:#6fcf97;--good-bg:rgba(111,207,151,.12);--good-bd:rgba(111,207,151,.35);
--warn:#f2c94c;--warn-bg:rgba(242,201,76,.12);--warn-bd:rgba(242,201,76,.35);
--bad:#ff8a8a;--bad-bg:rgba(239,107,107,.12);--bad-bd:rgba(239,107,107,.35);
--blue-bg:rgba(96,165,250,.12);--blue-bd:rgba(96,165,250,.35)}"""
_LIGHT_VARS = """.jy{--ink:#1f2540;--head:#2b3a8c;--muted:#5d6682;--card:#fffdf6;--soft:#ffffff;--border:#e6dfc9;--track:#e8e2cf;
--accent:#4a5bd0;--accent-ink:#fff;--note:#fff4d6;
--good:#1f7a43;--good-bg:#e3f5e8;--good-bd:#b6e0c2;
--warn:#8a6100;--warn-bg:#fff1cc;--warn-bd:#f0d48a;
--bad:#b03030;--bad-bg:#fde4e4;--bad-bd:#f3b9b9;
--blue-bg:#e4ecff;--blue-bd:#bccdf5}"""


def css(theme: str = "dark") -> str:
    return f"<style>{_DARK_VARS if theme == 'dark' else _LIGHT_VARS}{_CSS_BASE}</style>"


def standalone_html(j: Dict) -> str:
    """Self-contained light page: open in a browser, print or save as PDF."""
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{_e(j["name"])} — Your Life Journey</title>{css("light")}'
        '<style>body{margin:0;padding:18px;background:#f6f1e1}.jy{max-width:1500px;margin:0 auto}</style>'
        f'</head><body>{journey_html(j, ALL_PANELS, cols=4)}'
        '<p style="text-align:center;color:#5d6682;font:12px system-ui;margin-top:14px">'
        'Jyotish Darshan · for insight and self-reflection, not deterministic fate.</p></body></html>')


# --------------------------------------------------------------------------
# Streamlit
# --------------------------------------------------------------------------
def render_journey(pred: Dict, panels: Optional[Iterable[int]] = None, *, header: bool = True,
                   download: bool = True, key: str = "journey", title: Optional[str] = None,
                   collapsible: bool = True, expanded: bool = True) -> None:
    """Draw the summary. With ``collapsible`` it sits in an expander the reader can
    minimise or maximise (Streamlit does not allow nested expanders, so callers that
    already provide one pass ``collapsible=False``)."""
    import streamlit as st
    j = build_journey(pred)

    def _draw() -> None:
        st.html(css("dark") + journey_html(j, tuple(panels or ALL_PANELS), cols=2, header=header))
        if download:
            st.download_button(
                "Download this one-page summary (HTML — open, print or save as PDF)",
                data=standalone_html(j), file_name=f"{j['name'].replace(' ', '_')}_life_journey.html",
                mime="text/html", key=f"{key}_dl")

    if collapsible:
        with st.expander(title or f"📋 {j['name']} — Your Life Journey (one-page summary)", expanded=expanded):
            _draw()
    else:
        _draw()


def render_page_summary(birth, panels: Iterable[int], title: str, key: str) -> None:
    """Compact, plain-language summary for the top of a detail page.

    Never raises: a summary problem must not break the page it sits on.
    """
    import streamlit as st
    try:
        from .prediction import predict_from_birth
        pred = predict_from_birth(birth, "General reading")
        with st.expander(f"{title} — summary in plain words", expanded=True):
            render_journey(pred, panels, header=False, download=False, key=key, collapsible=False)
    except Exception:  # pragma: no cover - defensive
        pass
