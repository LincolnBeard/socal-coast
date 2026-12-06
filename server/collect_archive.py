"""Verification archive collector.

Takes one daily snapshot of everything a later forecast-verification
pass needs, and writes it to data/archive/<YYYY-MM-DD>.json in the
repo. Public forecasts get overwritten, so whoever archives them first
owns the only record; this script is the archive. It stores:

  ours       coast.build(): our per-spot verdicts, scores, and the
             inputs behind them (buoy, wind, tide, gauge, runoff).
  nws_srf    The NWS San Diego surf zone forecast (SRFSGX), Orange
             County section, raw text plus the parsed fields.
  openmeteo  The Open-Meteo marine + wind forecast issued today for
             each core spot, 6 days hourly: the raw material our
             verdicts (and half the industry's) are built from. From
             v4: the marine series carries wave_height (total) and
             the returned grid cell per spot, plus two named models
             (ecmwf_wam01, meteofrance_wave) fetched for all spots in
             one call each, so Rule 6 can score forecasters by name.
             GFS Wave is NOT archived: its Open-Meteo model id could
             not be verified (gfs_seamless answers on the marine
             endpoint but its mapping to GFS Wave is unverified, and
             an unverified label in a pre-registered rule is worse
             than a missing source).
  ndbc       The day's observations from buoys 46222 and 46224, the
             offshore truth swell forecasts get scored against, plus
             (from v4) 46285 (CDIP 284, Capistrano Beach Nearshore,
             11 m), the nearshore truth (Rule 6 tier T2).
  coops      NOAA CO-OPS observations (from v4): 9410660 (Los
             Angeles) observed water level and predictions, the tide
             anomaly pair the Newport station (prediction-only)
             cannot measure, and 9410230 (La Jolla) wind.
  usgs       USGS river discharge (from v5) via the OGC API for
             five OC outlet gauges (Santa Ana River at Santa Ana and
             below Prado Dam, Santiago Creek, San Juan Creek, Bonita
             Creek): the flow record the water outlook will later be
             judged and refit against. A gauge with no live discharge
             is recorded as no_live_discharge, never an error.
  ochca      OC Beachinfo (OC Health) closures / warnings /
             advisories status: the labels the runoff model will be
             judged against.
  cdip_mop   CDIP MOP nearshore model output (THREDDS NCSS) for the
             five core spots: the settled nowcast day (archive date
             minus 2 days, so every hour is past the model's 8-hour
             revision window) and the forecast as issued. The surf-
             height reference the scoreboard scores against, labeled
             model-as-truth. Spec: research/cdip-mop-access.md.

Deliberately NOT archived: Surfline forecasts. Whether their terms
allow archiving or publishing comparisons is unchecked; do not add
them until that is resolved.

Every section is independent: a failed source is recorded as
{"status": "error", ...} in the file, never silently skipped, and the
script still exits 0. Run: python3 server/collect_archive.py [date].
Output dir override: SOCAL_ARCHIVE_DIR.
"""

import csv
import io
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coast  # noqa: E402

UA = {"User-Agent": "socal-coast-archive/1.0 (daily verification snapshot)"}
PT = ZoneInfo("America/Los_Angeles")


def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def get_json(url, timeout=30):
    return json.loads(get(url, timeout))


def section(fn):
    try:
        return {"status": "ok", **fn()}
    except Exception as e:  # a dead source is data, not a crash
        return {"status": "error", "error": f"{type(e).__name__}: {e}"}


def our_doc():
    doc = {"doc": coast.build()}
    try:
        # The library breaks' outlooks ride along so the scorer can
        # grade the water call at all 32 breaks, not just the core
        # five (the outlook spec's live-scoring plan requires the
        # outlook to be stored daily from launch).
        doc["library_outlooks"] = coast.all_outlooks()
    except Exception:
        doc["library_outlooks"] = None
    return doc


