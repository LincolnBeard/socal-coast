"""Tide for the 10 m -> break transform, from NOAA CO-OPS.

- 9410580 Newport Beach: hourly predictions, MLLW, metres. Newport is a
  prediction station (it observes no water level).
- 9410660 Los Angeles: observed water level minus its own predictions,
  hourly, gives the non-tidal residual (surge, setup, anomaly). The
  variant run adds that residual to the Newport prediction. The NWS SRF
  header of 2026-12-04..06 reported observed tides 1.1-1.3 ft above
  prediction, which is what the residual is meant to capture.
"""
from datetime import timedelta
from urllib.parse import quote

from .net import fetch_json

API = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"


def _series(station, product, t0, t1):
    begin = quote((t0 - timedelta(hours=1)).strftime("%Y%m%d %H:%M"))
    end = quote((t1 + timedelta(hours=1)).strftime("%Y%m%d %H:%M"))
    url = (f"{API}?begin_date={begin}&end_date={end}&station={station}&product={product}"
           "&datum=MLLW&time_zone=gmt&units=metric&interval=h&format=json"
           "&application=socal-coast-engine")
    doc = fetch_json(url, ttl=6 * 3600)
    rows = doc.get("data") or doc.get("predictions") or []
    out = {}
    for r in rows:
        try:
            out[r["t"][:13]] = float(r["v"])  # key "YYYY-MM-DD HH"
        except (KeyError, TypeError, ValueError):
            continue
    return out


def _key(t):
    return t.strftime("%Y-%m-%d %H")


def predicted(t0, t1, station="9410580"):
    return _series(station, "predictions", t0, t1)


def residual(t0, t1, station="9410660"):
    obs = _series(station, "water_level", t0, t1)
    pred = _series(station, "predictions", t0, t1)
    return {k: obs[k] - pred[k] for k in obs if k in pred}


def eta(t, pred, resid=None):
    """Tide (m above MLLW) at hour t; resid adds the 9410660 residual
    where one exists. Returns (eta, residual_used)."""
    k = _key(t)
    p = pred.get(k)
    if p is None:
        return None, None
    if resid is None:
        return p, None
    r = resid.get(k)
    return (p + r if r is not None else p), r
