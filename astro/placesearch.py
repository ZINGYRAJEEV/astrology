"""Offline place search over ~34,000 cities (population >= 15,000).

Backed by the ``geonamescache`` package, which ships its data, so no network
access is needed. Each result carries coordinates and an IANA time zone.
Our hand-picked ``geo.CITIES`` always rank first.
"""

from __future__ import annotations

import math
import unicodedata
from functools import lru_cache
from typing import List, NamedTuple

from . import geo

# GeoNames admin1 codes for India (state / union territory).
_IN_STATES = {
    "01": "Andaman and Nicobar", "02": "Andhra Pradesh", "03": "Assam", "05": "Chandigarh",
    "07": "Delhi", "09": "Gujarat", "10": "Haryana", "11": "Himachal Pradesh",
    "12": "Jammu and Kashmir", "13": "Kerala", "16": "Maharashtra", "17": "Manipur",
    "18": "Meghalaya", "19": "Karnataka", "20": "Nagaland", "21": "Odisha",
    "22": "Puducherry", "23": "Punjab", "24": "Rajasthan", "25": "Tamil Nadu",
    "26": "Tripura", "28": "West Bengal", "29": "Sikkim", "30": "Arunachal Pradesh",
    "31": "Mizoram", "33": "Goa", "34": "Bihar", "35": "Madhya Pradesh",
    "36": "Uttar Pradesh", "37": "Chhattisgarh", "38": "Jharkhand", "39": "Uttarakhand",
    "40": "Telangana", "41": "Ladakh", "52": "Dadra and Nagar Haveli and Daman and Diu",
}


class Place(NamedTuple):
    label: str
    latitude: float
    longitude: float
    timezone: str
    population: int


def _norm(text: str) -> str:
    """Lower-case and strip accents so 'Bhagalpur' matches 'Bhāgalpur'."""
    t = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in t if not unicodedata.combining(ch)).lower().strip()


def _label(city: dict, countries: dict) -> str:
    cc = city["countrycode"]
    country = countries.get(cc, {}).get("name", cc)
    admin = city.get("admin1code") or ""
    if cc == "IN" and admin in _IN_STATES:
        return f"{city['name']}, {_IN_STATES[admin]}, India"
    if cc == "US" and admin:
        return f"{city['name']}, {admin}, USA"
    return f"{city['name']}, {country}"


@lru_cache(maxsize=1)
def _index() -> list:
    import geonamescache  # imported lazily: only needed once someone searches

    gc = geonamescache.GeonamesCache()
    countries = gc.get_countries()
    rows = []
    for c in gc.get_cities().values():
        names = [c["name"]] + list(c.get("alternatenames") or [])
        rows.append((
            _norm(c["name"]),
            tuple({_norm(n) for n in names if n and len(n) < 40}),
            Place(_label(c, countries), float(c["latitude"]), float(c["longitude"]),
                  c["timezone"], int(c["population"])),
        ))
    return rows


def search_places(query: str, limit: int = 12) -> List[Place]:
    """Best matches for ``query``: curated cities first, then by name match and size."""
    q = _norm(query or "")
    if len(q) < 2:
        return []
    out: List[Place] = []
    seen = set()

    for name, (lat, lon, tz) in geo.CITIES.items():
        if q in _norm(name):
            out.append(Place(name, lat, lon, tz, 10**9))
            seen.add(_norm(name.split(",")[0]))

    scored = []
    for name, alts, place in _index():
        if name == q:
            rank = 0
        elif name.startswith(q):
            rank = 1
        elif any(a.startswith(q) for a in alts):
            rank = 2
        elif q in name:
            rank = 3
        else:
            continue
        scored.append((rank, -place.population, place))
    scored.sort(key=lambda t: (t[0], t[1]))
    for _, _, place in scored:
        if len(out) >= limit:
            break
        if _norm(place.label.split(",")[0]) in seen and place.population >= 10**9:
            continue
        if any(abs(o.latitude - place.latitude) < 0.15 and abs(o.longitude - place.longitude) < 0.15
               and _norm(o.label.split(",")[0]) == _norm(place.label.split(",")[0]) for o in out):
            continue  # same town already listed from the curated set
        out.append(place)
    return out[:limit]


def nearest_place(latitude: float, longitude: float) -> Place:
    """The town in the index closest to a point."""
    scale = math.cos(math.radians(latitude))

    def dist(row):
        place = row[2]
        dlon = (place.longitude - longitude + 180) % 360 - 180  # across the date line
        return (place.latitude - latitude) ** 2 + (dlon * scale) ** 2

    return min(_index(), key=dist)[2]