def nws_srf():
    lst = get_json("https://api.weather.gov/products/types/SRF/locations/SGX")
    pid = lst["@graph"][0]["id"]
    prod = get_json(f"https://api.weather.gov/products/{pid}")
    text = prod.get("productText") or ""
    m = re.search(r"Orange County Coastal Areas-([\s\S]*?)(?=\nCAZ\d|\$\$)", text)
    sec = m.group(1) if m else ""

    def pick(rx):
        mm = re.search(rx, sec, re.I)
        return re.sub(r"\s+", " ", mm.group(1)).strip() if mm else None

    return {
        "product_id": pid,
        "issued": prod.get("issuanceTime"),
        "section_text": sec.strip(),
        "parsed": {
            "rip": pick(r"Rip Current Risk\*?\.*\s*(Low|Moderate|High)"),
            "surf": pick(r"Surf Height\.*\s*([0-9]+(?:\s*to\s*[0-9]+)?\s*feet)"),
            "temp": pick(r"Water Temperature\.*\s*([0-9]+(?:\s*to\s*[0-9]+)?\s*degrees)"),
            "advisory": pick(r"\.\.\.([A-Z][A-Z ]+?ADVISORY[^.]*)\.\.\."),
        },
    }


def get_json_slow(url):
    # Open-Meteo's free tier rate-limits bursts (429s), and this
    # collector shares an egress IP with the live app. Pace and retry
    # with a longer ladder than v3: the 429s on 2026-12-03 and
    # 2026-12-05 erased the section those days.
    import time
    last = None
    for wait in (0, 10, 30, 90, 240):
        if wait:
            time.sleep(wait)
        try:
            return get_json(url, timeout=45)
        except Exception as e:
            last = e
    raise last


MARINE_VARS = ("wave_height,swell_wave_height,swell_wave_period,"
               "swell_wave_direction,wind_wave_height,secondary_swell_wave_height")
# Verified against the live API 2026-12-05 (each id answered with
# data at a snapped cell). GFS Wave's id is unverified; see header.
OM_MODELS = {"ecmwf_wam01": "ECMWF WAM 9 km",
             "meteofrance_wave": "MFWAM (Meteo-France)"}


def _multi(url):
    resp = get_json_slow(url)
    return [resp] if isinstance(resp, dict) else resp


def openmeteo():
    # Every request is multi-location (all five spots in one call):
    # four Open-Meteo calls a day in total. The free tier rate-limits
    # this shared egress IP hard (429s erased the section on
    # 2026-12-03 and 2026-12-05 under the old 12-call shape), so call
    # count is a reliability feature, not a nicety.
    import time
    lats = ",".join(str(s["lat"]) for s in coast.SPOTS)
    lons = ",".join(str(s["lon"]) for s in coast.SPOTS)
    marine = _multi(
        "https://marine-api.open-meteo.com/v1/marine"
        f"?latitude={lats}&longitude={lons}"
        f"&hourly={MARINE_VARS}"
        "&forecast_days=6&timezone=America%2FLos_Angeles")
    time.sleep(2)
    wind = _multi(
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lats}&longitude={lons}"
        "&hourly=wind_speed_10m,wind_direction_10m"
        "&forecast_days=6&timezone=America%2FLos_Angeles&wind_speed_unit=mph")
    out = {}
    for spot, mloc, wloc in zip(coast.SPOTS, marine, wind):
        out[spot["name"]] = {
            "marine_hourly": mloc.get("hourly"),
            "wind_hourly": wloc.get("hourly"),
            "cell": {"latitude": mloc.get("latitude"),
                     "longitude": mloc.get("longitude")},
        }
    models = {}
    for mid in OM_MODELS:
        try:
            resp = _multi(
                "https://marine-api.open-meteo.com/v1/marine"
                f"?latitude={lats}&longitude={lons}"
                f"&hourly={MARINE_VARS}&forecast_days=6"
                f"&timezone=America%2FLos_Angeles&models={mid}")
            per_spot = {}
            for spot, loc in zip(coast.SPOTS, resp):
                per_spot[spot["name"]] = {
                    "cell": {"latitude": loc.get("latitude"),
                             "longitude": loc.get("longitude")},
                    "hourly": loc.get("hourly"),
                }
            models[mid] = per_spot
        except Exception as e:
            models[mid] = {"error": f"{type(e).__name__}: {e}"}
        time.sleep(2)
    return {"spots": out, "models": models, "model_labels": OM_MODELS}


