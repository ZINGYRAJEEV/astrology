"""Jyotish Darshan - Vedic Horoscope Interpretation.

Streamlit front-end implementing the 12-step interpretation framework from
the briefing across three phases:
  Phase 1 (steps 1-5): birth data -> chart -> ascendant -> style -> intent.
  Phase 2 (steps 6-11): strengths, house-by-house judging, repeating patterns.
  Phase 3 (step 12): synthesis, timing, remedies, downloadable report.
"""

from __future__ import annotations

from datetime import datetime, date, time

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from astro import reference as ref
from astro import geo
from astro.clock import user_now
from astro.chart_engine import BirthData, compute_chart, format_dms
from astro.strength_calc import all_strengths, chart_foundation_score
from astro.aspects import aspects_on_house
from astro.dasha_calc import (
    compute_vimshottari, current_dasha, starting_nakshatra, sade_sati_status,
)
from astro.viewer import chart_svg
from astro.interpret import (
    analyse_all_houses, repeating_patterns, functional_nature,
    recommend_remedies, synthesize, plain_language_reading, INTENT_HOUSES,
)
from astro.ashtakavarga import compute_sav
from astro import wisdom
from astro.report import build_markdown, build_pdf
from astro.prediction import generate_prediction
from astro.prediction_ui import render_prediction_results
from astro.journey import render_journey
from astro import persistence

