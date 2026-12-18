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
             the returned grid cell per spot, plus named models
             fetched for all spots in one call each, so Rule 6 can
             score forecasters by name. From v6 (swarm review 1
             item 2, 2026-12-18): ecmwf_wam01 (all-null every
             archived day, not served) is replaced by ecmwf_wam025,
             archived labeled height-only (partitions expected
             null); GFS Wave joins as ncep_gfswave025 (id verified
             served by swarm review 1); secondary swell period and
             direction are archived beside the height; per-call
             HTTP status/headers metadata is recorded so a 429 day
             is diagnosable from the file alone; and best-match
             identity is labeled by identical-series comparison
             against the named models, or recorded undetermined.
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
import urllib.error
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
        out = {"status": "error", "error": f"{type(e).__name__}: {e}"}
        meta = getattr(e, "http_meta", None)
        if meta is not None:
            out["http"] = meta
        return out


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


class HttpCallError(Exception):
    """A failed HTTP call carrying its status/headers metadata, so
    the archive file alone can diagnose e.g. a 429 day (v6)."""

    def __init__(self, message, http_meta):
        super().__init__(message)
        self.http_meta = http_meta


def _header_subset(headers):
    keep = {}
    for k, v in (headers or {}).items():
        lk = k.lower()
        if ("ratelimit" in lk or "rate-limit" in lk
                or lk in ("retry-after", "content-type")):
            keep[lk] = v
    return keep


def get_json_meta(url, timeout=30):
    """One JSON GET. Returns (doc, {status, headers}); failures
    raise HttpCallError with the same metadata shape."""
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            meta = {"status": r.status,
                    "headers": _header_subset(r.headers)}
            return json.loads(r.read().decode("utf-8", "replace")), meta
    except urllib.error.HTTPError as e:
        meta = {"status": e.code, "headers": _header_subset(e.headers)}
        detail = ""
        try:
            body = json.loads(e.read().decode("utf-8", "replace"))
            detail = str(body.get("reason") or "")[:200]
        except Exception:
            pass
        raise HttpCallError(
            f"HTTP {e.code}" + (f": {detail}" if detail else ""), meta)
    except Exception as e:
        raise HttpCallError(f"{type(e).__name__}: {e}",
                            {"status": None, "headers": {}})


def get_json_slow_meta(url):
    # Open-Meteo's free tier rate-limits bursts (429s), and this
    # collector shares an egress IP with the live app. Pace and retry
    # with a longer ladder than v3: the 429s on 2026-12-03 and
    # 2026-12-05 erased the section those days. Ladder unchanged in
    # v6; every attempt's status/headers are recorded.
    attempts = []
    last = None
    for wait in (0, 10, 30, 90, 240):
        if wait:
            time.sleep(wait)
        try:
            doc, meta = get_json_meta(url, timeout=45)
            attempts.append(meta)
            return doc, {**meta, "attempts": attempts}
        except HttpCallError as e:
            attempts.append(e.http_meta)
            last = e
    raise HttpCallError(str(last),
                        {**last.http_meta, "attempts": attempts})


def get_json_slow(url):
    return get_json_slow_meta(url)[0]


MARINE_VARS = ("wave_height,swell_wave_height,swell_wave_period,"
               "swell_wave_direction,wind_wave_height,"
               "secondary_swell_wave_height,secondary_swell_wave_period,"
               "secondary_swell_wave_direction")
# ecmwf_wam01 answered all-null on every archived day through
# 2026-12-18 (not served); v6 replaces it with ecmwf_wam025, which
# serves wave_height only, partitions null, and is labeled so.
# ncep_gfswave025 (GFS Wave) verified served by swarm review 1
# (2026-12-17). meteofrance_wave unchanged.
OM_MODELS = {"ecmwf_wam025": "ECMWF WAM 0.25 deg (height only)",
             "meteofrance_wave": "MFWAM (Meteo-France)",
             "ncep_gfswave025": "GFS Wave 0.25 deg"}
OM_MODEL_NOTES = {
    "ecmwf_wam025": "height only: wave_height served, partition "
                    "fields expected null; do not expect partitions",
    "meteofrance_wave": "full partitions",
    "ncep_gfswave025": "full partitions",
}


def _multi_meta(url):
    resp, meta = get_json_slow_meta(url)
    return ([resp] if isinstance(resp, dict) else resp), meta


def _multi(url):
    return _multi_meta(url)[0]


