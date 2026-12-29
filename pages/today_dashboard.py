"""Today for You — personalised daily dashboard for a saved/entered chart."""

from __future__ import annotations

from datetime import date, datetime, time

import streamlit as st

from astro.clock import browser_tz
from astro.clock import user_today
from astro.location_ui import place_ready
from astro import geo
from astro import persistence
from astro.active_chart import active_options, is_active_choice, get_active_birth
from astro.chart_engine import BirthData, compute_chart
from astro.daily_dashboard import build_dashboard

st.set_page_config(page_title="Today for You", page_icon="\U0001f31e", layout="wide")

st.markdown(
    """
    <style>
      .chip-ok {background:var(--green);color:var(--on-status);padding:3px 12px;border-radius:999px;font-size:13px;}
      .chip-mix {background:var(--amber);color:var(--on-status);padding:3px 12px;border-radius:999px;font-size:13px;}
      .chip-bad {background:var(--red);color:var(--on-status);padding:3px 12px;border-radius:999px;font-size:13px;}
      .win {display:inline-block; background:color-mix(in srgb, var(--green) 12%, transparent);
             border:1px solid color-mix(in srgb, var(--green) 35%, transparent); border-radius:999px;
             padding:3px 12px; margin:3px 4px 0 0; font-size:13px;}
      .bad {display:inline-block; background:color-mix(in srgb, var(--red) 12%, transparent);
             border:1px solid color-mix(in srgb, var(--red) 35%, transparent); border-radius:999px;
             padding:3px 12px; margin:3px 4px 0 0; font-size:13px;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("# \U0001f31e Today for You")
st.caption(
    "Personalised daily guidance \u00b7 your Panchang, Tarabala & Chandrabala, "
    "auspicious windows, Dasha & transits \u00b7 Rishikesh tradition"
)

_CHIP = {"Auspicious": "chip-ok", "Workable": "chip-mix", "Avoid": "chip-bad"}


# ---------------------------------------------------------------------------
# Whose day? — saved chart or manual birth entry
# ---------------------------------------------------------------------------
st.markdown("### Whose day?")
saved = persistence.list_charts()
options = active_options() + ["Enter birth details"] + [f"{c['name']} — {c['summary']}" for c in saved]
choice = st.selectbox("Chart", options, key="td_choice")

birth = None
if is_active_choice(choice):
    birth = get_active_birth()
elif choice == "Enter birth details":
    with st.expander("Birth details", expanded=True):
        name = st.text_input("Name", key="td_name", placeholder="Your name")
        c1, c2 = st.columns(2)
        with c1:
            b_date = st.date_input("Date of birth", value=date(1990, 1, 1),
                                   min_value=date(1800, 1, 1), max_value=date(2100, 12, 31),
                                   key="td_bdate")
        with c2:
            b_time = st.time_input("Time of birth", value=time(12, 0), step=60, key="td_btime")
        st.caption("Birth place")
        from astro.location_ui import render_location_picker
        blat, blon, bplace, btz_name, btz_manual = render_location_picker(
            "td_b", place_label="Birth place", mode_label="Birth location",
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

# ---------------------------------------------------------------------------
# Day & location
# ---------------------------------------------------------------------------
d1, d2 = st.columns([1, 2])
with d1:
    target = st.date_input("Day to check", value=user_today(),
                           min_value=date(1900, 1, 1), max_value=date(2100, 12, 31),
                           key="td_target")
with d2:
    default_place = birth.place if (birth and birth.place in geo.PLACE_NAMES) else geo.default_city(browser_tz())
    from astro.location_ui import render_location_picker
    lat, lon, place, tz_name, tz_manual = render_location_picker(
        "td_loc", place_label="Place", mode_label="Today's location",
        default_city=default_place, at_dt=datetime.combine(target, time(12, 0)),
    )

if st.button("Show my day", type="primary", use_container_width=True,
                 disabled=choice == "Enter birth details" and not place_ready("td_b")):
    if tz_name:
        tz_off = geo.tz_offset_hours(tz_name, datetime.combine(target, time(12, 0)))
    else:
        tz_off = tz_manual
    chart = compute_chart(birth)
    st.session_state["dashboard"] = build_dashboard(chart, target, lat, lon, tz_off, place)

db = st.session_state.get("dashboard")
if not db:
    st.info("Pick a chart, a day and your location, then click **Show my day**.")
    st.stop()

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown(
    f"<div class='pcard'>"
    f"<span class='{_CHIP[db['verdict']]}'>{db['verdict']} · {db['score']:.0f}%</span> "
    f"<b style='color:var(--primary-soft);font-size:20px'>&nbsp;{db['name']}</b>"
    f"<div style='margin-top:8px;font-size:16px'>{db['headline']}</div>"
    f"<div style='margin-top:6px;color:var(--muted)'>{db['date'].strftime('%A, %d %b %Y')} · "
    f"{db['weekday']} · {db['place']}</div>"
    f"</div>",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------------
wc1, wc2 = st.columns(2)
with wc1:
    st.markdown("#### \u2705 Good windows today")
    if db["good_windows"]:
        chips = "".join(
            f"<span class='win'>{w['name']}: {w['start']}–{w['end']}</span>"
            for w in db["good_windows"]
        )
        st.markdown(chips, unsafe_allow_html=True)
    else:
        st.markdown("_No clearly auspicious window today._")
    ab = db["panchang"]["abhijit"]
    st.caption(f"Abhijit Muhurta: {ab['start']}–{ab['end']} · "
               f"Brahma Muhurta: {db['panchang']['brahma_muhurta']['start']}–"
               f"{db['panchang']['brahma_muhurta']['end']}")
with wc2:
    st.markdown("#### \u26d4 Avoid these windows")
    chips = "".join(
        f"<span class='bad'>{w['name']}: {w['start']}–{w['end']}</span>"
        for w in db["avoid_windows"]
    )
    st.markdown(chips, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Panchang + personal notes
# ---------------------------------------------------------------------------
p = db["panchang"]
st.markdown("#### Today's Panchang")
st.markdown(
    f"Tithi **{p['tithi']}** · Nakshatra **{p['nakshatra']}** · Yoga **{p['yoga']}** · "
    f"Karana **{p['karana']}**  \nSunrise {p['sunrise']} · Sunset {p['sunset']}"
)

st.markdown("#### Why this score")
for note in db["positives"]:
    st.markdown(f"- {note}")
if db["warnings"]:
    for w in db["warnings"]:
        st.warning(w)

# ---------------------------------------------------------------------------
# Timing (Dasha + transits)
# ---------------------------------------------------------------------------
st.markdown("#### Where you are (timing)")
st.markdown(db["dasha"]["line"])
st.markdown(f"- {db['sade_sati']['note']}")
st.markdown(f"- {db['guru_gochar']}")

st.caption(
    f"Personalised for Janma Nakshatra {db['janma_nakshatra']} · Moon sign {db['moon_sign']}. "
    "Rishikesh tradition · for reflection and guidance."
)
