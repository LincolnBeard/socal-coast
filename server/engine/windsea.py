"""Wind-sea gap fill (architecture doc Module 1.2, last paragraph).

What MOP leaves out, VERIFIED against CDIP's model documentation
(https://cdip.ucsd.edu/m/documents/models.html, "Known Limitations"):
"The CDIP coastal wave propagation models do not include wind-wave
generation by local winds between the ECMWF deep water sites and the
coast." The "8 seconds and longer" sentence on that page describes the
legacy Southern California Swell Model map product. The MOP v1.1
nowcast files carry 20 bands to 0.40 Hz and DO hold short-period
energy propagated from the input buoys (at OC427 on 2026-12-04T15Z,
89% of m0 sat above 0.125 Hz). So the gap is local generation
inside the bight, not every period under 8 s.

Blend: when the local wind is onshore (coming from within 90 deg of
the shore normal) and above 8 kt, compare MOP's own sea energy
(bands above 0.125 Hz) with the observed wind-wave height at the
nearest NDBC buoy (WWH from the .spec feed). Only the deficit is added,
so energy MOP already propagated from that same buoy is not counted
twice:
    Hs_add = sqrt(max(0, WWH^2 - Hs_mop_sea^2))
The added partition is labeled estimated: true. Below 0.1 m nothing is
added.
"""
import math

from .net import fetch, fetch_json
from .partition import angdiff

SEA_CUT_HZ = 0.125
ONSHORE_MIN_KT = 8.0
MIN_ADD_M = 0.1


def mop_sea_hs(freq, bw, E):
    m0 = sum((E[i] or 0.0) * bw[i] for i, f in enumerate(freq) if f > SEA_CUT_HZ)
    return 4.0 * math.sqrt(max(m0, 0.0))


def blend(freq, bw, E, shore_normal, wind_kt, wind_from_deg, ww_hs_m, ww_tp_s, ww_dir_deg):
    """Return an estimated partition dict, or None with a reason."""
    if wind_kt is None or wind_from_deg is None or ww_hs_m is None:
        return None, "missing_inputs"
    rel = angdiff(wind_from_deg, shore_normal)
    if abs(rel) >= 90.0:
        return None, "wind_not_onshore"
    if wind_kt <= ONSHORE_MIN_KT:
        return None, "wind_below_8kt"
    have = mop_sea_hs(freq, bw, E)
    add = math.sqrt(max(0.0, ww_hs_m ** 2 - have ** 2))
    if add < MIN_ADD_M:
        return None, "no_deficit"
    d = ww_dir_deg if ww_dir_deg is not None else wind_from_deg
    tp = ww_tp_s if ww_tp_s else 5.0
    return ({"role": "local_wind_sea", "hs_m": add, "m0": (add / 4.0) ** 2,
             "tp_s": tp, "dp_deg": d, "rel_deg": angdiff(d, shore_normal),
             "spread_deg": None, "estimated": True,
             "basis": f"NDBC WWH {ww_hs_m:.2f} m minus MOP sea {have:.2f} m"}, "added")


def ndbc_spec(station):
    """NDBC realtime2 .spec rows: {"YYYY-MM-DD HH": (WWH m, WWP s, WWD deg)}.
    Keeps the first row of each hour (the feed is newest first)."""
    text = fetch(f"https://www.ndbc.noaa.gov/data/realtime2/{station}.spec", ttl=1800)
    out = {}
    cols = None
    for line in text.splitlines():
        p = line.split()
        if line.startswith("#"):
            if cols is None:
                cols = [c.lstrip("#") for c in p]
            continue
        if not cols or len(p) < len(cols):
            continue
        r = dict(zip(cols, p))
        k = f"{r['YY']}-{r['MM']}-{r['DD']} {r['hh']}"

        def num(x):
            try:
                v = float(x)
            except (TypeError, ValueError):
                return None
            return None if v >= 99 else v
        dirs = {"N": 0, "NNE": 22.5, "NE": 45, "ENE": 67.5, "E": 90, "ESE": 112.5,
                "SE": 135, "SSE": 157.5, "S": 180, "SSW": 202.5, "SW": 225,
                "WSW": 247.5, "W": 270, "WNW": 292.5, "NW": 315, "NNW": 337.5}
        if k not in out:
            out[k] = (num(r.get("WWH")), num(r.get("WWP")), dirs.get(r.get("WWD")))
    return out


def openmeteo_wind(lat, lon, past_days=5):
    """Hourly 10 m wind (kt, from-degrees) at a point, Open-Meteo best
    match model, GMT. MODEL wind, not an observation."""
    url = ("https://api.open-meteo.com/v1/forecast"
           f"?latitude={lat}&longitude={lon}&hourly=wind_speed_10m,wind_direction_10m"
           f"&wind_speed_unit=kn&timezone=GMT&past_days={past_days}&forecast_days=1")
    d = fetch_json(url, ttl=3600)["hourly"]
    return {t.replace("T", " ")[:13]: (s, w) for t, s, w in
            zip(d["time"], d["wind_speed_10m"], d["wind_direction_10m"])}
