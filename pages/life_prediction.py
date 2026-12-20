"""Life Prediction — Hrishikesh Panchang birth chart + Panchang at birth."""

from __future__ import annotations

from datetime import date, datetime, time

import streamlit as st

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
      .pred-title {font-size:20px; color:#e4defe; font-weight:700;}
      .chip-ok {background:#6fcf97;color:#0b0e1a;padding:2px 10px;border-radius:999px;font-size:12px;}
      .chip-mix {background:#f2c94c;color:#0b0e1a;padding:2px 10px;border-radius:999px;font-size:12px;}
      .chip-bad {background:#ef6b6b;color:#0b0e1a;padding:2px 10px;border-radius:999px;font-size:12px;}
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
            )
            b_time = st.time_input("Time of birth", value=time(12, 0), step=60)
        with c2:
            intent = st.selectbox("Prediction focus", list(INTENT_HOUSES.keys()),
                                  index=len(INTENT_HOUSES) - 1)
        st.caption("Birth time accuracy is mission-critical for the Ascendant.")

        submitted = st.form_submit_button("Generate Prediction", type="primary", use_container_width=True)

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
