"""USGS Water Data OGC API client (stdlib only). Phase 4 prototype.

Verified live 2026-12-06 (research/engine-upgrade-results.md):
- https://api.waterdata.usgs.gov/ogcapi/ 301-redirects to /ogcapi/v1/;
  v0 still answers with the same collections.
- No API key is needed for basic reads. A key (api_key query parameter
  or X-Api-Key header) only raises the rate limit; over the limit the
  API answers 429 (https://api.waterdata.usgs.gov/docs/ogcapi/keys/).
- Latest discharge: collections/latest-continuous/items with
  monitoring_location_id=USGS-<id>&parameter_code=00060.
- A window: collections/continuous/items?...&time=PT3H (ISO duration or
  interval).
- Values are strings, units "ft^3/s", approval_status "Provisional" for
  recent data.

Of the four gauges in the architecture draft only 11078000 (SANTA ANA R
A SANTA ANA CA) reports live discharge. 11103500, 11103010 and 11013500
exist but their discharge records end in 1978-1982 (see the results
report for active substitutes).

Not wired into anything live. coast.py's gauge path is unchanged.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://api.waterdata.usgs.gov/ogcapi/v1/collections/"
UA = {"User-Agent": "socal-coast-engine/0.1 (offline research prototype)"}
DISCHARGE = "00060"


def _get(url, api_key=None, timeout=30, retries=2):
    headers = dict(UA)
    if api_key:
        headers["X-Api-Key"] = api_key
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429 or e.code >= 500:
                time.sleep(2 ** attempt)
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(2 ** attempt)
    raise last


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def latest_discharge(gauge_ids, api_key=None):
    """{gauge_id: {"time", "cfs", "approval", "qualifier"} or {"status": ...}}.
    One request per gauge (the API's monitoring_location_id filter takes
    one value per request in the forms verified)."""
    api_key = api_key or os.environ.get("USGS_API_KEY")
    out = {}
    for gid in gauge_ids:
        q = urllib.parse.urlencode({"f": "json", "monitoring_location_id": f"USGS-{gid}",
                                    "parameter_code": DISCHARGE})
        try:
            doc = _get(BASE + "latest-continuous/items?" + q, api_key)
        except Exception as e:  # noqa: BLE001 - recorded, never raised
            out[gid] = {"status": "error", "error": f"{type(e).__name__}: {e}"}
            continue
        feats = doc.get("features") or []
        if not feats:
            out[gid] = {"status": "no_live_discharge"}
            continue
        p = max(feats, key=lambda f: f["properties"].get("time") or "")["properties"]
        out[gid] = {"status": "ok", "time": p.get("time"), "cfs": _num(p.get("value")),
                    "unit": p.get("unit_of_measure"), "approval": p.get("approval_status"),
                    "qualifier": p.get("qualifier")}
    return out


def discharge_window(gauge_id, duration="PT6H", api_key=None, limit=1000):
    q = urllib.parse.urlencode({"f": "json", "monitoring_location_id": f"USGS-{gauge_id}",
                                "parameter_code": DISCHARGE, "time": duration,
                                "limit": limit})
    doc = _get(BASE + "continuous/items?" + q, api_key or os.environ.get("USGS_API_KEY"))
    rows = [(f["properties"]["time"], _num(f["properties"]["value"]))
            for f in doc.get("features") or []]
    return sorted(rows)


def site_name(gauge_id, api_key=None):
    doc = _get(BASE + f"monitoring-locations/items/USGS-{gauge_id}?f=json",
               api_key or os.environ.get("USGS_API_KEY"))
    return (doc.get("properties") or {}).get("monitoring_location_name")


if __name__ == "__main__":
    ids = sys.argv[1:] or ["11078000", "11103500", "11103010", "11013500"]
    print(json.dumps(latest_discharge(ids), indent=1))