def _ndbc_station(stn):
    if True:
        raw = get(f"https://www.ndbc.noaa.gov/data/realtime2/{stn}.txt")
        rows = []
        for line in raw.splitlines():
            if not line or line.startswith("#"):
                continue
            p = line.split()
            if len(p) < 12:
                continue

            def num(i):
                try:
                    return float(p[i])
                except (ValueError, IndexError):
                    return None

            rows.append({
                "t": f"{p[0]}-{p[1]}-{p[2]}T{p[3]}:{p[4]}Z",
                "wdir": num(5), "wspd_ms": num(6), "wvht_m": num(8),
                "dpd": num(9), "apd": num(10), "mwd": num(11),
                "wtmp_c": num(14) if len(p) > 14 else None,
            })
        # The .spec feed carries the swell split (height, period,
        # direction) the .txt feed lacks; archived so a future scoring
        # rule can grade swell period, not just total height.
        spec_rows = []
        try:
            raw_spec = get(f"https://www.ndbc.noaa.gov/data/realtime2/{stn}.spec")
            for line in raw_spec.splitlines():
                if not line or line.startswith("#"):
                    continue
                p = line.split()
                if len(p) < 15:
                    continue

                def snum(i):
                    try:
                        return float(p[i])
                    except (ValueError, IndexError):
                        return None

                # YY MM DD hh mm WVHT SwH SwP WWH WWP SwD ...
                spec_rows.append([f"{p[0]}-{p[1]}-{p[2]}T{p[3]}:{p[4]}Z",
                                  snum(5), snum(6), snum(7), snum(8),
                                  p[10] if len(p) > 10 else None])
        except Exception:
            spec_rows = []
        return {"latest": rows[0] if rows else None, "rows_tail": rows[:50],
                "spec_rows": spec_rows[:50]}


def ndbc():
    # 46285 (CDIP 284) joined in v4 as the nearshore truth (T2). A dead
    # station is recorded per station, never fatal to the section.
    out = {}
    for stn in ("46222", "46224", "46285"):
        try:
            out[stn] = _ndbc_station(stn)
        except Exception as e:
            out[stn] = {"error": f"{type(e).__name__}: {e}"}
    return {"stations": out}


def coops():
    # NOAA CO-OPS, last 48 h hourly, GMT. 9410660 (Los Angeles) is the
    # nearest station that OBSERVES water level; Newport 9410580 is
    # prediction-only. 9410230 is La Jolla, about 90 km south of the
    # OC spots (an earlier version of this comment mislabeled it as
    # an LA station); its wind is regional context, not spot truth.
    from urllib.parse import quote
    now = datetime.now(timezone.utc)
    begin = quote((now - timedelta(hours=48)).strftime("%Y%m%d %H:%M"))
    end = quote(now.strftime("%Y%m%d %H:%M"))
    base = ("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
            f"?begin_date={begin}&end_date={end}&time_zone=gmt&interval=h"
            "&units=english&format=json&application=socal-coast-archive")

    def series(station, product, fields):
        doc = get_json(f"{base}&station={station}&product={product}"
                       + ("&datum=MLLW" if product in ("water_level", "predictions") else ""))
        # predictions answers under its own key, not "data" (verified
        # live 2026-12-05; reading only "data" silently archived an
        # empty predictions series on the first v4 run).
        rows = doc.get("data") or doc.get("predictions") or []
        return [[r.get("t")] + [r.get(f) for f in fields] for r in rows]

    def attempt(fn):
        try:
            return fn()
        except Exception as e:
            return {"error": f"{type(e).__name__}: {e}"}

    return {
        "stations": {
            "9410660": {
                "name": "Los Angeles",
                "water_level_ft": attempt(lambda: series("9410660", "water_level", ["v"])),
                "predictions_ft": attempt(lambda: series("9410660", "predictions", ["v"])),
            },
            "9410230": {
                "name": "La Jolla (wind)",
                "wind": attempt(lambda: series("9410230", "wind", ["s", "d", "g"])),
                "wind_units": "s and g in knots as returned, d in degrees",
            },
        }
    }


# OC outlet gauges verified live on the USGS OGC API 2026-12-06
# (research/engine-upgrade-results.md Phase 1.1). The architecture
# draft's Ballona, LA River and Tijuana gauges have no live discharge
# (records ended 1978-1982), so the set is the live OC drivers.
USGS_GAUGES = {
    "11078000": "Santa Ana R at Santa Ana",
    "11074000": "Santa Ana R bl Prado Dam",
    "11077500": "Santiago C at Santa Ana",
    "11046530": "San Juan C at La Novia St Br, San Juan Capistrano",
    "11048600": "Bonita C at Irvine",
}


