#!/usr/bin/env python3
"""SoCal Coast data server. Ours, from scratch, stdlib only.

One job: turn public coastal data into per-spot surf decisions for the
five spots the frontend ranks. Sources, all public, no keys:

  - NOAA NDBC buoys (.spec text feeds): measured swell height, period,
    direction, split from wind waves. 46222 San Pedro (north spots),
    46224 Oceanside Offshore (San Clemente), 46086 San Clemente Basin
    (regional context).
  - NOAA tides, station 9410580 Newport: next high/low.
  - Open-Meteo Forecast: spot wind.
  - NWS Surf Zone Forecast (SRFSGX, Orange County Coastal Areas):
    rip current risk, NWS surf height, water temperature.
  - Rain gauges for the runoff engine. TRANSITIONAL: read through the
    LA Rain aggregation of the LA County / regional ALERT networks
    until this server reads those public networks directly.

The runoff engine is the original piece. Rule, from standard OC Health
guidance: avoid ocean contact for 72 hours after rain. A spot is dirty
when its nearest gauge recorded >= 0.25 in in 72 hours. The gauge feed
gives cumulative window totals (1h..7d), not an hourly series, so the
engine bounds the rain end time: the longest window that is already
dry (<= 0.01 in) is how long ago the rain ended at the latest, and the
clock runs 72 hours from there. Conservative on purpose: it clears
late, never early.

Run:  PORT=8791 python3 coast_server.py
GET /api/spots   -> { updated, nws, spots: [...] }
GET /api/health  -> { ok: true }
Responses are cached 10 minutes; on upstream failure the last good
response is served stale rather than an error.
"""

import json
import math
import os
import re
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UA = {"User-Agent": "socal-coast-server (github.com/LincolnBeard/socal-coast)"}
M2FT = 3.28084
GAUGES_API = "https://api.larain.info/api/gauges"  # transitional, see docstring

SPOTS = [
    {"name": "Blackies / Newport Pier", "lat": 33.607, "lon": -117.929, "buoy": "46222"},
    {"name": "Newport, low 30s", "lat": 33.618, "lon": -117.945, "buoy": "46222"},
    {"name": "Huntington Pier", "lat": 33.655, "lon": -118.003, "buoy": "46222"},
    {"name": "Crystal Cove", "lat": 33.575, "lon": -117.842, "buoy": "46222"},
    {"name": "San Clemente Pier", "lat": 33.418, "lon": -117.622, "buoy": "46224"},
]
BUOYS = ["46222", "46224", "46086"]


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_json(url, timeout=20):
    return json.loads(fetch(url, timeout))


# ---------------- NDBC buoys ----------------

def parse_buoy(station):
    """Latest row of the NDBC .spec feed: swell split from wind waves."""
    txt = fetch(f"https://www.ndbc.noaa.gov/data/realtime2/{station}.spec")
    for line in txt.splitlines():
        if not line or line.startswith("#"):
            continue
        p = line.split()
        if len(p) < 15:
            continue
        def num(i):
            try:
                return float(p[i])
            except (ValueError, IndexError):
                return None
        # YY MM DD hh mm WVHT SwH SwP WWH WWP SwD WWD STEEPNESS APD MWD
        when = datetime(int(p[0]), int(p[1]), int(p[2]), int(p[3]), int(p[4]), tzinfo=timezone.utc)
        return {
            "station": station,
            "time_utc": when.isoformat(),
            "wvht_ft": round(num(5) * M2FT, 1) if num(5) else None,
            "swell_ft": round(num(6) * M2FT, 1) if num(6) else None,
            "swell_period": num(7),
            "swell_dir": p[10] if len(p) > 10 else None,
            "windwave_ft": round(num(8) * M2FT, 1) if num(8) else None,
            "windwave_period": num(9),
        }
    return None


# ---------------- runoff engine ----------------

WINDOWS = [(1, "1h"), (3, "3h"), (6, "6h"), (12, "12h"), (24, "24h"), (48, "48h"), (72, "72h")]
RAIN_THRESHOLD_IN = 0.25   # 72h total at or above this means runoff matters
DRY_IN = 0.01              # a window at or below this counts as dry
RAINING_IN = 0.02          # 1h total at or above this means it is still raining
ADVISORY_HOURS = 72


def _present(gauge_in, key):
    v = gauge_in.get(key)
    return v if isinstance(v, (int, float)) else None


def storm_total(gauge_in):
    """Best 72h-scale total from whatever windows the gauge publishes.
    Some networks omit the 72h window entirely (None); cumulative totals
    must be non-decreasing, so the max of the published 24h/48h/72h
    values is the honest storm total. The 7d window is not used: at
    least one feed publishes garbage there."""
    vals = [v for v in (_present(gauge_in, k) for k in ("24h", "48h", "72h")) if v is not None]
    return max(vals) if vals else 0


