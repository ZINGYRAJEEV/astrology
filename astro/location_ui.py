"""Shared Streamlit location picker — city, GPS, or manual lat/long."""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Tuple

import streamlit as st
import streamlit.components.v1 as components

from . import clock, geo, palette


def _ingest_geo_query(key_prefix: str) -> None:
    """Pull browser geolocation from URL query params into session state."""
    try:
        qp = st.query_params
    except Exception:
        return
    if qp.get("geo_key") != key_prefix:
        return
    if "geo_lat" not in qp or "geo_lon" not in qp:
        return
    try:
        lat = float(qp["geo_lat"])
        lon = float(qp["geo_lon"])
    except (TypeError, ValueError):
        return
    near = geo.nearest_city(lat, lon)
    st.session_state[f"{key_prefix}_geo_lat"] = lat
    st.session_state[f"{key_prefix}_geo_lon"] = lon
    st.session_state[f"{key_prefix}_geo_near"] = near.name
    st.session_state[f"{key_prefix}_geo_tz"] = near.timezone
    # Clear params so refresh does not loop.
    try:
        del st.query_params["geo_lat"]
        del st.query_params["geo_lon"]
        del st.query_params["geo_key"]
    except Exception:
        pass


def _geolocation_button(key_prefix: str) -> None:
    """HTML5 geolocation → reloads parent with geo_* query params."""
    c = palette.colors()
    components.html(
        f"""
        <div style="font-family:system-ui,sans-serif;margin:0;padding:0;">
          <button id="geoBtn" style="
            background:{palette.alpha(c["primary"], 0.14)};color:{c["primary-soft"]};border:1px solid {c["primary"]};
            border-radius:10px;padding:8px 14px;cursor:pointer;font-size:13px;font-weight:600;">
            Detect my location
          </button>
          <span id="geoMsg" style="color:{c["muted"]};font-size:12px;margin-left:10px;"></span>
        </div>
        <script>
        const btn = document.getElementById('geoBtn');
        const msg = document.getElementById('geoMsg');
        btn.addEventListener('click', () => {{
          msg.textContent = 'Requesting permission…';
          if (!navigator.geolocation) {{
            msg.textContent = 'Geolocation not supported in this browser.';
            return;
          }}
          navigator.geolocation.getCurrentPosition(
            (pos) => {{
              msg.textContent = 'Located — updating…';
              const url = new URL(window.parent.location.href);
              url.searchParams.set('geo_lat', String(pos.coords.latitude));
              url.searchParams.set('geo_lon', String(pos.coords.longitude));
              url.searchParams.set('geo_key', '{key_prefix}');
              window.parent.location.href = url.toString();
            }},
            (err) => {{
              msg.textContent = err && err.message ? err.message : 'Location denied or unavailable.';
            }},
            {{ enableHighAccuracy: true, timeout: 20000, maximumAge: 60000 }}
          );
        }});
        </script>
        """,
        height=46,
    )


def place_ready(key_prefix: str) -> bool:
    """False while a birth-place picker still has no place chosen."""
    return st.session_state.get(f"{key_prefix}_ready", True)


def render_location_picker(key_prefix: str, **options):
    """Render city / current GPS / manual location controls.

    Returns ``(lat, lon, place_label, tz_name, tz_manual)``.
    Exactly one of ``tz_name`` or ``tz_manual`` is set.
    Birth *clock* time is unchanged — only coordinates and timezone update.
    """
    result = _picker(key_prefix, **options)
    tz_name, at_dt = result[3], options.get("at_dt")
    if tz_name and at_dt and place_ready(key_prefix):
        note = geo.dst_note(tz_name, at_dt)
        if note:
            st.warning(note)
    return result


