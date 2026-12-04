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
             verdicts (and half the industry's) are built from.
  ndbc       The day's observations from buoys 46222 and 46224, the
             offshore truth swell forecasts get scored against.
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
    # collector shares an egress IP with the live app. Pace and retry.
    import time
    last = None
    for wait in (0, 8, 25):
        if wait:
            time.sleep(wait)
        try:
            return get_json(url, timeout=45)
        except Exception as e:
            last = e
    raise last


def openmeteo():
    import time
    out = {}
    for spot in coast.SPOTS:
        lat, lon = spot["lat"], spot["lon"]
        marine = get_json_slow(
            "https://marine-api.open-meteo.com/v1/marine"
            f"?latitude={lat}&longitude={lon}"
            "&hourly=swell_wave_height,swell_wave_period,swell_wave_direction,wind_wave_height"
            "&forecast_days=6&timezone=America%2FLos_Angeles")
        time.sleep(2)
        wind = get_json_slow(
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            "&hourly=wind_speed_10m,wind_direction_10m"
            "&forecast_days=6&timezone=America%2FLos_Angeles&wind_speed_unit=mph")
        time.sleep(2)
        out[spot["name"]] = {"marine_hourly": marine.get("hourly"),
                             "wind_hourly": wind.get("hourly")}
    return {"spots": out}


def ndbc():
    out = {}
    for stn in ("46222", "46224"):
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
        out[stn] = {"latest": rows[0] if rows else None, "rows_tail": rows[:50],
                    "spec_rows": spec_rows[:50]}
    return {"stations": out}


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
        "nowcast_day": target,
        "points": points,
    }


def main():
    day = sys.argv[1] if len(sys.argv) > 1 else datetime.now(PT).strftime("%Y-%m-%d")
    doc = {
        "meta": {
            "date": day,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "collector": "server/collect_archive.py v3",
            "note": "Daily verification snapshot. See data/archive/README.md.",
        },
        "ours": section(our_doc),
        "nws_srf": section(nws_srf),
        "openmeteo": section(openmeteo),
        "ndbc": section(ndbc),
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