def runoff_status(gauge_in, now):
    """gauge_in: the gauge's cumulative window totals dict. Returns the
    spot's water status. See the module docstring for the model."""
    if not gauge_in:
        return {"state": "unknown"}
    g72 = storm_total(gauge_in)
    base = {"rain_24h_in": _present(gauge_in, "24h") or 0, "rain_72h_in": g72}
    if g72 < RAIN_THRESHOLD_IN:
        return {"state": "clean", **base}
    if (_present(gauge_in, "1h") or 0) >= RAINING_IN:
        return {"state": "raining", **base,
                "note": "Still raining. The 72 hour clock starts when the rain stops."}
    dry = None
    for hours, key in WINDOWS:
        v = _present(gauge_in, key)
        if v is not None and v <= DRY_IN:  # a missing window proves nothing
            dry = hours  # longest dry window bounds how long ago rain ended
    hours_left = ADVISORY_HOURS - (dry if dry is not None else 0)
    clears = now + timedelta(hours=hours_left)
    return {"state": "dirty", "hours_left": hours_left,
            "clears_at": clears.isoformat(), **base}


# ---------------- scoring (same model as the frontend) ----------------

def wind_class(direction, mph):
    if mph is None:
        return {"label": None, "good": 0, "mph": None, "dir": None}
    if mph < 6:
        return {"label": "Light", "good": 1, "mph": mph, "dir": direction}
    if 20 <= direction <= 130:
        return {"label": "Offshore", "good": 1, "mph": mph, "dir": direction}
    if 190 <= direction <= 320:
        return {"label": "Onshore", "good": -2 if mph > 14 else -1, "mph": mph, "dir": direction}
    return {"label": "Cross-shore", "good": 0, "mph": mph, "dir": direction}


def score_spot(buoy, wind):
    """Size is scored on the buoy's total significant height (WVHT):
    swell plus wind waves is what a surfer actually meets. The swell
    period still drives the quality notes."""
    why = []
    total_ft = buoy.get("wvht_ft") if buoy else None
    swell_ft = buoy.get("swell_ft") if buoy else None
    period = buoy.get("swell_period") if buoy else None
    windwave_ft = buoy.get("windwave_ft") if buoy else None
    if total_ft is None:
        return {"score": 0, "verdict": "No data", "why": ["Buoy feed unavailable right now."]}
    score = 100
    if total_ft < 0.7:
        score -= 35; why.append("Swell under 1 ft, likely too small to catch much.")
    elif total_ft <= 3:
        why.append("Swell is in the 1 to 3 ft sweet spot.")
    elif total_ft <= 4.5:
        score -= 30; why.append("Swell over 3 ft and building.")
    else:
        score -= 65; why.append("Swell over 4.5 ft offshore, serious size.")
    if windwave_ft is not None and windwave_ft >= 3 and swell_ft is not None and windwave_ft > swell_ft:
        why.append(f"Wind waves {windwave_ft} ft stacked on the swell, mixed up and rough.")
    if period is not None:
        if period >= 11:
            why.append(f"Clean {round(period)}s period.")
        elif period < 7:
            score -= 18; why.append(f"Short {round(period)}s period, choppy and weak.")
    if wind and wind.get("label"):
        if wind["good"] == 1:
            why.append(f"{wind['label'].lower()} wind at {round(wind['mph'])} mph.")
        elif wind["good"] < 0:
            score -= 30 if wind["good"] == -2 else 15
            why.append(f"{wind['label']} wind at {round(wind['mph'])} mph will rough it up.")
        if wind["mph"] and wind["mph"] > 22:
            score -= 20; why.append("Strong wind overall.")
    score = max(0, min(100, score))
    verdict = "Good to go" if score >= 75 else "Pick your window" if score >= 45 else "Skip it"
    return {"score": score, "verdict": verdict, "why": why}


# ---------------- NWS surf zone forecast ----------------

