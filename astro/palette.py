"""Emerald Material 3 colours, light and dark (single source of truth).

HTML drawn in the page uses the CSS variables that ``theme.py`` builds from
these. Anything that cannot read CSS variables (Plotly, SVG in a frame) takes
the values from :func:`colors`.
"""

from __future__ import annotations

from typing import Dict

import streamlit as st

DARK: Dict[str, str] = {
    "bg": "#0a141e", "surface": "#142333", "surface-2": "#1b2e42", "border": "#293f53",
    "ink": "#dde6ee", "ink-strong": "#f5f9fc", "muted": "#a3b5c6",
    "primary": "#4ee0b3", "on-primary": "#03251b", "primary-soft": "#a4f0d6",
    "green": "#34d399", "amber": "#fbbf24", "red": "#f87171", "blue": "#7cc4f0",
    "on-status": "#0a141e",
}
LIGHT: Dict[str, str] = {
    "bg": "#f4f7f6", "surface": "#ffffff", "surface-2": "#e9f0ee", "border": "#c8d3d0",
    "ink": "#14211d", "ink-strong": "#07110e", "muted": "#475a55",
    "primary": "#006b54", "on-primary": "#ffffff", "primary-soft": "#00503f",
    "green": "#047857", "amber": "#b45309", "red": "#dc2626", "blue": "#00658a",
    "on-status": "#ffffff",
}

FONT_BODY = "'Plus Jakarta Sans', system-ui, sans-serif"
FONT_HEAD = "'Space Grotesk', system-ui, sans-serif"
FONT_MONO = "'JetBrains Mono', ui-monospace, monospace"


def mode() -> str:
    """``"light"`` or ``"dark"``, as the visitor's browser is showing."""
    try:
        return "light" if st.context.theme.type == "light" else "dark"
    except Exception:
        return "dark"


def colors() -> Dict[str, str]:
    return LIGHT if mode() == "light" else DARK


def alpha(hex_colour: str, opacity: float) -> str:
    """``rgba()`` form of a palette colour."""
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{opacity})"
