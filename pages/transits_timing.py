"""Transits & Timing — live Gochar (transits) + Dasha depth (Maha/Antar/Pratyantar)."""

from __future__ import annotations

from astro.clock import user_today
from astro.location_ui import place_ready
from astro.reference import ordinal
from datetime import date, datetime, time

import streamlit as st

from astro import geo
from astro import persistence
from astro.active_chart import active_options, is_active_choice, get_active_birth
from astro.chart_engine import BirthData, compute_chart
from astro.journey import render_page_summary
from astro.gochar import gochar_report
from astro.dasha_calc import (
    compute_vimshottari, current_dasha_full, upcoming_changes,
)
from astro.narrative import DASHA_THEME
from astro.timing_summary import build_timing_summary
from astro.timing_viz import render_timing_viz

st.set_page_config(page_title="Transits & Timing", page_icon="\U0001fa90", layout="wide")

st.markdown(
    """
    <style>
      .good {border-left:4px solid var(--green);}
      .bad {border-left:4px solid var(--red);}
      .neutral {border-left:4px solid var(--amber);}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("# \U0001fa90 Transits & Timing")
st.caption(
    "Live Gochar (planetary transits) vs your birth chart \u00b7 "
    "Vimshottari Dasha to the Pratyantardasha (third) level \u00b7 Lahiri sidereal"
)


# ---------------------------------------------------------------------------
# Chart selection
# ---------------------------------------------------------------------------
st.markdown("### Whose chart?")
saved = persistence.list_charts()
options = active_options() + ["Enter birth details"] + [f"{c['name']} — {c['summary']}" for c in saved]
choice = st.selectbox("Chart", options, key="tt_choice")

birth = None
if is_active_choice(choice):
    birth = get_active_birth()
elif choice == "Enter birth details":
    with st.expander("Birth details", expanded=True):
        name = st.text_input("Name", key="tt_name", placeholder="Your name")
        c1, c2 = st.columns(2)
        with c1:
            b_date = st.date_input("Date of birth", value=date(1990, 1, 1),
                                   min_value=date(1800, 1, 1), max_value=date(2100, 12, 31),
                                   key="tt_bdate")
        with c2:
            b_time = st.time_input("Time of birth", value=time(12, 0), step=60, key="tt_btime")
        from astro.location_ui import render_location_picker
        blat, blon, bplace, btz_name, btz_manual = render_location_picker(
            "tt_b", place_label="Birth place", mode_label="Birth location",
            at_dt=datetime.combine(b_date, b_time),
        )
        if btz_name:
            btz = geo.tz_offset_hours(btz_name, datetime.combine(b_date, b_time))
        else:
            btz = btz_manual
        birth = BirthData(
            name=name, year=b_date.year, month=b_date.month, day=b_date.day,
            hour=b_time.hour, minute=b_time.minute, latitude=blat, longitude=blon,
            tz_offset=btz, place=bplace,
        )
else:
    sel = saved[options.index(choice) - 1 - len(active_options())]
    birth = persistence.load_birth(sel["id"])

as_of = st.date_input("As of date", value=user_today(),
                      min_value=date(1900, 1, 1), max_value=date(2100, 12, 31), key="tt_asof")

if st.button("Show transits & timing", type="primary", use_container_width=True,
                 disabled=choice == "Enter birth details" and not place_ready("tt_b")):
    st.session_state["tt_chart_birth"] = birth
    st.session_state["tt_asof_val"] = as_of

if "tt_chart_birth" not in st.session_state:
    st.info("Pick a chart and a date, then click **Show transits & timing**.")
    st.stop()

chart = compute_chart(st.session_state["tt_chart_birth"])
render_page_summary(chart.birth, (4,), "Your current chapter", "tt_sum")
when = datetime.combine(st.session_state["tt_asof_val"], time(12, 0))

# ---------------------------------------------------------------------------
# Gochar
# ---------------------------------------------------------------------------
report = gochar_report(chart, when)
st.markdown(f"## \U0001f30c Transits on {when.strftime('%d %b %Y')}")
st.caption(f"Judged from your Janma Rashi (Moon in {report['moon_sign']}) and Lagna ({report['lagna']}).")

_TONE = {"favourable": "good", "challenging": "bad", "neutral": "neutral"}
for h in report["highlights"]:
    st.markdown(
        f"<div class='pcard {_TONE.get(h['tone'], 'neutral')}'>"
        f"<b style='color:var(--primary-soft)'>{h['title']}</b>"
        f"<div style='margin-top:4px'>{h['detail']}</div></div>",
        unsafe_allow_html=True,
    )

st.markdown("### All transiting planets")
table = []
for r in report["rows"]:
    table.append({
        "Planet": r["planet"] + (" \u211e" if r["retrograde"] else ""),
        "Sign": r["sign"],
        "Dignity": r["dignity"] or "—",
        "From Moon": f"{ordinal(r['house_from_moon'])}",
        "From Lagna": f"{ordinal(r['house_from_lagna'])}",
        "Gochar": "Favourable" if r["favourable"] else "Neutral/testing",
    })
st.dataframe(table, hide_index=True, use_container_width=True)

# ---------------------------------------------------------------------------
# Dasha depth
# ---------------------------------------------------------------------------
st.markdown("## \u23f3 Dasha timing (to Pratyantardasha)")
periods = compute_vimshottari(chart, pratyantardashas=True)
maha, antar, prat = current_dasha_full(periods, when)


def _theme(lord):
    return DASHA_THEME.get(lord, "karmic growth")


if maha:
    st.markdown(
        f"<div class='pcard'>"
        f"<b style='color:var(--primary-soft);font-size:18px'>Mahadasha: {maha.lord}</b> "
        f"<span style='color:var(--muted)'>({maha.start:%b %Y} → {maha.end:%b %Y})</span>"
        f"<div style='margin-top:4px'>Broad life theme: {_theme(maha.lord)}.</div></div>",
        unsafe_allow_html=True,
    )
if antar:
    st.markdown(
        f"<div class='pcard'>"
        f"<b style='color:var(--primary-soft);font-size:17px'>Antardasha: {antar.lord}</b> "
        f"<span style='color:var(--muted)'>({antar.start:%d %b %Y} → {antar.end:%d %b %Y})</span>"
        f"<div style='margin-top:4px'>Sub-theme: {_theme(antar.lord)}.</div></div>",
        unsafe_allow_html=True,
    )
if prat:
    st.markdown(
        f"<div class='pcard'>"
        f"<b style='color:var(--primary-soft);font-size:16px'>Pratyantardasha: {prat.lord}</b> "
        f"<span style='color:var(--muted)'>({prat.start:%d %b %Y} → {prat.end:%d %b %Y})</span>"
        f"<div style='margin-top:4px'>Immediate flavour right now: {_theme(prat.lord)}.</div></div>",
        unsafe_allow_html=True,
    )

st.markdown("### Visual timing map (impact by life area)")
st.caption(
    "Antardasha bars + good/mixed/challenged impact lines. "
    "Open **Timing Summary** under More tools for a dedicated full-screen view."
)
render_timing_viz(build_timing_summary(chart, when=when, horizon_years=6), height=780)

st.markdown("### Upcoming period changes")
changes = upcoming_changes(periods, when, count=8)
if not changes:
    st.caption("No further changes in the computed timeline.")
for e in changes:
    st.markdown(f"- **{e['start']:%d %b %Y}** — {e['level']} begins: {e['label']} "
                f"(new flavour: {_theme(e['label'].split(' / ')[-1])})")

st.caption(
    "Gochar uses the classical benefic-house scheme from the natal Moon. "
    "Rishikesh tradition · for guidance and reflection."
)
