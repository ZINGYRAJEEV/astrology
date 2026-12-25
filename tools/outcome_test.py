"""Test whether the app's life-area scores separate a group of people from random births.

Input CSV columns (header required):
    id, group, year, month, day, hour, minute, tz_offset, latitude, longitude

For every person it builds K matched controls: same place, birth year and clock
time, random day of the year (so generation and clock-time clustering are held
fixed). It then compares each area score of the group with its controls using a
within-person permutation test, a bootstrap CI and the AUC.

Write your hypotheses down BEFORE running, and treat everything else as
exploratory: the printed Bonferroni threshold accounts for the number of tests.

    python tools/outcome_test.py --csv people.csv --controls 5

No data ships with this repository; supply your own file. Check the licence of
any database you use before analysing or sharing it.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import random
import sys
import warnings
from typing import Dict, List, Optional

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
warnings.filterwarnings("ignore")

from astro import friendly_report as fr  # noqa: E402
from astro import prediction_data as pd  # noqa: E402
from astro.chart_engine import BirthData, compute_chart  # noqa: E402
from astro.interpret import analyse_all_houses  # noqa: E402


def area_scores(year, month, day, row) -> Optional[Dict[str, int]]:
    try:
        b = BirthData(
            name="x", year=year, month=month, day=day,
            hour=int(row["hour"]), minute=int(row["minute"]),
            latitude=float(row["latitude"]), longitude=float(row["longitude"]),
            tz_offset=float(row["tz_offset"]), place="x",
        )
        houses = analyse_all_houses(compute_chart(b))
    except Exception:
        return None
    return {
        name: fr.format_house_section(name, h, houses[h], "")["score"]
        for name, h, _ in pd.LIFE_AREAS
    }


def build(rows: List[dict], controls: int, seed: int) -> Dict[str, List[np.ndarray]]:
    """Return {group: [matrix (n x areas)]} with column 0 = the person, rest = controls."""
    rng = random.Random(seed)
    out: Dict[str, List[dict]] = {}
    for r in rows:
        year = int(r["year"])
        s = area_scores(year, int(r["month"]), int(r["day"]), r)
        if not s:
            continue
        cs = []
        for _ in range(controls):
            d = dt.date(year, 1, 1) + dt.timedelta(days=rng.randrange(366 if year % 4 == 0 else 365))
            c = area_scores(d.year, d.month, d.day, r)
            if c:
                cs.append(c)
        if len(cs) == controls:
            out.setdefault(r["group"], []).append({"real": s, "ctrl": cs})
    return out


def compare(people: List[dict], perms: int, seed: int) -> List[dict]:
    from scipy import stats
    rng = np.random.default_rng(seed)
    results = []
    for area in people[0]["real"]:
        M = np.array([[p["real"][area]] + [c[area] for c in p["ctrl"]] for p in people], float)
        n, k = M.shape
        x, rest = M[:, 0], M[:, 1:]
        diff = x.mean() - rest.mean()
        idx = rng.integers(0, k, (perms, n))
        chosen = M[np.arange(n), idx]
        d = (chosen - (M.sum(1) - chosen) / (k - 1)).mean(1)
        p2 = (np.sum(np.abs(d) >= abs(diff)) + 1) / (perms + 1)
        boots = [M[i, 0].mean() - M[i, 1:].mean() for i in (rng.integers(0, n, n) for _ in range(500))]
        lo, hi = np.percentile(boots, [2.5, 97.5])
        auc = stats.mannwhitneyu(x, rest.ravel()).statistic / (x.size * rest.size)
        results.append(dict(area=area, n=n, mean_group=x.mean(), mean_ctrl=rest.mean(),
                            diff=diff, lo=lo, hi=hi, auc=auc, p=p2))
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--controls", type=int, default=5)
    ap.add_argument("--perms", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args(argv)
    with open(a.csv, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    groups = build(rows, a.controls, a.seed)
    n_tests = sum(1 for g in groups.values() if g) * len(pd.LIFE_AREAS)
    print(f"groups: {len(groups)}  tests: {n_tests}  Bonferroni threshold: {0.05 / max(n_tests, 1):.4f}")
    for g, people in groups.items():
        print(f"\n== {g}  (n={len(people)}, controls each={a.controls})")
        print(f"{'area':24s}{'group':>7s}{'ctrl':>7s}{'diff':>8s}{'95% CI':>16s}{'AUC':>7s}{'p':>8s}")
        for r in compare(people, a.perms, a.seed):
            print(f"{r['area']:24s}{r['mean_group']:7.1f}{r['mean_ctrl']:7.1f}{r['diff']:+8.2f}"
                  f"  [{r['lo']:+5.2f},{r['hi']:+5.2f}]{r['auc']:7.3f}{r['p']:8.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