def parse_srf():
    lst = fetch_json("https://api.weather.gov/products/types/SRF/locations/SGX")
    pid = lst["@graph"][0]["id"]
    text = fetch_json(f"https://api.weather.gov/products/{pid}")["productText"]
    m = re.search(r"Orange County Coastal Areas-(.*?)(?=\nCAZ\d|\$\$)", text, re.S)
    if not m:
        return None
    zone = m.group(1)
    out = {"source": "NWS San Diego, Surf Zone Forecast, Orange County Coastal Areas"}
    adv = re.search(r"\.\.\.([A-Z][A-Z ]+?ADVISORY[^.]*)\.\.\.", zone)
    if adv:
        out["advisory"] = " ".join(adv.group(1).split()).title()
    rip = re.search(r"Rip Current Risk\*?\.*\s*(Low|Moderate|High)", zone, re.I)
    if rip:
        out["rip_risk"] = rip.group(1).capitalize()
    surf = re.search(r"Surf Height\.*\s*([0-9]+(?:\s*to\s*[0-9]+)?\s*feet)", zone, re.I)
    if surf:
        out["surf_height"] = " ".join(surf.group(1).split())
    temp = re.search(r"Water Temperature\.*\s*([0-9]+(?:\s*to\s*[0-9]+)?\s*degrees)", zone, re.I)
    if temp:
        out["water_temp"] = " ".join(temp.group(1).split())
    rem = re.search(r"Remarks\.*\s*(.+)", zone)
    if rem:
        out["remarks"] = rem.group(1).strip()
    return out


# ---------------- assembly ----------------

def pick_gauge(gauges, lat, lon):
    """The reporting gauge for a spot: of the three nearest gauges, the
    one with the highest storm total. Strictly-nearest is fragile in
    this feed: the closest gauge to Newport reports all zeros (it is a
    water-level station), and several networks omit windows. Picking
    the wettest of the near gauges is robust and conservative, which
    is the right bias for a runoff call."""
    near = sorted(gauges, key=lambda g: (g["lat"] - lat) ** 2 + (g["lon"] - lon) ** 2)[:3]
    if not near:
        return None
    return max(near, key=lambda g: storm_total(g.get("in") or {}))


def next_tide():
    now = datetime.now()
    ymd = now.strftime("%Y%m%d")
    url = ("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=predictions"
           f"&application=socal-coast&begin_date={ymd}&range=48&datum=MLLW&station=9410580"
           "&time_zone=lst_ldt&units=english&interval=hilo&format=json")
    preds = fetch_json(url).get("predictions") or []
    now_ts = time.time()
    for p in preds:
        t = datetime.strptime(p["t"], "%Y-%m-%d %H:%M").astimezone()
        if t.timestamp() > now_ts:
            return {"kind": "High" if p["type"] == "H" else "Low",
                    "ft": float(p["v"]), "when": t.isoformat()}
    return None


def build(now=None):
    now = now or datetime.now().astimezone()
    buoys = {}
    for st in BUOYS:
        try:
            buoys[st] = parse_buoy(st)
        except Exception:
            buoys[st] = None
    try:
        gauges = fetch_json(GAUGES_API).get("gauges") or []
    except Exception:
        gauges = []
    try:
        tide = next_tide()
    except Exception:
        tide = None
    try:
        nws = parse_srf()
    except Exception:
        nws = None
    spots = []
    for spot in SPOTS:
        buoy = buoys.get(spot["buoy"]) or {}
        wind = {"label": None, "good": 0, "mph": None, "dir": None}
        try:
            wx = fetch_json("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
                            "&current=wind_speed_10m,wind_direction_10m&timezone=America%%2FLos_Angeles"
                            "&wind_speed_unit=mph" % (spot["lat"], spot["lon"]))
            c = wx.get("current") or {}
            wind = wind_class(c.get("wind_direction_10m"), c.get("wind_speed_10m"))
        except Exception:
            pass
        gauge = pick_gauge(gauges, spot["lat"], spot["lon"]) if gauges else None
        scored = score_spot(buoy, wind)
        spots.append({
            "name": spot["name"], "lat": spot["lat"], "lon": spot["lon"],
            "buoy": buoy or None,
            "wind": wind,
            "tide_next": tide,
            "gauge": ({"name": gauge.get("short") or gauge.get("name")} if gauge else None),
            "runoff": runoff_status(gauge.get("in") if gauge else None, now),
            **scored,
        })
    return {"updated": now.isoformat(), "nws": nws,
            "basin_buoy": buoys.get("46086"), "spots": spots}


# ---------------- HTTP ----------------

_cache = {"body": None, "at": 0}
_lock = threading.Lock()
CACHE_TTL = 600


def spots_body():
    with _lock:
        if _cache["body"] and time.time() - _cache["at"] < CACHE_TTL:
            return _cache["body"]
        try:
            body = json.dumps(build()).encode()
            _cache.update(body=body, at=time.time())
            return body
        except Exception:
            if _cache["body"]:
                return _cache["body"]
            raise


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path.startswith("/api/spots"):
                body, ctype = spots_body(), "application/json"
            elif self.path.startswith("/api/health"):
                body, ctype = b'{"ok": true}', "application/json"
            else:
                body, ctype = b"SoCal Coast data server. See /api/spots", "text/plain"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:  # last resort: JSON error, never a hang
            body = json.dumps({"error": str(e)}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8791"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
