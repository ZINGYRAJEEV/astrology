"""Timing Summary — visual Mahadasha / Antardasha impact map."""

from __future__ import annotations

from datetime import date, datetime, time

import streamlit as st

from astro.clock import user_today
from astro.location_ui import place_ready
from astro import geo
from astro import persistence
from astro.active_chart import active_options, is_active_choice, get_active_birth
from astro.chart_engine import BirthData, compute_chart
from astro.journey import render_page_summary
from astro.timing_summary import build_timing_summary, timing_summary_markdown
from astro.timing_viz import render_timing_viz
from astro.chart_explain import build_chart_explain, chart_explain_markdown
from astro.explain_ui import render_chart_explain
from astro.notify import notify_scan_complete, timing_alert_snippet
from astro.notify_ui import render_telegram_settings

st.set_page_config(page_title="Timing Summary", page_icon="\U0001f4c8", layout="wide")

st.markdown(
    """
    <style>

    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("# \U0001f4c8 Timing Summary")
st.caption(
    "Graph-first Vimshottari map — Antardasha timeline + impact lines for "
    "Career / Wealth / Family / Health / Spiritual. Green favourable · amber mixed · red challenged."
)

render_telegram_settings(expanded=False, key_prefix="tg_timing")

st.markdown("### Whose chart?")
saved = persistence.list_charts()
options = active_options() + ["Enter birth details"] + [f"{c['name']} — {c['summary']}" for c in saved]
# Prefer a saved chart when available so the map appears with one click.
default_idx = 0 if active_options() else (1 if len(options) > 1 else 0)
choice = st.selectbox("Chart", options, index=default_idx, key="ts_choice")

birth = None
if is_active_choice(choice):
    birth = get_active_birth()
elif choice == "Enter birth details":
    with st.expander("Birth details", expanded=True):
        name = st.text_input("Name", key="ts_name", placeholder="Your name")
        c1, c2 = st.columns(2)
        with c1:
            b_date = st.date_input(
                "Date of birth", value=date(1990, 1, 1),
                min_value=date(1800, 1, 1), max_value=date(2100, 12, 31), key="ts_bdate",
            )
        with c2:
            b_time = st.time_input("Time of birth", value=time(12, 0), step=60, key="ts_btime")
        from astro.location_ui import render_location_picker
        blat, blon, bplace, btz_name, btz_manual = render_location_picker(
            "ts",
            place_label="Birth place",
            mode_label="Birth location",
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
        if not place_ready("ts"):
            birth = None
else:
    sel = saved[options.index(choice) - 1 - len(active_options())]
    birth = persistence.load_birth(sel["id"])

c1, c2 = st.columns(2)
with c1:
    as_of = st.date_input(
        "As of date", value=user_today(),
        min_value=date(1900, 1, 1), max_value=date(2100, 12, 31), key="ts_asof",
    )
with c2:
    horizon = st.slider("Years ahead", min_value=3, max_value=12, value=6, key="ts_horizon")

run = st.button("Build timing map", type="primary", use_container_width=True)
# Auto-build once a chart is chosen (saved charts or filled birth form).
if run or birth is not None:
    # ts_asof / ts_horizon are widget keys: Streamlit owns them, so they must
    # not be assigned after the widgets are instantiated (that raised
    # StreamlitAPIException).
    st.session_state["ts_birth"] = birth

if "ts_birth" not in st.session_state or st.session_state["ts_birth"] is None:
    st.info("Pick a saved chart (or enter birth details), then the map builds automatically.")
    st.stop()

chart = compute_chart(st.session_state["ts_birth"])
render_page_summary(chart.birth, (4, 5, 6), "Your timing", "ts_sum")
when = datetime.combine(as_of, time(12, 0))
summary = build_timing_summary(
    chart, when=when, horizon_years=float(horizon),
)

# Telegram alert once per chart/as-of/horizon in this browser session.
_b = st.session_state["ts_birth"]
_once = (
    f"timing:{getattr(_b, 'name', '')}:{_b.year}-{_b.month}-{_b.day}:"
    f"{as_of}:{horizon}"
)
_ok, _detail = notify_scan_complete(
    "timing",
    getattr(_b, "name", None) or "Native",
    timing_alert_snippet(summary),
    "Open Timing Summary in Jyotish Darshan for graphs & phase detail.",
    once_key=_once,
)
if _ok:
    st.toast("Telegram alert sent", icon="📱")

cur = summary["current"]
st.markdown(
    f"<div class='pcard'>"
    f"<b style='color:var(--primary-soft);font-size:18px'>"
    f"{cur.get('maha') or '—'} / {cur.get('antar') or '—'}</b>"
    f"<div style='margin-top:6px;color:var(--muted)'>"
    f"Mahadasha theme: {cur.get('maha_theme') or '—'} · "
    f"Antardasha: {cur.get('antar_theme') or '—'} · "
    f"Antar until {cur.get('antar_until') or '—'} · "
    f"{cur.get('sade_sati') or ''}"
    f"</div></div>",
    unsafe_allow_html=True,
)

st.markdown("### Graphs")
render_timing_viz(summary, height=860)

explain = build_chart_explain(
    chart, when=when, horizon_years=float(horizon), timing=summary,
)
st.markdown("---")
render_chart_explain(explain, theme="default", show_summary=True)

with st.expander("Natal baseline by life area", expanded=False):
    rows = []
    for area, row in summary.get("natal_baseline", {}).items():
        rows.append({
            "Area": area,
            "Natal verdict": row["verdict"],
            "Lord": row["lord"],
            "Lord dignity": row["lord_dignity"],
            "Lord house": row["lord_house"],
        })
    st.dataframe(rows, hide_index=True, use_container_width=True)

combined_md = timing_summary_markdown(summary) + "\n\n" + chart_explain_markdown(explain)
st.download_button(
    "Download timing + explanation (Markdown)",
    combined_md,
    file_name=f"timing_{(chart.birth.name or 'chart').replace(' ', '_')}.md",
    mime="text/markdown",
    use_container_width=True,
)

st.caption(
    "Scores blend natal house strength with Mahadasha / Antardasha lord dignity and placement. "
    "Phase notes also sample Gochara at mid-phase. Guidance for reflection — not fate. · Lahiri sidereal"
)
