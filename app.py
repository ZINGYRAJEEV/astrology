"""Jyotish Darshan — navigation entrypoint.

Pages are grouped by what the visitor is trying to do. Every page keeps its
own URL, so existing bookmarks continue to work.
"""

import streamlit as st

from astro.theme import apply_theme
from astro.active_chart import render_sidebar_chip


def _page(path, title, icon, default=False):
    return st.Page(path, title=title, icon=icon, default=default)


MAIN = [
    _page("pages/horoscope.py", "Reading", "\u2728", default=True),
    _page("pages/today_dashboard.py", "Today", "\U0001f31e"),
    _page("pages/horoscope_matching.py", "Matching", "\U0001f491"),
]

MORE = {
    "Daily & calendar": [
        _page("pages/daily_panchang.py", "Daily Panchang", "\U0001f4c5"),
        _page("pages/festival_calendar.py", "Festivals & Vrats", "\U0001fa94"),
        _page("pages/muhurta_finder.py", "Muhurta Finder", "\U0001f550"),
    ],
    "Predictions & timing": [
        _page("pages/life_prediction.py", "Life Prediction", "\U0001f52e"),
        _page("pages/timing_summary.py", "Timing Summary", "\U0001f4c8"),
        _page("pages/transits_timing.py", "Transits & Timing", "\U0001fa90"),
        _page("pages/varshaphal.py", "Varshaphal (Annual)", "\U0001f382"),
    ],
    "Explore your chart": [
        _page("pages/divisional_charts.py", "Divisional Charts", "\U0001f9e9"),
        _page("pages/yoga_detector.py", "Yoga Detector", "\U0001f9ff"),
        _page("pages/combinations.py", "Planetary Combinations", "\U0001fa90"),
        _page("pages/sahams.py", "Sahams", "\U0001f3af"),
    ],
    "Questions & more": [
        _page("pages/prashna.py", "Prashna (Horary)", "\u2753"),
        _page("pages/ai_future.py", "AI & Tech Themes", "\U0001f916"),
        _page("pages/numerology.py", "Numerology", "\U0001f522"),
        _page("pages/telegram_alerts.py", "Telegram Alerts", "\U0001f4f1"),
    ],
}

# Streamlit's own menu lists every page at once, so draw a shorter one.
pg = st.navigation(MAIN + [p for group in MORE.values() for p in group], position="hidden")
with st.sidebar:
    for page in MAIN:
        st.page_link(page)
    with st.expander("More tools", expanded=any(pg in group for group in MORE.values())):
        for heading, group in MORE.items():
            st.caption(heading)
            for page in group:
                st.page_link(page)
apply_theme()
render_sidebar_chip()
st.sidebar.caption(
    "Free software under the AGPL-3.0 · "
    "[Source code](https://github.com/ZINGYRAJEEV/astrology)"
)
pg.run()
