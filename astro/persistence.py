"""Saved charts, private to each visitor's session.

Users can save birth data, reload charts and compare them. Charts live in
Streamlit session state, so no visitor can see or delete another's, and
nothing is written to the server's disk. They are lost when the session ends.

We keep only the raw birth inputs; charts are recomputed on load so results
always reflect the latest engine logic.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from typing import List, Optional

import streamlit as st

from .chart_engine import BirthData

_KEY = "_saved_charts"


def _store() -> dict:
    """This session's saved charts, keyed by chart id."""
    return st.session_state.setdefault(_KEY, {})


def save_chart(birth: BirthData) -> int:
    store = _store()
    chart_id = max(store, default=0) + 1
    store[chart_id] = {
        "name": birth.name or "Unnamed",
        "birth": asdict(birth),
        "created_at": datetime.now().isoformat(),
    }
    return chart_id


def list_charts() -> List[dict]:
    out = []
    # Newest first; ids increase with each save.
    for chart_id, rec in sorted(_store().items(), reverse=True):
        b = dict(rec["birth"])
        out.append({
            "id": chart_id,
            "name": rec["name"],
            "created_at": rec["created_at"],
            "summary": f"{b['day']:02d}/{b['month']:02d}/{b['year']} {b['hour']:02d}:{b['minute']:02d} - {b.get('place','')}",
            "birth": b,
        })
    return out


def load_birth(chart_id: int) -> Optional[BirthData]:
    rec = _store().get(chart_id)
    return BirthData(**rec["birth"]) if rec else None


def delete_chart(chart_id: int) -> None:
    _store().pop(chart_id, None)
