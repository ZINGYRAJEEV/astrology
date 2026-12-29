"""Yoga Detector — classical planetary combinations in the birth chart."""

from __future__ import annotations

from datetime import date, datetime, time

import streamlit as st

from astro.location_ui import place_ready
from astro import geo
from astro import persistence
from astro.active_chart import active_options, is_active_choice, get_active_birth
from astro.chart_engine import BirthData, compute_chart
from astro.journey import render_page_summary
from astro.yogas import detect_yogas, yogas_markdown

st.set_page_config(page_title="Yoga Detector", page_icon="\U0001f9ff", layout="wide")

st.markdown(
    """
    <style>
      .benefic {border-left:4px solid var(--green);}
      .malefic {border-left:4px solid var(--red);}
      .mixed {border-left:4px solid var(--amber);}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("# \U0001f9ff Yoga Detector")
st.caption(
    "Classical yogas in your chart — Pancha Mahapurusha, Raj, Dhana, Gaja Kesari, "
    "Vipreet Raja, Neecha Bhanga and more \u00b7 Lahiri sidereal"
)


st.markdown("### Whose chart?")
saved = persistence.list_charts()
options = active_options() + ["Enter birth details"] + [f"{c['name']} — {c['summary']}" for c in saved]
choice = st.selectbox("Chart", options, key="yg_choice")

birth = None
if is_active_choice(choice):
    birth = get_active_birth()
elif choice == "Enter birth details":
    with st.expander("Birth details", expanded=True):
        name = st.text_input("Name", key="yg_name", placeholder="Your name")
        c1, c2 = st.columns(2)
        with c1:
            b_date = st.date_input("Date of birth", value=date(1990, 1, 1),
                                   min_value=date(1800, 1, 1), max_value=date(2100, 12, 31),
                                   key="yg_bdate")
        with c2:
            b_time = st.time_input("Time of birth", value=time(12, 0), step=60, key="yg_btime")
        from astro.location_ui import render_location_picker
        blat, blon, bplace, btz_name, btz_manual = render_location_picker(
            "yg_b", place_label="Birth place", mode_label="Birth location",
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

if st.button("Detect yogas", type="primary", use_container_width=True,
                 disabled=choice == "Enter birth details" and not place_ready("yg_b")):
    st.session_state["yg_birth"] = birth

if "yg_birth" not in st.session_state:
    st.info("Pick a chart, then click **Detect yogas**.")
    st.markdown(
        """
        ### What this finds
        - **Pancha Mahapurusha** — Ruchaka, Bhadra, Hamsa, Malavya, Sasha
        - **Raj Yogas** — kendra-trikona lord unions (incl. Dharma-Karmadhipati)
        - **Dhana Yogas** — wealth-house lord unions
        - **Lunar yogas** — Gaja Kesari, Sunapha, Anapha, Durudhara, Kemadruma
        - **Vipreet Raja** — Harsha, Sarala, Vimala (adversity into rise)
        - **Neecha Bhanga Raja Yoga** — a cancelled debility that becomes strength
        """
    )
    st.stop()

chart = compute_chart(st.session_state["yg_birth"])
render_page_summary(chart.birth, (3, 7), "Your planets, strengths and challenges", "yg_sum")
yogas = detect_yogas(chart)
name = chart.birth.name or "Native"

benefics = [y for y in yogas if y["tone"] == "benefic"]
others = [y for y in yogas if y["tone"] != "benefic"]

st.markdown(f"## {name} — {len(yogas)} yoga(s) found")
st.caption(f"Lagna {chart.lagna_sign} · Moon in {chart.planets['Moon'].sign}")

if not yogas:
    st.info("No major classical yogas detected in this chart. "
            "Everyday charts often have few named yogas — strength still comes from "
            "well-placed house lords (see Horoscope & Reading → Evaluation).")
    st.stop()

# Group by category.
by_cat = {}
for y in yogas:
    by_cat.setdefault(y["category"], []).append(y)

for cat, items in by_cat.items():
    st.markdown(f"### {cat}")
    for y in items:
        st.markdown(
            f"<div class='pcard {y['tone']}'>"
            f"<b style='color:var(--primary-soft);font-size:16px'>{y['name']}</b>"
            f"<div style='margin-top:4px'>{y['detail']}</div></div>",
            unsafe_allow_html=True,
        )

st.download_button(
    "Download yoga report (Markdown)",
    yogas_markdown(yogas, name),
    file_name=f"yogas_{name.replace(' ', '_')}.md",
    mime="text/markdown",
    use_container_width=True,
)

st.caption(
    "Yogas describe potentials, not certainties — their results unfold through Dasha "
    "and transits. Rishikesh tradition · for reflection and guidance."
)