def usgs(day):
    # Discharge via the OGC API (WaterServices retires Q1 2027; OGC
    # reads need no key). Archives the full local day before the
    # archive date (D-1) as [time, cfs] rows, with the approval status
    # recorded once per gauge; provisional values are archived as
    # issued. The interval parameter is `datetime` (verified live
    # 2026-12-06; Plan A in the results report wrote `time`, which the
    # API does not use for intervals). An empty FeatureCollection
    # means the gauge's discharge record has ended: recorded per
    # gauge as no_live_discharge, never an error.
    start = (datetime.strptime(day, "%Y-%m-%d") - timedelta(days=1)).replace(tzinfo=PT)
    end = start + timedelta(days=1)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    interval = (start.astimezone(timezone.utc).strftime(fmt) + "/"
                + end.astimezone(timezone.utc).strftime(fmt))
    out = {}
    for gid, name in USGS_GAUGES.items():
        doc = get_json("https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items"
                       f"?f=json&monitoring_location_id=USGS-{gid}&parameter_code=00060"
                       f"&datetime={interval}&limit=200")
        feats = doc.get("features") or []
        if not feats:
            out[gid] = {"name": name, "status": "no_live_discharge"}
            continue
        rows = []
        for f in feats:
            p = f.get("properties") or {}
            try:
                v = float(p.get("value"))
            except (TypeError, ValueError):
                v = None
            rows.append([p.get("time"), v])
        out[gid] = {"name": name, "status": "ok",
                    "approval_status": (feats[0].get("properties") or {}).get("approval_status"),
                    "unit": "ft^3/s", "rows": rows}
    return {"source": "USGS OGC API, continuous discharge (00060)",
            "day_local": start.strftime("%Y-%m-%d"), "gauges": out}


def ochca():
    html_doc = get("https://ocbeachinfo.com/")
    t = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", html_doc)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s+", " ", t.replace("&nbsp;", " ")).strip()
    parts = {}
    for name, nxt in (("closures", "WARNINGS"), ("warnings", "ADVISORIES"),
                      ("advisories", "The Environmental Health staff advises")):
        m = re.search(re.escape(name.upper()) + r"[:\s]([\s\S]*?)" + re.escape(nxt), t)
        seg = m.group(1).strip() if m else ""
        parts[name] = {
            "none_in_effect": ("currently in effect" in seg and seg.lower().startswith(("ocean", "no ocean"))) or "No ocean" in seg,
            "text": seg[:1500],
        }
    return {"source": "https://ocbeachinfo.com/", "sections": parts}


# CDIP MOP points matched to the core spots on backbeach coordinates
# (research/cdip-mop-access.md, Appendix C). Site coords are the 10 m
# prediction sites. waveDm is NaN at shore-type-2 points (Blackies).
MOP_BASE = "https://thredds.cdip.ucsd.edu/thredds/ncss/point/cdip/model/MOP_alongshore/"
MOP_POINTS = {
    "OC427": {"spot": "Blackies / Newport Pier", "lat": 33.60420, "lon": -117.93244, "shore_normal": 222.0, "shore_type": 2},
    "OC447": {"spot": "Newport, low 30s", "lat": 33.61363, "lon": -117.94897, "shore_normal": 216.0, "shore_type": 1},
    "OC515": {"spot": "Huntington Pier", "lat": 33.64867, "lon": -118.01002, "shore_normal": 220.5, "shore_type": 1},
    "OC337": {"spot": "Crystal Cove", "lat": 33.57205, "lon": -117.84492, "shore_normal": 215.6, "shore_type": 1},
    "OC043": {"spot": "San Clemente Pier", "lat": 33.41500, "lon": -117.62811, "shore_normal": 236.0, "shore_type": 1},
}


def _mop_csv(url):
    rows = list(csv.reader(io.StringIO(get(url, timeout=45))))
    if len(rows) < 2:
        return []
    keys = [h.split("[")[0].strip() for h in rows[0]]

    def num(v):
        try:
            f = float(v)
        except (TypeError, ValueError):
            return None
        return None if f != f else f  # NaN

    def rnd(v, n):
        return None if v is None else round(v, n)

    out = []
    for r in rows[1:]:
        d = dict(zip(keys, r))
        t = re.sub(r":00Z$", "Z", (d.get("time") or "").strip())
        row = [t, rnd(num(d.get("waveHs")), 3), rnd(num(d.get("waveTp")), 1),
               rnd(num(d.get("waveDp")), 1), rnd(num(d.get("waveDm")), 1),
               int(num(d.get("waveFlagPrimary")) or 0)]
        src = d.get("waveModelInputSource")
        if src is not None:
            row.append(int(num(d.get("waveFlagSecondary")) or 0))
            row.append(src.strip().rstrip("_"))
        out.append(row)
    return out