def _picker(
    key_prefix: str,
    *,
    place_label: str = "Birth place",
    mode_label: str = "Location",
    default_city: Optional[str] = None,
    at_dt: Optional[datetime] = None,
    keep: Optional[geo.PlaceInfo] = None,
) -> Tuple[float, float, str, Optional[str], Optional[float]]:
    _ingest_geo_query(key_prefix)
    at_dt = at_dt or clock.user_now()
    default_city = default_city or geo.default_city(clock.browser_tz())
    # A birth place must be chosen: a stand-in would give a wrong chart.
    is_birth = place_label == "Birth place"

    def choose(ready: bool) -> None:
        st.session_state[f"{key_prefix}_ready"] = ready or not is_birth

    def not_chosen(problem: str, stand_in: str) -> None:
        choose(False)
        if is_birth:
            st.warning(f"{problem} Choose your birth place to continue.")
        else:
            st.warning(f"{problem} Until then results use {stand_in}.")

    choose(True)

    modes = ["Search any town", "Pick a city", "Use current location", "Manual lat/long"]
    keep_mode = f"Keep {keep.name}" if keep else None
    mode = st.radio(
        mode_label,
        [keep_mode, *modes] if keep else modes,
        horizontal=True,
        key=f"{key_prefix}_place_mode",
    )

    if keep and mode == keep_mode:
        return keep.latitude, keep.longitude, keep.name, keep.timezone, None

    if mode == "Search any town":
        from .placesearch import search_places
        query = st.text_input(
            f"{place_label} \u2014 type the town or city",
            key=f"{key_prefix}_q", placeholder="e.g. Muzaffarpur, Thrissur, Leicester",
            help="Searches about 34,000 towns and cities offline. Pick the right state/country from the list.",
        )
        results = search_places(query)
        if len(query.strip()) < 2:
            info = geo.resolve_place(
                default_city if default_city in geo.PLACE_NAMES else geo.PLACE_NAMES[0]
            )
            not_chosen("No town chosen yet — type one above.", info.name)
            lat, lon, label, tz_name = info.latitude, info.longitude, info.name, info.timezone
        elif not results:
            info = geo.resolve_place(
                default_city if default_city in geo.PLACE_NAMES else geo.PLACE_NAMES[0]
            )
            not_chosen(f"No match for “{query}”. Try another spelling, a nearby bigger town, "
                       f"or use Manual lat/long.", info.name)
            lat, lon, label, tz_name = info.latitude, info.longitude, info.name, info.timezone
        else:
            pick = st.selectbox(
                "Matching places", range(len(results)),
                format_func=lambda i: results[i].label, key=f"{key_prefix}_pick",
            )
            chosen = results[pick]
            lat, lon, label, tz_name = chosen.latitude, chosen.longitude, chosen.label, chosen.timezone
        try:
            off = geo.tz_offset_hours(tz_name, at_dt)
        except Exception:
            off = geo.tz_offset_hours(tz_name, clock.user_now())
        if place_ready(key_prefix):
            st.caption(geo.format_place_tz_caption(label, tz_name, off))
        return float(lat), float(lon), label, tz_name, None

    if mode == "Pick a city":
        idx = (
            geo.PLACE_NAMES.index(default_city)
            if default_city in geo.PLACE_NAMES else 0
        )
        city = st.selectbox(place_label, geo.PLACE_NAMES, index=None if is_birth else idx,
                            placeholder="Choose a city", key=f"{key_prefix}_city")
        choose(city is not None)
        info = geo.resolve_place(city or default_city)
        try:
            off = geo.tz_offset_hours(info.timezone, at_dt)
        except Exception:
            off = geo.tz_offset_hours(info.timezone, clock.user_now())
        st.caption(geo.format_place_tz_caption(info.name, info.timezone, off))
        return info.latitude, info.longitude, info.name, info.timezone, None

    if mode == "Use current location":
        st.caption(
            "Allow location when the browser asks. We set coordinates and timezone; "
            "your birth clock time stays as you entered it."
        )
        _geolocation_button(key_prefix)
        lat = st.session_state.get(f"{key_prefix}_geo_lat")
        lon = st.session_state.get(f"{key_prefix}_geo_lon")
        if lat is None or lon is None:
            choose(False)
            st.info("Click **Detect my location**, then allow access in the browser.")
            # Safe fallback so the form still works before GPS returns.
            info = geo.resolve_place(
                default_city if default_city in geo.PLACE_NAMES else geo.PLACE_NAMES[0]
            )
            if not is_birth:
                st.caption(f"Waiting for GPS — temporary fallback: {info.name}")
            return info.latitude, info.longitude, info.name, info.timezone, None

        near_name = st.session_state.get(f"{key_prefix}_geo_near") or geo.nearest_city(lat, lon).name
        tz_name = st.session_state.get(f"{key_prefix}_geo_tz") or geo.nearest_city(lat, lon).timezone
        label = f"Current location near {near_name}"
        try:
            off = geo.tz_offset_hours(tz_name, at_dt)
        except Exception:
            off = geo.tz_offset_hours(tz_name, clock.user_now())
        st.success(
            f"{label} · {lat:.4f}, {lon:.4f} · "
            f"{geo.format_tz_label(off, timezone_name=tz_name)}"
        )
        if st.button("Clear detected location", key=f"{key_prefix}_geo_clear"):
            for k in ("geo_lat", "geo_lon", "geo_near", "geo_tz"):
                st.session_state.pop(f"{key_prefix}_{k}", None)
            st.rerun()
        return float(lat), float(lon), label, tz_name, None

    # Manual
    st.caption("North and East are positive; South and West are negative. "
               "New York is latitude 40.71, longitude -74.01.")
    lat = st.number_input("Latitude", value=None if is_birth else 30.0869, min_value=-90.0,
                          max_value=90.0, format="%.4f", placeholder="e.g. 51.5074",
                          key=f"{key_prefix}_lat")
    lon = st.number_input("Longitude", value=None if is_birth else 78.2676, min_value=-180.0,
                          max_value=180.0, format="%.4f", placeholder="e.g. -0.1278",
                          key=f"{key_prefix}_lon")

    # Once both coordinates are in, fill the offset from the nearest town.
    tz_key, auto_key = f"{key_prefix}_tz", f"{key_prefix}_tz_auto"
    town = suggested = None
    if lat is not None and lon is not None:
        town = geo.nearest_city(lat, lon)
        suggested = geo.tz_offset_hours(town.timezone, at_dt)
        # Never overwrite a value the person typed.
        if st.session_state.get(tz_key) in (None, st.session_state.get(auto_key)):
            st.session_state[tz_key] = suggested
        st.session_state[auto_key] = suggested
    tz_manual = st.number_input(
        geo.TZ_INPUT_LABEL, value=None, min_value=-12.0, max_value=14.0, step=0.25,
        format="%.2f", placeholder="e.g. 5.5", key=tz_key, help=geo.TZ_INPUT_HELP,
    )
    if town:
        when = "your birth date" if is_birth else "the chosen date"
        summer = " (summer time)" if geo.is_summer_time(town.timezone, at_dt) else ""
        if tz_manual == suggested:
            st.caption(f"Filled in from {town.name} for {when}{summer}. "
                       "Change it if your record differs.")
        else:
            st.caption(f"{town.name} would usually be {suggested:+.2f} for {when}{summer}.")
        note = geo.dst_note(town.timezone, at_dt)
        if note:
            st.warning(note)
    st.caption("Examples: India 5.5 (not 5.30) \u00b7 Nepal 5.75 \u00b7 London 0, or 1 in summer "
               "\u00b7 New York -5, or -4 in summer")

    if lat is None or lon is None or tz_manual is None:
        choose(False)
        st.info("Enter latitude and longitude. The time zone then fills itself in.")
        info = geo.resolve_place(default_city)
        return info.latitude, info.longitude, info.name, info.timezone, None
    label = f"{lat:.3f},{lon:.3f}"
    return float(lat), float(lon), label, None, float(tz_manual)