st.set_page_config(page_title="Horoscope & Reading", page_icon="\u2728", layout="wide")

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
      600;700&family=Inter:wght@300;400;500;600;700&display=swap');

      :root {--gold:#a78bfa; --gold-soft:#e4defe; --ink:#e8ebf2; --muted:#9aa3b8;
        --bg0:#070912; --bg1:#0c1020; --panel:rgba(28,33,54,0.55);
        --border:rgba(167,139,250,0.14); --green:#6fcf97; --red:#ef6b6b; --amber:#f2c94c;}
      [data-baseweb="input"], [data-baseweb="select"] > div, .stDateInput input, .stTimeInput input {border-radius: 10px !important;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------
def get_chart():
    return st.session_state.get("chart")


def set_chart(chart):
    st.session_state["chart"] = chart


def render_birth_form(key_prefix: str = "main") -> None:
    """Render the birth-data input form (name, date, time, location).

    On submit it computes the chart and stores it in session state. Rendered in
    the main content area so users enter their details on the page itself.
    """
    # When editing, start from the chart on screen, including its place.
    current = get_chart().birth if key_prefix == "edit" and get_chart() else None
    if current:
        st.markdown("### Edit this chart")
        start_name = current.name
        start_date = date(current.year, current.month, current.day)
        start_time = time(current.hour, current.minute)
    else:
        st.markdown("### Create a birth chart")
        st.caption("The values below are **examples** (1 Jan 1990, 12:00). "
                   "Replace them with the real birth details before calculating.")
        start_name = st.session_state.get("f_name", "")
        start_date = st.session_state.get("f_date", date(1990, 1, 1))
        start_time = st.session_state.get("f_time", time(12, 0))
    name = st.text_input("Name (optional)", value=start_name, key=f"{key_prefix}_name")

    col_a, col_b = st.columns(2)
    with col_a:
        b_date = st.date_input(
            "Date of birth", value=start_date,
            min_value=date(1800, 1, 1), max_value=date(2100, 12, 31),
            key=f"{key_prefix}_date",
        )
    with col_b:
        b_time = st.time_input(
            "Time of birth", value=start_time,
            step=60, key=f"{key_prefix}_time",
        )
    st.caption("Birth time matters: the Ascendant changes about every two hours, so a time that is off by 30+ minutes can change the reading. If unsure, use the best available time and treat Ascendant-based results as approximate.")

    from astro.location_ui import place_ready, render_location_picker
    keep = None
    if current:
        zone = geo.nearest_city(current.latitude, current.longitude).timezone
        keep = geo.PlaceInfo(current.place, current.latitude, current.longitude, zone)
    lat, lon, place_label, tz_name, tz_manual = render_location_picker(
        key_prefix,
        place_label="Birth place",
        at_dt=datetime.combine(b_date, b_time),
        keep=keep,
    )
    if tz_name:
        try:
            tz_off = geo.tz_offset_hours(tz_name, datetime.combine(b_date, b_time))
        except Exception:
            tz_off = geo.tz_offset_hours(tz_name, user_now())
    else:
        tz_off = tz_manual if tz_manual is not None else geo.IST_OFFSET_HOURS

    if place_ready(key_prefix):
        summer = bool(tz_name) and geo.is_summer_time(tz_name, datetime.combine(b_date, b_time))
        line = st.empty()
        # A family record may have used a different clock from the usual one.
        if tz_name:
            # Carry over an offset that was corrected on the current chart.
            fixed = None
            if current and place_label == current.place:
                usual = geo.tz_offset_hours(
                    tz_name, datetime(current.year, current.month, current.day,
                                      current.hour, current.minute))
                if abs(usual - current.tz_offset) > 0.01:
                    fixed = current.tz_offset
            if st.toggle("Change time zone", value=fixed is not None, key=f"{key_prefix}_tzfix"):
                usual_now = tz_off
                tz_off = st.number_input(
                    geo.BIRTH_TZ_INPUT_LABEL, min_value=-12.0, max_value=14.0,
                    value=float(usual_now if fixed is None else fixed), step=0.25,
                    format="%.2f", help=geo.TZ_INPUT_HELP,
                    key=f"{key_prefix}_tzval_{usual_now}",
                )
                summer = summer and tz_off == usual_now
        line.caption(f"Time zone used for this birth: **{geo.format_tz_label(tz_off)}**"
                     f"{' (summer time)' if summer else ''} at {place_label or 'the selected place'}. "
                     "Check it matches where you were born, not where you live now.")
    st.caption("For reflection and learning. Charts you save are visible only to you and are cleared when your session ends.")
    if st.button("Calculate Chart", type="primary", use_container_width=True,
                 key=f"{key_prefix}_calc", disabled=not place_ready(key_prefix)):
        birth = BirthData(
            name=name, year=b_date.year, month=b_date.month, day=b_date.day,
            hour=b_time.hour, minute=b_time.minute,
            latitude=lat, longitude=lon,
            tz_offset=tz_off, place=place_label,
        )
        set_chart(compute_chart(birth))
        st.session_state.update(f_name=name, f_date=b_date, f_time=b_time)
        st.success("Chart calculated.")
        st.rerun()


# ---------------------------------------------------------------------------
# Sidebar - saved charts only (birth data input now lives on the main page)
# ---------------------------------------------------------------------------
with st.sidebar:
    _saved_items = persistence.list_charts()
    if _saved_items or get_chart() is not None:
        st.markdown("### Saved Charts")
    if get_chart() is not None:
        if st.button("\U0001f4be Save current chart", use_container_width=True):
            persistence.save_chart(get_chart().birth)
            st.success("Saved.")
    for item in _saved_items:
        c1, c2 = st.columns([4, 1])
        with c1:
            if st.button(f"{item['name']} - {item['summary']}", key=f"load_{item['id']}",
                         use_container_width=True):
                set_chart(compute_chart(persistence.load_birth(item["id"])))
                st.rerun()
        with c2:
            if st.button("\U0001f5d1", key=f"del_{item['id']}"):
                persistence.delete_chart(item["id"])
                st.rerun()


# ---------------------------------------------------------------------------
# Main area
# ---------------------------------------------------------------------------
chart = get_chart()
if chart is None:
    st.markdown(
        """
        <div style="padding:24px 0 4px 0">
          <div class="eyebrow">Jyotish &middot; Vedic astrology</div>
          <h1 class="hero-title" style="margin-top:8px">Your birth chart, explained in plain words</h1>
          <div class="hero-sub">
            Enter your birth details to get a sidereal (Lahiri) chart, a readable report,
            and the technical evidence behind it. Or just check today&rsquo;s Panchang &mdash;
            no birth details needed.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    cta1, _cta_gap = st.columns([1.3, 2.7])
    with cta1:
        st.page_link("pages/daily_panchang.py", label="Open today\u2019s Panchang",
                     icon="\U0001f4c5", use_container_width=True)
    st.write("")
    form_col, _ = st.columns([2, 1])
    with form_col:
        with st.container(border=True):
            render_birth_form("landing")
    st.write("")
    c1, c2, c3 = st.columns(3)
    for col, title, text in (
        (c1, "Free", "Every reading and report, with no ads."),
        (c2, "No sign-up", "Enter your birth details and read. No account needed."),
        (c3, "See why", "The chart facts behind your reading are in the Why tab."),
    ):
        col.markdown(f"<div class='feature'><h4>{title}</h4><span class='subtle'>{text}</span></div>",
                     unsafe_allow_html=True)
    st.stop()


with st.expander("\u2728 Edit birth details / calculate a new chart"):
    render_birth_form("edit")

b = chart.birth
moon = chart.planets["Moon"]
st.markdown(
    f"""
    <div class="card" style="margin-top:6px;display:flex;justify-content:space-between;
         align-items:center;flex-wrap:wrap;gap:10px">
      <div>
        <div class="page-title">{b.name or 'Native'}</div>
        <div class="subtle" style="margin-top:4px">
          {b.day:02d}/{b.month:02d}/{b.year} &middot; {b.hour:02d}:{b.minute:02d}
          ({geo.format_tz_label(b.tz_offset)}) &middot; {b.place} &middot;
          Lahiri Ayanamsha {chart.ayanamsha:.3f}&deg;
        </div>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <span class="pill">Lagna: <b style="color:#e4defe">{chart.lagna_sign}</b></span>
        <span class="pill">Moon: <b style="color:#e4defe">{moon.sign}</b></span>
        <span class="pill">Nakshatra: <b style="color:#e4defe">{moon.nakshatra}</b></span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Focus is always visible; chart display options stay tucked away.
intent = st.selectbox(
    "Your focus",
    list(INTENT_HOUSES.keys()),
    index=len(INTENT_HOUSES) - 1,
    help="Shapes which life areas the reading emphasises.",
)
st.caption("**Your reading** is the answer in plain words. **Why** shows the chart facts behind it. **Details** has the chart, remedies and timing.")


def _tab_banner(step: str, title: str, purpose: str) -> None:
    """One-line purpose line so each tab is self-explanatory."""
    st.markdown(f"**{title}** \u2014 {purpose}", unsafe_allow_html=True)


tab_reading, tab2, tab_details = st.tabs(["\U0001f4cb Your reading", "\U0001f50d Why", "\U0001f9e9 Details"])
with tab_reading:
    tab_summary, tab_pred, tab0 = st.tabs(["Summary", "Full report", "Short answer"])
with tab_details:
    tab1, tab3, tab4, tab5 = st.tabs(["Chart", "Remedies & download", "Timing", "Witness"])

# ===========================================================================
# 1. YOUR REPORT - guided full prediction (primary reading path)
# ===========================================================================
with tab_pred:
    _tab_banner(
        "Full report",
        "Full report",
        "Guided, numbered reading in plain words — spiderweb, life areas, nature, "
        "timing map, and download.",
    )
    pred = generate_prediction(chart, intent)
    from astro.notify import notify_scan_complete, prediction_alert_snippet
    _b = chart.birth
    _once = f"pred:{_b.name}:{_b.year}-{_b.month}-{_b.day}-{_b.hour}:{_b.minute}:{intent}"
    _ok, _ = notify_scan_complete(
        "prediction",
        pred.get("name") or _b.name or "Native",
        prediction_alert_snippet(pred),
        "Open Horoscope & Reading → Your reading → Full report.",
        once_key=_once,
    )
    if _ok:
        st.toast("Telegram alert sent", icon="📱")
    render_prediction_results(
        pred,
        theme="horoscope",
        show_journey=False,
        download_label="Download full prediction (Markdown)",
        footer_caption=(
            "For the chart facts behind this, open the Why tab. "
            "Remedies and timing tables are under Details."
        ),
    )

with tab_summary:
    _tab_banner(
        "Summary", "Summary",
        "your whole chart on one page — areas, planets, timing and next steps. "
        "Use the arrow to minimise or expand it.",
    )
    render_journey(pred, key="journey_horoscope")

# ===========================================================================
# 2. FOCUS READING - short plain-language, intent-focused view
# ===========================================================================
with tab0:
    _tab_banner(
        "Short answer",
        "Short answer",
        f"A compact plain-language view for your selected focus: "
        f"<b>{intent}</b>. No technical jargon.",
    )
    reading = plain_language_reading(chart, intent)

    st.markdown(
        f"""
        <div class="card" style="border-color:rgba(167,139,250,0.35)">
          <div class="subtle" style="letter-spacing:3px;text-transform:uppercase">
            Reading focus &middot; {reading['title']}
          </div>
          <div style="font-family:'Cormorant Garamond',serif;font-size:26px;
               color:#e4defe;line-height:1.3;margin-top:6px">
            {reading.get('headline', '')}
          </div>
          <div style="margin-top:10px;color:#d9ccff;font-size:15px;line-height:1.5">
            {reading.get('headline_extra', '')}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.caption(
        f"This tab explains what your chart suggests about {reading['intro']}."
    )

    st.markdown("#### In simple terms")
    st.markdown(f"<div class='card'>{reading['overview']}</div>", unsafe_allow_html=True)

    st.markdown("#### What your chart says about this focus")
    for a in reading["key_areas"]:
        chip = {
            "Supported": ("#6fcf97", "Favourable"),
            "Mixed": ("#f2c94c", "Mixed"),
            "Challenged": ("#ef6b6b", "Needs effort"),
        }[a["verdict"]]
        st.markdown(
            f"""
            <div class="card">
              <div style="display:flex;justify-content:space-between;align-items:center">
                <b style="font-size:17px;color:#fff">{a['title']}</b>
                <span class="pill" style="background:{chip[0]};color:#0b0e1a;border:none">
                  {chip[1]}</span>
              </div>
              <div class="subtle" style="margin:6px 0 8px 0">{a['meaning']}</div>
              <div>{a['explanation']}</div>
              <div style="margin-top:8px;color:#e4defe">&#10148; {a['advice']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("#### Simple action steps")
    steps_html = "".join(
        f"<li style='margin-bottom:6px'>{s}</li>" for s in reading["actions"]
    )
    st.markdown(
        f"<div class='card'><ul style='margin:0;padding-left:20px'>{steps_html}</ul></div>",
        unsafe_allow_html=True,
    )

    st.caption(
        "Want more? Open Full report, or the Why tab for the chart facts."
    )

# ===========================================================================
# 3. CHART - construction & identification
# ===========================================================================
with tab1:
    _tab_banner(
        "Chart",
        "Chart",
        "Visual birth chart (South/North Indian, D-1 or D-9) and the planet table.",
    )
    opt1, opt2 = st.columns(2)
    with opt1:
        style = st.radio("Chart style", ["South Indian", "North Indian"], horizontal=True)
    with opt2:
        varga = st.radio("Chart", ["D1 (Rashi)", "D9 (Navamsha)"], horizontal=True)
    varga_key = "D9" if varga.startswith("D9") else "D1"
    left, right = st.columns([1, 1])
    with left:
        st.markdown("#### Kundli diagram")
        svg = chart_svg(chart, style=style, varga=varga_key, size=460)
        components.html(
            f'<div style="display:flex;justify-content:center">{svg}</div>',
            height=480,
        )
    with right:
        st.markdown("#### Planetary positions")
        rows = []
        strengths = all_strengths(chart)
        for nm in ref.PLANETS:
            p = chart.planets[nm]
            rows.append({
                "Planet": nm + (" \u211e" if p.retrograde else ""),
                "Sign": p.sign,
                "Deg": format_dms(p.degree_in_sign),
                "House": p.house,
                "Nakshatra": f"{p.nakshatra} ({p.nakshatra_pada})",
                "Dignity": strengths[nm].dignity,
            })
        st.dataframe(rows, hide_index=True, use_container_width=True, height=360)

        asc_lord = ref.SIGN_LORD[chart.lagna_sign]
        st.markdown(
            f"<div class='card'><b>Ascendant (Lagna):</b> {chart.lagna_sign} "
            f"({ref.SIGN_SANSKRIT[chart.lagna_sign]})<br>"
            f"<b>Lagnesh (chart ruler):</b> {asc_lord} \u2014 in house "
            f"{chart.planet_house(asc_lord)}, {strengths[asc_lord].dignity}<br>"
            f"<b>Navamsha Lagna:</b> {chart.navamsha_lagna_sign}</div>",
            unsafe_allow_html=True,
        )
    st.caption("The Why tab has strengths, Ashtakavarga and house verdicts.")

# ===========================================================================
# 4. EVALUATION - strengths, houses, patterns
# ===========================================================================
with tab2:
    _tab_banner(
        "Why",
        "Why your reading says this",
        "How strong each planet is, Ashtakavarga opportunity scores, "
        "house-by-house verdicts, and repeating patterns. These are what the reading is built from.",
    )
    strengths = all_strengths(chart)
    foundation = chart_foundation_score(chart)
    nature = functional_nature(chart)

    st.markdown("### A · Overall foundation")
    m1, m2, m3, m4 = st.columns(4)
    m1.markdown(f"<div class='card'><div class='metric-big'>{foundation['average_percent']}%</div>"
                f"<div class='subtle'>avg dignity</div></div>", unsafe_allow_html=True)
    m2.markdown(f"<div class='card'><div class='metric-big'>{len(foundation['exalted'])}</div>"
                f"<div class='subtle'>exalted</div></div>", unsafe_allow_html=True)
    m3.markdown(f"<div class='card'><div class='metric-big'>{len(foundation['debilitated'])}</div>"
                f"<div class='subtle'>debilitated</div></div>", unsafe_allow_html=True)
    m4.markdown(f"<div class='card'><div class='metric-big'>{len(foundation['vargottama'])}</div>"
                f"<div class='subtle'>vargottama</div></div>", unsafe_allow_html=True)

    st.markdown("### B · Planetary strength")
    prows = []
    for nm in ref.PLANETS:
        s = strengths[nm]
        p = chart.planets[nm]
        prows.append({
            "Planet": nm,
            "Dignity": s.dignity,
            "Strength %": s.percent,
            "Natural (virupas)": s.naisargika or "\u2014",
            "House": p.house,
            "Functional": nature[nm]["nature"] + (" (Yogakaraka)" if nature[nm]["yogakaraka"] else ""),
            "Vargottama": "Yes" if s.vargottama else "",
            "Notes": s.notes,
        })
    st.dataframe(prows, hide_index=True, use_container_width=True)

    st.markdown("### C · Sarvashtakavarga (opportunity map)")
    sav = compute_sav(chart)
    st.caption(
        f"Total {sav['total']} bindus across 12 houses (average "
        f"{sav['average']:.0f}). 30+ = highly auspicious \u00b7 25-30 = stable \u00b7 "
        f"below 25 = challenging."
    )
    sav_rows = []
    for h in range(1, 13):
        ph = sav["per_house"][h]
        sav_rows.append({
            "House": h,
            "Name": ref.HOUSE_NAME[h],
            "Sign": ph["sign"],
            "Bindus": ph["points"],
            "Strength": ph["class"],
        })
    cc1, cc2 = st.columns([3, 2])
    with cc1:
        chart_df = pd.DataFrame(
            {"Bindus": [sav["per_house"][h]["points"] for h in range(1, 13)]},
            index=[f"H{h}" for h in range(1, 13)],
        )
        st.bar_chart(chart_df, height=240, color="#a78bfa")
    with cc2:
        st.dataframe(sav_rows, hide_index=True, use_container_width=True, height=240)

    st.markdown("### D · House-by-house verdicts")
    st.caption(f"Houses tied to your focus ({intent}) open expanded.")
    reports = analyse_all_houses(chart)
    for h in range(1, 13):
        r = reports[h]
        emphasised = h in INTENT_HOUSES.get(intent, [])
        title = f"House {h} - {r.name} ({r.sign}) " + ("\u2b50 " if emphasised else "")
        with st.expander(title + f"  \u2014  {r.verdict}", expanded=emphasised):
            st.markdown(f"*{r.signification}*  \n`{r.category}`")
            occ_txt = ", ".join(r.occupants) or "\u2014"
            asp_txt = ", ".join(r.aspecting) or "\u2014"
            st.markdown(
                f"**Lord:** {r.lord} ({r.lord_dignity}, {r.lord_strength}%) in house {r.lord_house}  \n"
                f"**Occupants:** {occ_txt}  \n"
                f"**Aspected by:** {asp_txt}  \n"
                f"**Ashtakavarga:** {r.sav_points} bindus ({r.sav_class})"
            )
            st.markdown(
                f"**Verdict:** <span class='verdict-{r.verdict}'>{r.verdict}</span>",
                unsafe_allow_html=True,
            )
            for sgl in r.signals:
                st.markdown(f"- {sgl}")

    st.markdown("### E · Repeating patterns")
    patterns = repeating_patterns(chart)
    if not patterns:
        st.info("No high-confidence repeating patterns detected.")
    for p in patterns:
        icon = "\u2705" if p["direction"] == "favourable" else "\u26a0\ufe0f"
        st.markdown(
            f"<div class='card'>{icon} <b>House {p['house']} - {p['theme']}</b> "
            f"({p['count']} agreeing indicators): {p['detail']}</div>",
            unsafe_allow_html=True,
        )
    st.caption("Written advice and remedies are under Details.")

# ===========================================================================
# 5. SYNTHESIS & REMEDIES
# ===========================================================================
with tab3:
    _tab_banner(
        "Remedies",
        "Synthesis & remedies",
        "Written synthesis for your focus, then remedial measures (Upaye) under "
        "the Do No Harm rule. Download Markdown / PDF here.",
    )
    syn = synthesize(chart, intent)
    st.markdown("### Written synthesis")
    for para in syn["paragraphs"]:
        st.markdown(f"<div class='card'>{para}</div>", unsafe_allow_html=True)

    st.markdown("### Remedial measures (Upaye)")
    st.caption(
        "Only functional benefics are strengthened with gemstones; "
        "functional malefics are pacified with mantra/charity only."
    )
    remedies = recommend_remedies(chart)
    if not remedies:
        st.success("Functional benefics are reasonably strong; no urgent remedies indicated.")
    for rec in remedies:
        badge = "Strengthen" if rec["strengthen"] else "Pacify only"
        color = "#6fcf97" if rec["strengthen"] else "#f2c94c"
        st.markdown(
            f"<div class='card'><b>{rec['planet']}</b> "
            f"<span class='pill' style='background:{color};color:#0e1117'>{badge}</span><br>"
            f"<span class='subtle'>{rec['rationale']}</span><br>"
            f"\U0001f48e Gemstone: {rec['gemstone']}<br>"
            f"\U0001f549\ufe0f Mantra: {rec['mantra']}<br>"
            f"\U0001f64f Charity: {rec['charity']}</div>",
            unsafe_allow_html=True,
        )

    from astro.doshas import detect_doshas
    st.markdown("### Doshas & specific remedies")
    st.caption("Each finding names the chart fact behind it. A dosha is a tendency to manage, not a fate.")
    _dres = detect_doshas(chart)
    if not _dres["doshas"]:
        st.success("None of the six common doshas (Kaal Sarp, Pitra, Manglik, Guru Chandal, Shrapit, Grahan) are present.")
    for _d in _dres["doshas"]:
        _rems = "<br>".join(f"\U0001f64f {r}" for r in _d["remedies"])
        st.markdown(
            f"<div class='card'><b>{_d['name']} dosha</b> \u2014 {_d['strength']}<br>"
            f"<span class='subtle'>{_d['detail']} Tends to affect: {_d['affects']}</span><br>{_rems}</div>",
            unsafe_allow_html=True,
        )

    st.markdown("### Download report")
    md = build_markdown(chart, intent)
    d1, d2 = st.columns(2)
    with d1:
        st.download_button("\u2b07\ufe0f Markdown report", md,
                           file_name=f"{(b.name or 'chart').replace(' ', '_')}_report.md",
                           mime="text/markdown", use_container_width=True)
    with d2:
        try:
            pdf = build_pdf(chart, intent)
            st.download_button("\u2b07\ufe0f PDF report", pdf,
                               file_name=f"{(b.name or 'chart').replace(' ', '_')}_report.pdf",
                               mime="application/pdf", use_container_width=True)
        except Exception as e:
            st.caption(f"PDF unavailable: {e}")

    with st.expander("Preview full technical report"):
        st.markdown(md)
    st.caption("Mahadasha and Antardasha periods are in the Timing tab.")

# ===========================================================================
# 6. TIMING & TRANSITS
# ===========================================================================
with tab4:
    _tab_banner(
        "Timing",
        "Timing & Transits",
        "Vimshottari Mahadasha / Antardasha timeline, impact graph, Sade Sati, "
        "and short phase notes. For a full-screen view, also open Timing Summary in the sidebar.",
    )
    nak = starting_nakshatra(chart)
    st.markdown("### Current dasha")
    st.caption(
        f"Birth Nakshatra: **{nak['nakshatra']}** (lord {nak['lord']}). "
        f"Balance of first Mahadasha at birth: {nak['balance_years']:.2f} years."
    )

    periods = compute_vimshottari(chart)
    maha, antar = current_dasha(periods)
    if maha:
        st.markdown(
            f"<div class='card'><b>Currently running:</b> {maha.lord} Mahadasha"
            + (f" / {antar.lord} Antardasha" if antar else "")
            + f"<br><span class='subtle'>{maha.start:%Y-%m-%d} \u2192 {maha.end:%Y-%m-%d}</span></div>",
            unsafe_allow_html=True,
        )

    from astro.timing_summary import build_timing_summary
    from astro.timing_viz import render_timing_viz
    from astro.chart_explain import build_chart_explain
    from astro.explain_ui import render_chart_explain

    timing_sum = build_timing_summary(chart, horizon_years=6)
    st.markdown("### Impact graphs")
    render_timing_viz(timing_sum, height=720)
    with st.expander("Phase explanation (why periods behave this way)", expanded=False):
        explain = build_chart_explain(chart, timing=timing_sum, horizon_years=6)
        render_chart_explain(explain, theme="horoscope", show_summary=False, show_timing=True)

    from astro.event_timing import build_event_timing
    st.markdown("### When will it happen?")
    st.caption("Likely windows from Dasha support plus a Jupiter transit trigger. Tendencies, not guarantees.")
    _evs = build_event_timing(chart, horizon_years=10, events=["Marriage", "Career change / growth", "Children"])
    for _ev in _evs["events"]:
        _lines = "<br>".join(
            f"<b>{w['label']}</b> \u00b7 {w['period']} \u00b7 {w['window_text']}"
            + (f" \u00b7 sharpest: {w['narrow_text']}" if w["narrow_text"] else "")
            for w in _ev["windows"])
        st.markdown(f"<div class='card'><b>{_ev['event']}</b><br><span class='subtle'>{_ev['summary']}</span><br>{_lines}</div>",
                    unsafe_allow_html=True)
    st.caption("More events (foreign travel, property, education, wealth) are on the Life Prediction page.")

    st.markdown("### Full Mahadasha table")
    drows = []
    for p in periods:
        running = "\u25b6 " if (maha and p.lord == maha.lord and p.start == maha.start) else ""
        drows.append({
            "Mahadasha": running + p.lord,
            "Start": p.start.strftime("%Y-%m-%d"),
            "End": p.end.strftime("%Y-%m-%d"),
            "Years": round(p.years, 1),
        })
    st.dataframe(drows, hide_index=True, use_container_width=True)

    if maha:
        with st.expander(f"Antardashas within {maha.lord} Mahadasha"):
            arows = [{
                "Antardasha": ("\u25b6 " if antar and a.lord == antar.lord else "") + a.lord,
                "Start": a.start.strftime("%Y-%m-%d"),
                "End": a.end.strftime("%Y-%m-%d"),
                "Years": round(a.years, 2),
            } for a in maha.antardashas]
            st.dataframe(arows, hide_index=True, use_container_width=True)

    st.markdown("### Gochara — Sade Sati")
    ss = sade_sati_status(chart)
    if ss["active"]:
        st.warning(
            f"Sade Sati is currently **active** - {ss['phase']}. "
            f"Saturn transits {ss['saturn_sign']}; natal Moon in {ss['moon_sign']}."
        )
    else:
        st.success(
            f"Not currently in Sade Sati. Saturn transits {ss['saturn_sign']}; "
            f"natal Moon in {ss['moon_sign']}."
        )
    st.caption("The Witness tab is a contemplative Advaita reading of the same chart.")

# ===========================================================================
# 7. WITNESS
# ===========================================================================
with tab5:
    _tab_banner(
        "Witness",
        "Witness",
        "Jyotish meets the Ashtavakra Gita — each planet as actor in Maya, "
        "and the same placement from the Witness (Drashta).",
    )
    wr = wisdom.witness_reading(chart)
    st.markdown(
        f"""
        <div class="card" style="border-color:rgba(184,155,255,0.4)">
          <div class="subtle" style="letter-spacing:3px;text-transform:uppercase">
            The Witness &middot; Drashta
          </div>
          <div style="font-family:'Cormorant Garamond',serif;font-size:22px;
               color:#d9ccff;line-height:1.4;margin-top:6px">{wr['intro']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Reflections from your chart")
    for refl in wr["reflections"]:
        st.markdown(f"<div class='card'>{refl}</div>", unsafe_allow_html=True)

    st.markdown("#### The Navagrahas as actors in the play")
    st.caption("Each planet's role in the dream (Maya) and the Witness's view of the same.")
    wcols = st.columns(3)
    for i, nm in enumerate(ref.PLANETS):
        w = wr["planets"][nm]
        with wcols[i % 3]:
            st.markdown(
                f"""
                <div class="card" style="min-height:200px">
                  <b style="color:#e4defe;font-size:16px">{nm}
                    <span class="subtle">({ref.PLANET_SANSKRIT[nm]})</span></b>
                  <div class="subtle" style="margin:6px 0">{w['metaphysical']}</div>
                  <div><b>Dream:</b> {w['dream']}</div>
                  <div style="margin-top:4px"><b>Witness:</b> {w['witness']}</div>
                  <div style="margin-top:8px;color:#b89bff;font-style:italic">
                    &ldquo;{w['verse']}&rdquo;</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("#### The journey from Aries to Pisces")
    for stage, desc in wr["journey"]:
        st.markdown(
            f"<div class='card'><b style='color:#e4defe'>{stage}</b><br>{desc}</div>",
            unsafe_allow_html=True,
        )

    st.markdown(
        f"""
        <div style="text-align:center;margin:30px 0 10px 0">
          <div style="font-family:'Cormorant Garamond',serif;font-size:30px;
               background:linear-gradient(120deg,#fff,#b89bff);
               -webkit-background-clip:text;-webkit-text-fill-color:transparent">
            {wr['closing']}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    "<p class='subtle' style='text-align:center;margin-top:24px'>"
    "Jyotish Darshan \u00b7 for insight and self-reflection, not deterministic fate."
    "</p>", unsafe_allow_html=True,
)
