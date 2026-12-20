"""The visitor's *active chart*: calculate once, reuse on every page.

The Horoscope page stores the chart it computes in ``st.session_state["chart"]``.
This module exposes that chart's birth data to the other pages so they can
offer it as the first (default) choice instead of asking again, and renders a
small summary in the sidebar.
"""

from __future__ import annotations

from typing import List, Optional

import streamlit as st

from .chart_engine import BirthData

_PREFIX = "\u2605 Active chart: "


def get_active_birth() -> Optional[BirthData]:
    chart = st.session_state.get("chart")
    return getattr(chart, "birth", None)


def active_options() -> List[str]:
    """One-element list with the active-chart choice, or empty if none."""
    b = get_active_birth()
    if b is None:
        return []
    return [f"{_PREFIX}{b.name or 'Native'} \u2014 {b.day:02d}/{b.month:02d}/{b.year}, {b.place}"]


def is_active_choice(choice: str) -> bool:
    return isinstance(choice, str) and choice.startswith(_PREFIX)


def render_sidebar_chip() -> None:
    """Show who the app is currently calculating for, on every page."""
    b = get_active_birth()
    with st.sidebar:
        if b is None:
            st.markdown("**Your chart**")
            st.caption("Not set yet. Create it once on Horoscope & Reading and every page will use it.")
            st.page_link("pages/horoscope.py", label="Create your chart", icon="\u2728")
            return
        st.markdown("**Your chart**")
        st.markdown(f"{b.name or 'Native'}")
        st.caption(
            f"{b.day:02d}/{b.month:02d}/{b.year} \u00b7 {b.hour:02d}:{b.minute:02d} \u00b7 {b.place}"
        )
        st.page_link("pages/horoscope.py", label="Change chart", icon="\u270f\ufe0f")