def _best_match_identity(spots, models):
    """Label which named model best-match resolved to, by exact
    wave_height series identity per spot. Resolved only when one
    model is identical at every compared spot (>=4 spots) and no
    other model is; otherwise explicitly undetermined (v6)."""
    identical = {}
    compared = {}
    for mid, per_spot in models.items():
        if "error" in per_spot:
            continue
        n_cmp = n_same = 0
        for name, sdoc in spots.items():
            best = (sdoc.get("marine_hourly") or {}).get("wave_height")
            other = ((per_spot.get(name) or {}).get("hourly") or {}) \
                .get("wave_height")
            if not best or not other:
                continue
            if not any(v is not None for v in best):
                continue
            if not any(v is not None for v in other):
                continue
            n_cmp += 1
            if list(best) == list(other):
                n_same += 1
        compared[mid] = n_cmp
        identical[mid] = n_same
    winners = [m for m in compared
               if compared[m] >= 4 and identical[m] == compared[m]]
    if len(winners) == 1:
        return {"status": "resolved", "resolved_to": winners[0],
                "method": "identical wave_height series at every "
                          "compared spot",
                "spots_compared": compared,
                "spots_identical": identical}
    return {"status": "undetermined", "resolved_to": None,
            "method": "identical wave_height series at every "
                      "compared spot (>=4 spots, unique model); "
                      "criterion not met, identity not guessed",
            "spots_compared": compared,
            "spots_identical": identical}


def openmeteo():
    # Every request is multi-location (all five spots in one call):
    # five Open-Meteo calls a day in total from v6 (marine, wind,
    # three named models; GFS Wave is the one added call). The free
    # tier rate-limits this shared egress IP hard (429s erased the
    # section on 2026-12-03 and 2026-12-05 under the old 12-call
    # shape), so call count is a reliability feature, not a nicety.
    lats = ",".join(str(s["lat"]) for s in coast.SPOTS)
    lons = ",".join(str(s["lon"]) for s in coast.SPOTS)
    marine, marine_http = _multi_meta(
        "https://marine-api.open-meteo.com/v1/marine"
        f"?latitude={lats}&longitude={lons}"
        f"&hourly={MARINE_VARS}"
        "&forecast_days=6&timezone=America%2FLos_Angeles")
    time.sleep(2)
    wind, wind_http = _multi_meta(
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
    http_calls = {"marine": marine_http, "wind": wind_http, "models": {}}
    for mid in OM_MODELS:
        try:
            resp, meta = _multi_meta(
                "https://marine-api.open-meteo.com/v1/marine"
                f"?latitude={lats}&longitude={lons}"
                f"&hourly={MARINE_VARS}&forecast_days=6"
                f"&timezone=America%2FLos_Angeles&models={mid}")
            http_calls["models"][mid] = meta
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
            meta = getattr(e, "http_meta", None)
            if meta is not None:
                http_calls["models"][mid] = meta
        time.sleep(2)
    return {"spots": out, "models": models, "model_labels": OM_MODELS,
            "model_notes": OM_MODEL_NOTES,
            "best_match_identity": _best_match_identity(out, models),
            "http_calls": http_calls}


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
    # v6: the same forcing attributes machine-readable, so the
    # forecast driver identity per day (WW3 vs ECMWF ecmwf_fc
    # input) is explicit without parsing "name=value" strings.
    # forecast_attrs above stays for scorer compatibility.
    global_attrs = {}
    gm = re.search(r"NC_GLOBAL\s*\{([\s\S]*?)\n\s*\}", das)
    if gm:
        for name, val in re.findall(r'(\w+)\s+"([^"]{1,500})";',
                                    gm.group(1)):
            global_attrs[name] = val
    init_file = global_attrs.get("MOP_initialization_file")
    forecast_driver = {
        "initialization_file": init_file,
        "driver": ("ecmwf" if init_file and "ecmwf" in init_file.lower()
                   else "ww3" if init_file and "ww3" in init_file.lower()
                   else None),
        "global_attrs": global_attrs,
        "note": "driver derived from MOP_initialization_file; null "
                "when the file does not name a known driver",
    }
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
        "forecast_driver": forecast_driver,
        "nowcast_day": target,
        "points": points,
    }


def main():
    day = sys.argv[1] if len(sys.argv) > 1 else datetime.now(PT).strftime("%Y-%m-%d")
    doc = {
        "meta": {
            "date": day,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "collector": "server/collect_archive.py v6",
            "note": "Daily verification snapshot. v6 source repair (swarm review 1 item 2): ecmwf_wam025 height-only replaces all-null ecmwf_wam01, GFS Wave (ncep_gfswave025) added, secondary swell period/direction archived, per-call HTTP metadata, best-match identity label, structured MOP forecast driver. See data/archive/README.md.",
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
