"""Does the Marriage event-timing logic beat chance?

For each person: ask the engine, from a random 0.5-5.5 years before their real first marriage,
for windows over a 6-year horizon, and check whether the real date falls inside.
Chance baseline = the same windows tested against random dates in the same horizon
(so wide windows get no free credit).

Input CSV: id,year,month,day,hour,minute,tz_offset,latitude,longitude,event_year,event_month,event_day
  --chandra   birth time unknown: noon chart, Moon sign used as Lagna (only
              Moon-based logic - dasha and transit - is meaningful then).
  --fetch N   build the CSV from Wikidata (CC0): day-precise birth + first marriage.

    python tools/event_timing_test.py --fetch 300 --out people.csv
    python tools/event_timing_test.py --csv people.csv --chandra
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import os
import random
import sys
import urllib.parse
import urllib.request
import warnings
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
warnings.filterwarnings("ignore")

from astro import reference as ref  # noqa: E402
from astro.chart_engine import BirthData, compute_chart  # noqa: E402
from astro.event_timing import build_event_timing  # noqa: E402

HORIZON = 6
QUERY = """SELECT ?p ?dob ?lat ?lon ?m WHERE {
  ?p wdt:P31 wd:Q5; p:P569/psv:P569 ?dv; p:P26 ?sp; wdt:P19 ?pl .
  ?dv wikibase:timeValue ?dob; wikibase:timePrecision 11 .
  ?sp pq:P580 ?m . ?sp pqv:P580 ?mv . ?mv wikibase:timePrecision 11 .
  ?pl wdt:P625 ?c . BIND(geof:latitude(?c) AS ?lat) BIND(geof:longitude(?c) AS ?lon)
  FILTER(YEAR(?dob) > 1900 && YEAR(?dob) < 1990)
} LIMIT %d"""


def fetch(n: int, out: str) -> int:
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
        {"query": QUERY % (n * 4), "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": "astro-event-test/0.1"})
    rows = json.load(urllib.request.urlopen(req, timeout=120))["results"]["bindings"]
    first = {}
    for r in rows:
        k = r["p"]["value"]
        m = r["m"]["value"][:10]
        if k not in first or m < first[k]["m"]:
            first[k] = {"dob": r["dob"]["value"][:10], "m": m,
                        "lat": float(r["lat"]["value"]), "lon": float(r["lon"]["value"])}
    n_ok = 0
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("id,year,month,day,hour,minute,tz_offset,latitude,longitude,event_year,event_month,event_day".split(","))
        for k, v in first.items():
            try:
                b = datetime.fromisoformat(v["dob"]); e = datetime.fromisoformat(v["m"])
            except ValueError:
                continue
            if not 18 <= (e - b).days / 365.25 <= 60:
                continue
            w.writerow([k.rsplit("/", 1)[-1], b.year, b.month, b.day, 12, 0,
                        round(v["lon"] / 15, 2), round(v["lat"], 3), round(v["lon"], 3),
                        e.year, e.month, e.day])
            n_ok += 1
            if n_ok >= n:
                break
    return n_ok


def chandra(chart):
    """Re-house the chart with the Moon sign as Lagna."""
    c = copy.deepcopy(chart)
    li = c.planets["Moon"].sign_index
    c.lagna_sign_index = li
    c.lagna_sign = ref.SIGNS[li]
    c.house_signs = {h: ref.SIGNS[(li + h - 1) % 12] for h in range(1, 13)}
    for p in c.planets.values():
        p.house = (p.sign_index - li) % 12 + 1
    return c


def run(path: str, use_chandra: bool, draws: int, seed: int) -> None:
    rnd = random.Random(seed)
    rows = list(csv.DictReader(open(path)))
    levels = {"dasha period": 0.0, "transit window": 0.0, "sharpest sub-period": 0.0}
    hits = dict.fromkeys(levels, 0)
    expect = dict.fromkeys(levels, 0.0)
    n = 0
    for r in rows:
        try:
            b = BirthData(name="x", year=int(r["year"]), month=int(r["month"]), day=int(r["day"]),
                          hour=int(r["hour"]), minute=int(r["minute"]),
                          latitude=float(r["latitude"]), longitude=float(r["longitude"]),
                          tz_offset=float(r["tz_offset"]), place="x")
            ev = datetime(int(r["event_year"]), int(r["event_month"]), int(r["event_day"]))
            chart = compute_chart(b)
            if use_chandra:
                chart = chandra(chart)
            lead = rnd.uniform(0.5, HORIZON - 0.5)  # event lands anywhere in the horizon
            start = ev - timedelta(days=365.25 * lead)
            res = build_event_timing(chart, when=start, horizon_years=HORIZON, events=["Marriage"])
        except Exception:
            continue
        ws = res["events"][0]["windows"]
        spans = {
            "dasha period": [(w["dasha_start"], w["dasha_end"]) for w in ws],
            "transit window": [(w["window_start"], w["window_end"]) for w in ws if w["window_start"]],
            "sharpest sub-period": [(w["narrow_start"], w["narrow_end"]) for w in ws if w["narrow_start"]],
        }
        end = start + timedelta(days=365.25 * HORIZON)
        span_days = (end - start).days
        for k, sp in spans.items():
            hits[k] += any(a <= ev <= b_ for a, b_ in sp)
            rd = 0
            for _ in range(draws):
                d = start + timedelta(days=rnd.random() * span_days)
                rd += any(a <= d <= b_ for a, b_ in sp)
            expect[k] += rd / draws
        n += 1
    print(f"people tested: {n}  (random lead 0.5-5.5y, horizon {HORIZON}y, Chandra-lagna={use_chandra})")
    if not n:
        return
    import math
    for k in levels:
        p0 = expect[k] / n
        h = hits[k]
        sd = math.sqrt(n * p0 * (1 - p0)) or 1
        z = (h - expect[k]) / sd
        print(f"{k:22s} hit {h/n:6.1%}  chance {p0:6.1%}  z={z:+.2f}")
    print("z > ~2 would be evidence of skill; near 0 means no better than chance.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv"); ap.add_argument("--fetch", type=int); ap.add_argument("--out", default="people.csv")
    ap.add_argument("--chandra", action="store_true"); ap.add_argument("--draws", type=int, default=100)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    if a.fetch:
        print("rows written:", fetch(a.fetch, a.out)); a.csv = a.csv or a.out
    if a.csv:
        run(a.csv, a.chandra, a.draws, a.seed)
