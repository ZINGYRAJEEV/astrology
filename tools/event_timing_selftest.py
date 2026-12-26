"""Self-test of event_timing_test.py on SYNTHETIC people (no real data).

null    : marriage dates random            -> the test should report ~chance (z near 0)
planted : dates drawn inside engine windows -> the test should report clear skill (z >> 2)

Proves the test can tell skill from no skill. It says nothing about astrology.
"""
import csv, os, random, sys, tempfile
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import event_timing_test as et  # noqa: E402
from astro.chart_engine import BirthData, compute_chart  # noqa: E402
from astro.event_timing import build_event_timing  # noqa: E402

COLS = "id,year,month,day,hour,minute,tz_offset,latitude,longitude,event_year,event_month,event_day".split(",")


def make(path, n, planted, seed):
    rnd = random.Random(seed)
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(COLS)
        for i in range(n):
            y, m, d = rnd.randint(1950, 1990), rnd.randint(1, 12), rnd.randint(1, 28)
            lat, lon = rnd.uniform(8, 35), rnd.uniform(70, 88)
            b = BirthData(name="s", year=y, month=m, day=d, hour=rnd.randint(0, 23), minute=0,
                          latitude=lat, longitude=lon, tz_offset=5.5, place="s")
            start = datetime(y + 20, m, d)
            ev = start + timedelta(days=rnd.uniform(0, 365.25 * 15))
            if planted:
                ws = build_event_timing(compute_chart(b), when=start, horizon_years=15,
                                        events=["Marriage"])["events"][0]["windows"]
                ws = [x for x in ws if x["window_start"]]
                if not ws:
                    continue
                x = rnd.choice(ws)
                ev = x["window_start"] + (x["window_end"] - x["window_start"]) * rnd.random()
            w.writerow([i, y, m, d, b.hour, 0, 5.5, round(lat, 3), round(lon, 3), ev.year, ev.month, ev.day])


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    for planted in (False, True):
        p = os.path.join(tempfile.mkdtemp(), "s.csv")
        make(p, n, planted, 7)
        print("=== PLANTED (should show skill) ===" if planted else "=== NULL (should show chance) ===")
        et.run(p, False, 100, 1)
