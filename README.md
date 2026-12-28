# Jyotish Darshan — Vedic Horoscope Interpretation

A free, offline Vedic astrology (Jyotish) application that builds a birth
chart and walks through the classical **12-step interpretation framework**
across three phases: construction, evaluation and synthesis. It implements
sidereal calculation (Lahiri Ayanamsha), planetary strengths, Graha Drishti
(aspects), the Navamsha (D-9) divisional chart, the Vimshottari Dasha timing
system, Sade Sati detection, and "Do No Harm" remedial measures.

Built with Python + Streamlit + Swiss Ephemeris (`pyswisseph`) — no paid
APIs, no network dependency for the core calculations.

## Features

| Build step | Module | What it does |
|---|---|---|
| 1. Chart engine | `astro/chart_engine.py` | Sidereal planetary longitudes, Lagna, signs & whole-sign houses |
| 2. Chart layout | `astro/chart_layout.py` | South / North Indian placement logic |
| 3. Strength rules | `astro/strength_calc.py`, `astro/reference.py` | Dignity scoring (exalted/own/friend/enemy/debilitated) |
| 4. Navamsha (D-9) | `astro/chart_engine.py` | D-9 placements + Vargottama detection |
| 5. Dasha engine | `astro/dasha_calc.py` | Vimshottari Mahadasha/Antardasha + Sade Sati |
| 6. 12-step wizard | `app.py` | Three-phase Streamlit UI |
| 7. Report | `astro/report.py` | Markdown + PDF auto-generated report |
| 8. Viewer | `astro/viewer.py` | SVG chart wheel/grid with hover tooltips |
| 9. Persistence | `astro/persistence.py` | Save / load / compare charts, private to each session |
| 10. Panchang | `astro/panchang.py`, `pages/1_Panchang.py` | Daily ऋषिकेश पंचांग (Tithi, Nakshatra, Yoga, Karana, muhurtas, Choghadiya) |
| 11. Prediction | `astro/prediction.py`, `pages/2_Prediction.py` | Personal predictions from name + birth date/time/place + Panchang at birth |

Interpretation logic (functional benefic/malefic, house-by-house judging,
repeating-pattern detection, remedies) lives in `astro/interpret.py`.

Additional layers:

- **Sarvashtakavarga** (`astro/ashtakavarga.py`) — the classical bindu
  point system (337 total, ~28 average per house) used to gauge the "muscle"
  of each house (30+ auspicious / 25–30 stable / below 25 challenging). It is
  woven into the house verdicts, the plain-language "peak area" insight, and
  the report.
- **The Witness** (`astro/wisdom.py`) — a contemplative Advaita Vedanta layer
  inspired by the Ashtavakra Gita: each Navagraha is shown both as an actor in
  the dream (Maya) and from the perspective of the Drashta (the Witness), with
  core verses and the soul's Aries→Pisces journey. The chart is a map to be
  used and then transcended.
- Dignity scoring also honours **Moolatrikona** degree-ranges and reports each
  planet's **Naisargika Bala** (natural strength in virupas).

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Open **Panchang** from the sidebar (multipage app) for the daily Rishikesh almanac — no birth chart needed.

Then enter birth **date, time and place** in the sidebar and click
**Calculate Chart**. Birth-time accuracy is mission-critical for the
Ascendant.

### Telegram alerts (optional)

Get a short Telegram message when a Timing scan or reading finishes.

1. Create a bot with [@BotFather](https://t.me/BotFather) (`/newbot`) and copy the token.
2. Start a chat with your bot, then get your numeric **chat ID** (e.g. via `@userinfobot`).
3. Copy `.streamlit/secrets.toml.example` → `.streamlit/secrets.toml` and fill in values  
   (or paste the same block into Streamlit Cloud → **Settings → Secrets**).
4. Open **Telegram Alerts** in the sidebar, enable alerts, click **Send test alert**.
5. Run **Timing Summary** or **Horoscope & Reading** — you’ll get one alert per scan per session.

If Telegram is not configured, the app works as before (silent no-op).

## Test

```bash
python tests/test_engine.py
```

## How the interpretation works

- **Phase 1 — Construction:** gather birth data, compute sidereal positions,
  determine the Ascendant, render the chart (South/North Indian, D-1/D-9),
  and pick your focus (health, career, marriage, etc.).
- **Phase 2 — Evaluation:** overall foundation score, each planet's dignity
  and functional nature, a house-by-house verdict from ruler + occupants +
  aspects, and a "repeating patterns" panel that raises confidence when
  several independent indicators agree.
- **Phase 3 — Synthesis:** a written reading tailored to your focus, the
  current Vimshottari Dasha, and remedial measures gated by the "Do No Harm"
  rule, plus a downloadable Markdown/PDF report.

## Notes & disclaimer

- Uses the built-in Moshier ephemeris model (arc-second accuracy, no data
  files needed).
- The Swiss Ephemeris binding is [`pysweph`](https://pypi.org/project/pysweph/),
  the maintained fork of `pyswisseph` (same `import swisseph` API) which ships
  wheels for current Python versions. The code also runs on the original
  `pyswisseph` if you prefer.
- Rahu is the **Mean Node**; Ketu is exactly opposite.
- This tool is for education and self-reflection, in the spirit of Jyotish
  as a lamp for insight — not deterministic fate.

## Licence

Copyright (C) 2026 ZINGYRAJEEV

This program is free software under the GNU Affero General Public License,
version 3 or (at your option) any later version. It comes with no warranty.
See [LICENSE](LICENSE). It uses the Swiss Ephemeris, which is used here under
its AGPL option.
