"""Shared visual theme for every page (single source of truth).

Design decisions:
- Dark indigo + gold identity is kept; surfaces are solid (no blur/gradient text).
- System font stacks only: nothing is fetched from the network, so the app
  renders identically offline.
- Body/muted text meets WCAG AA on the page background (>= 4.5:1).
- Hover never carries information; hover "lift" animation is removed and
  motion is disabled for users who prefer reduced motion.
- Narrow screens: columns stack, tables/charts scroll inside their own box.
"""

from __future__ import annotations

import streamlit as st

THEME_CSS = """
<style>
:root {
  --gold:#a78bfa; --gold-soft:#e4defe; --ink:#f1f5f9; --muted:#a3b0c6;
  --bg:#0b0f19; --surface:#121826; --surface-2:#1a2236;
  --border:#263149; --green:#4ade80; --red:#fb7185; --amber:#fbbf24;
  --radius:14px;
  --serif: Inter, system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  --sans: Inter, system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}

.stApp, [data-testid="stAppViewContainer"] {
  background: radial-gradient(900px 420px at 85% -10%, rgba(167,139,250,.14), transparent 70%), var(--bg); color: var(--ink); font-family: var(--sans);
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] { background: #0e1322; border-right: 1px solid var(--border); }
[data-testid="stSidebar"] * { color: var(--ink); }

.stApp p, .stApp li, .stApp label, .stMarkdown,
[data-testid="stMarkdownContainer"] { color: var(--ink); line-height: 1.6; }
[data-testid="stCaptionContainer"], .stCaption { color: var(--muted) !important; }
h1, h2, h3, h4 { font-family: var(--sans) !important; color: #fff !important;
                 font-weight: 700; letter-spacing: -.01em; }

/* Visible keyboard focus everywhere. */
:focus-visible { outline: 3px solid var(--gold) !important; outline-offset: 2px !important; }

/* Tabs: a scrollable row so seven tabs never clip on a phone. */
[data-baseweb="tab-list"] {
  gap: 4px; background: var(--surface); padding: 4px; border-radius: var(--radius);
  border: 1px solid var(--border); overflow-x: auto; flex-wrap: nowrap;
}
button[data-baseweb="tab"] {
  background: transparent; border-radius: 8px; padding: 8px 14px;
  color: var(--muted); font-weight: 600; white-space: nowrap; min-height: 44px;
}
button[data-baseweb="tab"][aria-selected="true"] {
  background: var(--surface-2); color: var(--gold-soft) !important;
  box-shadow: inset 0 -3px 0 var(--gold);
}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { background: transparent !important; }

/* Buttons (44px touch target). */
.stButton > button, .stDownloadButton > button, .stLinkButton > a {
  border-radius: 10px; border: 1px solid var(--border); background: var(--surface);
  color: var(--ink); font-weight: 600; min-height: 44px;
}
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--gold); color: var(--gold-soft); }
.stButton > button[kind="primary"] { background: var(--gold); color: #0b0f19; border: 1px solid var(--gold); }
.stButton > button[kind="primary"]:hover { background: var(--gold-soft); color: #0b0f19; }

[data-baseweb="input"], [data-baseweb="select"] > div,
.stDateInput input, .stTimeInput input { border-radius: 10px !important; }
[data-testid="stExpander"] { border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); }
[data-testid="stDataFrame"] { border-radius: 10px; overflow: auto; }
[data-testid="stPlotlyChart"], [data-testid="stImage"], .stSvg { max-width: 100%; overflow-x: auto; }

/* Page links in the main area look like secondary buttons. */
[data-testid="stMain"] [data-testid="stPageLink-NavLink"], .main [data-testid="stPageLink-NavLink"] {
  border: 1px solid var(--border); background: var(--surface); border-radius: 10px;
  min-height: 44px; justify-content: center; padding: 8px 16px;
}
[data-testid="stMain"] [data-testid="stPageLink-NavLink"]:hover { border-color: var(--gold); }

/* Components shared by the pages. */
.card, .pcard, .feature {
  background: linear-gradient(180deg, var(--surface-2), var(--surface)); border: 1px solid var(--border);
  border-radius: var(--radius); padding: 16px 20px; margin-bottom: 12px; color: var(--ink);
}
.pill { display:inline-block; padding:3px 12px; border-radius:999px; font-size:13px; margin:2px;
        background: var(--surface-2); border:1px solid var(--border); color: var(--ink); }
.subtle, .psub { color: var(--muted); font-size: 14px; }
.verdict-Supported { color: var(--green); font-weight: 700; }
.verdict-Challenged { color: var(--red); font-weight: 700; }
.verdict-Mixed { color: var(--amber); font-weight: 700; }
.card b { color: #fff; }
.metric-big { font-size: 34px; font-weight: 700; font-family: var(--serif); color: var(--gold); }
.feature .num { font-family: var(--serif); font-size: 30px; color: var(--gold); }
.feature h4 { margin: .2rem 0 .4rem 0; }
.hero-title, .page-title, .phero {
  font-family: var(--serif); font-weight: 700; color: #fff; line-height: 1.1; margin: 0;
}
.hero-title { font-size: clamp(34px, 6vw, 58px); letter-spacing: -.03em; color: #fff; }
.page-title { font-size: clamp(26px, 4vw, 38px); }
.phero { font-size: clamp(30px, 5vw, 46px); }
.hero-sub { color: var(--muted); font-size: 18px; margin-top: 10px; max-width: 680px; }
.eyebrow { font-size: 12px; letter-spacing: 2px; font-weight: 600; color: var(--muted); text-transform: uppercase; }
.notice { border-left: 4px solid var(--amber); background: var(--surface); padding: 10px 14px;
          border-radius: 8px; color: var(--ink); font-size: 14px; }
.plimb { font-size: 22px; font-weight: 700; color: var(--gold-soft); font-family: var(--serif); }
.inausp { border-color: #fb7185 !important; }
.ausp { border-color: #4ade80 !important; }
hr { border-color: var(--border); }

/* Phones and small tablets: stack columns in reading order, tighten padding. */
@media (max-width: 768px) {
  [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  [data-testid="stHorizontalBlock"] > [data-testid="column"] {
    min-width: min(100%, 280px) !important; flex: 1 1 100% !important;
  }
  .block-container { padding: 1.2rem 1rem 3rem !important; }
  .hero-sub { font-size: 16px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
"""


def apply_theme() -> None:
    """Inject the shared stylesheet. Call once from the navigation entrypoint."""
    st.markdown(THEME_CSS, unsafe_allow_html=True)
