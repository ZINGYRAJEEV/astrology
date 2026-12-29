"""The visitor's time, not the server's.

The hosted server runs on its own clock (UTC), so ``date.today()`` and
``datetime.now()`` are wrong for almost everyone. Use these instead.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Optional

import pytz
import streamlit as st

DEFAULT_TZ = "Asia/Kolkata"
# Names some browsers still report.
_ALIASES = {"Asia/Calcutta": "Asia/Kolkata", "Asia/Katmandu": "Asia/Kathmandu"}


def browser_tz() -> str:
    """The visitor's IANA time zone, or India's if the browser does not say."""
    try:
        name = st.context.timezone
        name = _ALIASES.get(name, name)
        pytz.timezone(name)
        return name
    except Exception:
        return DEFAULT_TZ


def now_at(tz_name: Optional[str] = None, offset_hours: Optional[float] = None) -> datetime:
    """Wall-clock time now (naive) in a named zone, or at a fixed UTC offset."""
    if tz_name is None and offset_hours is not None:
        utc = datetime.now(timezone.utc).replace(tzinfo=None)
        return utc + timedelta(hours=offset_hours)
    return datetime.now(pytz.timezone(tz_name or browser_tz())).replace(tzinfo=None)


def user_now() -> datetime:
    return now_at()


def user_today() -> date:
    return user_now().date()
