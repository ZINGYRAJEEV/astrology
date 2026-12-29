"""Life Prediction — Hrishikesh Panchang birth chart + Panchang at birth."""

from __future__ import annotations

from datetime import date, datetime, time

import streamlit as st

from astro.location_ui import place_ready
from astro.active_chart import get_active_birth
from astro import geo
from astro.chart_engine import BirthData, compute_chart
from astro.prediction import generate_prediction
from astro.prediction_ui import render_prediction_results
from astro.interpret import INTENT_HOUSES

st.set_page_config(page_title="Life Prediction", page_icon="\U0001f52e", layout="wide")

st.markdown(
    """
    <style>
      .pred-title {font-size:20px; color:var(--primary-soft); font-weight:700;}
      .chip-ok {background:var(--green);color:var(--on-status);padding:2px 10px;border-radius:999px;font-size:12px;}
      .chip-mix {background:var(--amber);color:var(--on-status);padding:2px 10px;border-radius:999px;font-size:12px;}
      .chip-bad {background:var(--red);color:var(--on-status);padding:2px 10px;border-radius:999px;font-size:12px;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("# \U0001f52e Life Prediction")
st.caption("Hrishikesh Panchang tradition \u00b7 birth chart + Panchang at birth")

form_col, _ = st.columns([2, 1])
with form_col:
  with st.container(border=True):
    active_birth = get_active_birth()
    use_active = False
    if active_birth is not None:
        use_active = st.button(
            f"Use my active chart ({active_birth.name or 'Native'}) \u2014 focus: {list(INTENT_HOUSES.keys())[-1]}",
            type="primary", use_container_width=True, key="pred_use_active",
        )
        st.caption("Or enter different birth details below.")
    st.markdown("### Birth Data")
    from astro.location_ui import render_location_picker
    lat, lon, place_label, tz_name, tz_manual = render_location_picker(
        "pred",
        place_label="Birth place",
        # The date and time sit in the form below; on submit these hold the new values.
        at_dt=datetime.combine(st.session_state.get("pred_date", date(1990, 1, 1)),
                               st.session_state.get("pred_time", time(12, 0))),
    )

    with st.form("prediction_form"):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Full name", placeholder="Your name")
            b_date = st.date_input(
                "Date of birth",
                value=date(1990, 1, 1),
                min_value=date(1800, 1, 1),
                max_value=date(2100, 12, 31),
                key="pred_date",
            )
            b_time = st.time_input("Time of birth", value=time(12, 0), step=60, key="pred_time")
        with c2:
            intent = st.selectbox("Prediction focus", list(INTENT_HOUSES.keys()),
                                  index=len(INTENT_HOUSES) - 1)
        st.caption("Birth time accuracy is mission-critical for the Ascendant.")

        submitted = st.form_submit_button("Generate Prediction", type="primary", use_container_width=True,
                                          disabled=not place_ready("pred"))

if submitted or use_active:
    if use_active:
        birth = active_birth
        intent = list(INTENT_HOUSES.keys())[-1]
    else:
        if tz_name:
            tz_off = geo.tz_offset_hours(
                tz_name, datetime.combine(b_date, b_time))
        else:
            tz_off = tz_manual if tz_manual is not None else 5.5
        birth = BirthData(
            name=name, year=b_date.year, month=b_date.month, day=b_date.day,
            hour=b_time.hour, minute=b_time.minute,
            latitude=lat, longitude=lon,
            tz_offset=tz_off, place=place_label,
        )
    chart = compute_chart(birth)
    pred = generate_prediction(chart, intent)
    st.session_state["prediction"] = pred
    st.session_state["prediction_birth"] = birth
    from astro.notify import notify_scan_complete, prediction_alert_snippet
    _once = f"life:{birth.name}:{birth.year}-{birth.month}-{birth.day}:{intent}"
    _ok, _ = notify_scan_complete(
        "life_prediction",
        pred.get("name") or birth.name or "Native",
        prediction_alert_snippet(pred),
        "Open Life Prediction in Jyotish Darshan for the full report.",
        once_key=_once,
    )
    if _ok:
        st.toast("Telegram alert sent", icon="📱")

if "prediction" not in st.session_state:
    st.info("Fill in your birth details above and click **Generate Prediction**.")
    st.markdown(
        """
        ### What you'll receive
        - **Rishikesh Panchang evaluation** — Ishtakal, five limbs, Navaratna scoring
        - **Avakhada Chakra** — Varna, Vashya, Yoni, Gana, Nadi
        - **Birth Panchang** at your exact birth time (Tithi, Nakshatra, Yoga, Karana, Vaara)
        - **Life predictions** for personality, wealth, career, marriage, health and spirituality
        - **Vimshottari Dasha**, Sade Sati & Guru Gochar timing
        - Downloadable Markdown report
        """
    )
    st.stop()

render_prediction_results(st.session_state["prediction"], theme="default")

# ---- When will it happen? (event timing) ----------------------------------
_pb = st.session_state.get("prediction_birth")
if _pb is not None:
    from astro.event_timing import EVENTS, build_event_timing, event_timing_markdown
    st.markdown("## \U0001f552 When will it happen?")
    st.caption("Likely windows from Dasha support plus a Jupiter transit trigger. "
               "Tendencies, not guarantees.")
    _c1, _c2 = st.columns([2, 1])
    with _c1:
        _picked = st.multiselect("Events", list(EVENTS), default=list(EVENTS)[:4], key="evt_pick")
    with _c2:
        _yrs = st.slider("Look ahead (years)", 3, 30, 10, key="evt_years")
    if _picked:
        _res = build_event_timing(compute_chart(_pb), horizon_years=_yrs, events=_picked)
        for _ev in _res["events"]:
            with st.container(border=True):
                st.markdown(f"**{_ev['event']}** \u2014 {_ev['blurb']}")
                st.write(_ev["summary"])
                for _w in _ev["windows"]:
                    st.markdown(f"- **{_w['label']}** \u00b7 {_w['period']} "
                                f"({_w['dasha_text']}) \u00b7 window: {_w['window_text']}"
                                + (f" \u00b7 **sharpest: {_w['narrow_text']}**" if _w["narrow_text"] else ""))
        st.download_button("Download event timing", event_timing_markdown(_res),
                           file_name="event_timing.md", key="evt_dl")

# ---- Doshas & remedies ------------------------------------------------------
if _pb is not None:
    from astro.doshas import detect_doshas, doshas_markdown
    st.markdown("## \U0001f9ff Doshas & remedies")
    st.caption("Each finding names the chart fact behind it. A dosha is a tendency to manage, not a fate.")
    _dres = detect_doshas(compute_chart(_pb))
    if not _dres["doshas"]:
        st.success("None of the six common doshas are present in this chart.")
    for _d in _dres["doshas"]:
        with st.container(border=True):
            st.markdown(f"**{_d['name']} dosha** \u2014 {_d['strength']}")
            st.write(_d["detail"])
            st.caption(f"Tends to affect: {_d['affects']}")
            st.markdown("**Remedies**\n" + "\n".join(f"- {r}" for r in _d["remedies"]))
    if _dres["clear"]:
        st.caption("Not found: " + ", ".join(_dres["clear"]))
    st.download_button("Download doshas & remedies", doshas_markdown(_dres),
                       file_name="doshas.md", key="dosha_dl")

# ---- Weak-planet remedies ---------------------------------------------------
if _pb is not None:
    from astro.planet_remedies import weak_planet_remedies
    _weak = weak_planet_remedies(compute_chart(_pb))
    if _weak:
        st.markdown("## \U0001fa90 Weak planets & what to do")
        st.caption("Practices tied to the specific weakness. No gemstones needed.")
        for _r in _weak:
            with st.container(border=True):
                st.markdown(f"**{_r['issue']}**")
                st.caption("Touches: " + ", ".join(_r["areas"]))
                if _r["note"]:
                    st.write(_r["note"])
                st.markdown(f"- Mantra: {_r['mantra']}\n- Charity: {_r['charity']}")