def cdip_mop(day):
    # The nowcast recomputes its trailing 8 hours each run, so archive
    # the local day that ended two days before the archive date: every
    # hour in it is settled. The forecast is stored whole, as issued
    # (all 80 rows including the 3-day lookback); scorers filter by
    # forecast_issued. Values are stored exactly as returned, in
    # meters, per CDIP's terms.
    target = (datetime.strptime(day, "%Y-%m-%d") - timedelta(days=2)).strftime("%Y-%m-%d")
    start_local = datetime.strptime(target, "%Y-%m-%d").replace(tzinfo=PT)
    t0 = start_local.astimezone(timezone.utc)
    t1 = t0 + timedelta(hours=23)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    das = get("https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/OC337_forecast.nc.das", timeout=45)
    m = re.search(r'date_created\s+"([^"]+)"', das)
    # Which driver (WW3 vs ECMWF) fed this forecast is recorded per
    # Rule 2 v2: any global attribute whose name or value mentions a
    # model, source or driver. The per-row waveModelInputSource the
    # NCSS CSV was asked for never arrives (rows stay 6-wide), so the
    # .das attributes are the record. Empty list = not stated.
    fc_attrs = []
    for name, val in re.findall(r'(\w+)\s+"([^"]{1,200})";', das):
        if re.search(r"model|source|driv|input", name + " " + val, re.I):
            fc_attrs.append(f"{name}={val}")
    fc_attrs = fc_attrs[:20]
    points = {}
    for label, meta in MOP_POINTS.items():
        try:
            nc = _mop_csv(MOP_BASE + f"{label}_nowcast.nc?var=waveHs&var=waveTp&var=waveDp&var=waveDm"
                          f"&var=waveFlagPrimary&var=waveFlagSecondary&var=waveModelInputSource"
                          f"&time_start={t0.strftime(fmt)}&time_end={t1.strftime(fmt)}&accept=csv")
            time.sleep(0.25)
            fc = _mop_csv(MOP_BASE + f"{label}_forecast.nc?var=waveHs&var=waveTp&var=waveDp&var=waveDm"
                          f"&var=waveFlagPrimary&temporal=all&accept=csv")
            time.sleep(0.25)
            points[label] = {**meta, "depth_m": 10.0, "nowcast": nc, "forecast": fc}
        except Exception as e:
            points[label] = {**meta, "error": f"{type(e).__name__}: {e}"}
    return {
        "source": "CDIP MOP v1.1 alongshore, THREDDS NCSS",
        "attribution": "Data courtesy of CDIP, Scripps Institution of Oceanography (https://cdip.ucsd.edu/)",
        "label": "model-as-truth: modeled Hs at 10 m depth, not surf face height",
        "forecast_issued": m.group(1) if m else None,
        "forecast_attrs": fc_attrs,
        "nowcast_day": target,
        "points": points,
    }


def main():
    day = sys.argv[1] if len(sys.argv) > 1 else datetime.now(PT).strftime("%Y-%m-%d")
    doc = {
        "meta": {
            "date": day,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "collector": "server/collect_archive.py v5",
            "note": "Daily verification snapshot. v5 adds the usgs section (river discharge via the OGC API). See data/archive/README.md.",
        },
        "ours": section(our_doc),
        "nws_srf": section(nws_srf),
        "openmeteo": section(openmeteo),
        "ndbc": section(ndbc),
        "coops": section(coops),
        "usgs": section(lambda: usgs(day)),
        "ochca": section(ochca),
        "cdip_mop": section(lambda: cdip_mop(day)),
    }
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    outdir = os.environ.get("SOCAL_ARCHIVE_DIR") or os.path.join(root, "data", "archive")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, f"{day}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    summary = {k: v.get("status") for k, v in doc.items() if isinstance(v, dict)}
    print(f"{path} ({os.path.getsize(path)} bytes) {summary}")


if __name__ == "__main__":
    main()
