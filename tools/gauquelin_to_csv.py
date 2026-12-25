"""Convert a locally saved Gauquelin archive page (CURA, 902gdA*.html) to the CSV
that outcome_test.py reads. Download the page yourself and respect its licence
(the CURA data may not be redistributed); this script contains no data.

    python tools/gauquelin_to_csv.py a1.html "Sports champions" > sports.csv
"""

import csv
import re
import sys


def _ll(s: str, positive: str) -> float:
    m = re.match(r"(\d+)([NSEW])\s*(\d+)", s.strip())
    v = int(m.group(1)) + int(m.group(3)) / 60
    return v if m.group(2) in positive else -v


def convert(path: str, group: str, out) -> int:
    txt = open(path, encoding="latin-1").read()
    txt = txt[txt.index("NUM\tNAT"):]
    w = csv.writer(out)
    w.writerow(["id", "group", "year", "month", "day", "hour", "minute",
                "tz_offset", "latitude", "longitude"])
    n = 0
    for line in txt.splitlines()[1:]:
        f = line.split("\t")
        if len(f) < 13 or not f[0].strip().isdigit():
            continue
        try:
            # TMZ in the archive is negative for zones east of Greenwich (CET = -1).
            w.writerow([f[0], group, int(f[4]), int(f[3]), int(f[2]), int(f[5]), int(f[6]),
                        -float(f[8]), round(_ll(f[9], "N"), 4), round(_ll(f[10], "E"), 4)])
            n += 1
        except Exception:
            continue
    return n


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2], sys.stdout)
