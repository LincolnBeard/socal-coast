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
when the wettest of its three nearest working gauges recorded >= 0.20 in in
72 hours (the OC Health rain advisory threshold). The gauge feed
gives cumulative window totals (1h..7d), not an hourly series, so the
engine bounds the rain end time: the longest window that is already
dry (<= 0.01 in) is how long ago the rain ended at the latest, and the
clock runs 72 hours from there. Conservative on purpose: it clears
late, never early.

Entry points: coast_server.py (any host) and api/*.py (Vercel).
"""

import csv
import hashlib
import io
import json
import math
import os
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

PT = ZoneInfo("America/Los_Angeles")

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

BUOY_POS = {"46222": (33.614, -118.314), "46224": (33.178, -117.472),
            "46086": (32.49, -118.052)}  # NDBC station table


def parse_buoy(station):
    """Latest row of the NDBC .spec feed: swell split from wind waves.
    Water temperature comes from the .txt feed (the .spec feed has
    none); the station position is NDBC's published one, so clients
    can say how far the buoy is from the break."""
    wtmp_f = None
    try:
        mtxt = fetch(f"https://www.ndbc.noaa.gov/data/realtime2/{station}.txt")
        for line in mtxt.splitlines():
            if not line or line.startswith("#"):
                continue
            p = line.split()
            if len(p) > 14:
                try:
                    wtmp_f = round(float(p[14]) * 9 / 5 + 32, 1)
                except ValueError:
                    wtmp_f = None
            break
    except Exception:
        wtmp_f = None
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
            "lat": BUOY_POS.get(station, (None, None))[0],
            "lon": BUOY_POS.get(station, (None, None))[1],
            "wtmp_f": wtmp_f,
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

WINDOWS = [(1, "1h"), (3, "3h"), (6, "6h"), (12, "12h"), (24, "24h"), (48, "48h"), (72, "72h"), (96, "96h")]
RAIN_THRESHOLD_IN = 0.20   # OC Health issues its rain advisory at 0.20 in
DRY_IN = 0.01              # a window at or below this counts as dry
RAINING_IN = 0.02          # 1h total at or above this means it is still raining
ADVISORY_HOURS = 72


def _present(gauge_in, key):
    v = gauge_in.get(key)
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def storm_total(gauge_in):
    """Best 72h-scale total from whatever windows the gauge publishes.
    Some networks omit the 72h window entirely (None); cumulative totals
    must be non-decreasing, so the max of the published 24h/48h/72h
    values is the honest storm total. When 72h itself is missing, the
    96h total stands in for it: 96h >= the true 72h, so the call clears
    late, never early (most gauges in the feed publish 96h but not
    72h). The 7d window is not used: at least one feed publishes garbage
    there. Returns None when the gauge published no usable window at
    all: no data is unknown, not clean."""
    vals = [v for v in (_present(gauge_in, k) for k in ("24h", "48h", "72h")) if v is not None]
    if _present(gauge_in, "72h") is None and _present(gauge_in, "96h") is not None:
        vals.append(_present(gauge_in, "96h"))
    return max(vals) if vals else None


def runoff_status(gauge_in, now):
    """gauge_in: the gauge's cumulative window totals dict. Returns the
    spot's water status. See the module docstring for the model."""
    if not gauge_in:
        return {"state": "unknown"}
    g72 = storm_total(gauge_in)
    if g72 is None:
        return {"state": "unknown"}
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
        score -= 35; why.append("Waves under 1 ft, likely too small to catch much.")
    elif total_ft <= 3:
        why.append("Waves are in the 1 to 3 ft sweet spot.")
    elif total_ft <= 4.5:
        score -= 30; why.append("Waves over 3 ft.")
    else:
        score -= 65; why.append("Waves over 4.5 ft offshore, serious size.")
    if windwave_ft is not None and windwave_ft >= 3 and swell_ft is not None and windwave_ft > swell_ft:
        why.append(f"Wind waves {windwave_ft:.1f} ft stacked on the swell, mixed up and rough.")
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


WATER_CAP_SCORE = 20


def apply_water_cap(scored, runoff, posted=False):
    """Mirror of waterCap in docs/surf.js: while the water is dirty,
    rain is actively washing runoff in, or the county has the beach
    posted, the verdict may not call the spot good. The water reason
    leads the why list."""
    state = (runoff or {}).get("state")
    if state not in ("dirty", "raining") and not posted:
        return scored
    out = dict(scored)
    out["score"] = min(out["score"], WATER_CAP_SCORE)
    out["verdict"] = "Skip it"
    reason = ("Water: dirty from rain." if state == "dirty"
              else "Water: rain is washing runoff in." if state == "raining"
              else "Water: county posting in effect.")
    out["why"] = [reason] + [w for w in out.get("why") or []
                             if not w.startswith("Water:")]
    return out


NO_RAIN_CAP_SCORE = 74


def apply_no_rain_cap(scored, runoff):
    """Mirror of noRainCap in docs/surf.js: with no rain reading the
    runoff state is unknown, so the verdict may not be "Good to go".
    It drops to the top of the "Pick your window" band; lower verdicts
    stand as they are."""
    if (runoff or {}).get("state") != "unknown" or scored.get("verdict") != "Good to go":
        return scored
    out = dict(scored)
    out["score"] = min(out["score"], NO_RAIN_CAP_SCORE)
    out["verdict"] = "Pick your window"
    out["why"] = ["Water: no rain data."] + list(out.get("why") or [])
    return out


# ---------------- runoff outlook (fitted model, private parameters) --
# Spec: research/outlook-model-spec.md. Per break, the fit gives the
# probability a storm dirties the water, a Kaplan-Meier clearance
# curve, and a dry-weather baseline; the live engine's storm total and
# rain-end bound drive it. The parameter table is private material
# under the lockdown and is never committed. It reaches this code
# three ways, in order: the SOCAL_OUTLOOK_PARAMS env var (JSON), the
# SOCAL_OUTLOOK_PARAMS_FILE env var (a path; the archive collector on
# the owner's machine uses it), or an outlook_params.json file placed
# beside this module at deploy time. Without parameters the outlook
# is absent and the flat engine stands alone. Only the level, the
# window dates, and a one-line reason ever leave the server, so the
# table cannot be rebuilt from responses.

OUTLOOK_HIGH = 0.30
OUTLOOK_ELEVATED_MIN = 0.10
OUTLOOK_ELEVATED_OVER_BASELINE = 0.05
OUTLOOK_HORIZON_DAYS = 21

_outlook_breaks = None
_outlook_tried = False
_outlook_params_sha256 = None


def _load_outlook_breaks():
    global _outlook_breaks, _outlook_tried, _outlook_params_sha256
    if _outlook_tried:
        return _outlook_breaks
    _outlook_tried = True
    raw = os.environ.get("SOCAL_OUTLOOK_PARAMS")
    if not raw:
        path = os.environ.get("SOCAL_OUTLOOK_PARAMS_FILE")
        if not path:
            cand = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "outlook_params.json")
            path = cand if os.path.exists(cand) else None
        if path:
            try:
                with open(path) as f:
                    raw = f.read()
            except Exception:
                raw = None
    if raw:
        try:
            doc = json.loads(raw)
            if isinstance(doc, dict) and isinstance(doc.get("breaks"), dict):
                _outlook_breaks = doc["breaks"]
                # Model version identity for archive provenance: a
                # hash of the exact parameter-table bytes loaded.
                # The hash proves which table issued a call without
                # carrying any fitted value.
                _outlook_params_sha256 = hashlib.sha256(
                    raw.encode("utf-8")).hexdigest()
        except Exception:
            _outlook_breaks = None
    return _outlook_breaks


def outlook_model_version_hash():
    """SHA-256 of the loaded outlook parameter table, or None when
    no parameters are loaded. Provenance only; never a value."""
    _load_outlook_breaks()
    return _outlook_params_sha256


# ---------------- storm ledger ----------------
# The gauge feed publishes only trailing windows, so on its own the
# outlook forgets a storm about 72 hours after the rain ends, while
# the fitted curves run to 21 days. The ledger is the server's memory
# of the last storm at each gauge: the largest storm total observed
# and the latest instant the rain can have ended (the observation
# time minus the runoff engine's dry-window bound, so a storm's age
# counts from its latest plausible end and the call clears late,
# never early). It lives in the public repo at data/storms/ledger.json
# (rain observations only, no fitted material) and is written through
# the same GitHub token as the feedback store. Every part of it is
# best-effort: a missing ledger or a failed write degrades the
# outlook to the gauge-only behavior, never to an error.
# SOCAL_STORM_LEDGER_FILE points at a local file instead (the archive
# collector and tests use it).

STORM_LEDGER_PATH = "data/storms/ledger.json"
STORM_LEDGER_RAW = ("https://raw.githubusercontent.com/LincolnBeard/"
                    "socal-coast/main/" + STORM_LEDGER_PATH)
STORM_LEDGER_TTL_S = 600
STORM_MERGE_GAP_H = 96      # dry gap under which two wet spells read as one storm
STORM_SAVE_MIN_S = 60       # at most one ledger write per minute per instance

_ledger = None
_ledger_at = 0.0
_ledger_dirty = False
_ledger_saved_at = 0.0


def _parse_iso(s):
    try:
        d = datetime.fromisoformat(s)
    except Exception:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _age_hours(now, end):
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return (now - end).total_seconds() / 3600.0


def _ledger_load():
    global _ledger, _ledger_at
    import time
    if _ledger is not None and time.monotonic() - _ledger_at < STORM_LEDGER_TTL_S:
        return _ledger
    doc = None
    path = os.environ.get("SOCAL_STORM_LEDGER_FILE")
    if path:
        try:
            with open(path) as f:
                doc = json.load(f)
        except Exception:
            doc = None
    if doc is None:
        try:
            doc = fetch_json(STORM_LEDGER_RAW, timeout=10)
        except Exception:
            doc = None
    if not (isinstance(doc, dict) and isinstance(doc.get("gauges"), dict)):
        doc = {"gauges": {}}
    _ledger = doc
    _ledger_at = time.monotonic()
    return _ledger


def _ledger_observe(gid, storm_in, runoff, now, pos=None):
    """Fold one live gauge observation into the ledger. Only an
    observation at or over the advisory threshold counts as a storm.
    Marks the ledger dirty only on a material change, so writes stay
    rare: a new storm, a size that grew, or an end bound that moved.
    pos is the gauge's (lat, lon), kept with its storm so the memory
    still counts on a day the feed leaves that gauge out."""
    global _ledger_dirty
    if not gid:
        return
    known = _ledger_load()["gauges"].get(gid)
    if known and pos and known.get("lat") is None:
        known.update(lat=pos[0], lon=pos[1])
        _ledger_dirty = True
    state = (runoff or {}).get("state")
    if state not in ("raining", "dirty"):
        return
    if storm_in is None or storm_in < RAIN_THRESHOLD_IN:
        return
    led = _ledger_load()
    dry_h = 0 if state == "raining" else ADVISORY_HOURS - (runoff.get("hours_left") or 0)
    end_latest = now - timedelta(hours=dry_h)
    old = led["gauges"].get(gid)
    old_end = _parse_iso((old or {}).get("end_latest"))
    if old and old_end and _age_hours(end_latest, old_end) <= STORM_MERGE_GAP_H:
        size = max(old.get("size_in") or 0, storm_in)
        moved_h = abs(_age_hours(end_latest, old_end))
        if size - (old.get("size_in") or 0) >= 0.05 or moved_h >= 6:
            _ledger_dirty = True
    else:
        size = storm_in
        _ledger_dirty = True
    led["gauges"][gid] = {"size_in": round(size, 3),
                          "end_latest": end_latest.isoformat(),
                          "last_obs": now.isoformat()}
    if pos:
        led["gauges"][gid].update(lat=pos[0], lon=pos[1])


def _ledger_storm(gid, now):
    """The remembered storm for a gauge, when it is still inside the
    outlook horizon: (size_in, age_days) or None."""
    if not gid:
        return None
    ent = _ledger_load()["gauges"].get(gid)
    if not ent:
        return None
    end = _parse_iso(ent.get("end_latest"))
    size = ent.get("size_in") or 0
    if not end or size < RAIN_THRESHOLD_IN:
        return None
    age_h = _age_hours(now, end)
    if age_h < -24 or age_h > OUTLOOK_HORIZON_DAYS * 24:
        return None
    return size, max(0, int(age_h // 24))


def _remembered_storms(near, working_ids, lat, lon, now):
    """Remembered storms around a break: [(size_in, age_days, gauge id)].
    The near gauges count, and so does a gauge missing from today's feed
    when it would be one of the three nearest: gauges drop in and out of
    the feed, and their storms must not go with them."""
    ids = [g.get("id") for g in near if g.get("id")]
    gone = [(_km(e, lat, lon), gid)
            for gid, e in _ledger_load()["gauges"].items()
            if gid not in working_ids and e.get("lat") is not None
            and _km(e, lat, lon) <= GAUGE_MAX_KM]
    ranked = sorted(gone + [(_km(g, lat, lon), g.get("id")) for g in near],
                    key=lambda x: x[0])[:GAUGES_NEAR]
    ids += [gid for km, gid in ranked if gid and gid not in ids]
    return [(*got, gid) for gid in ids
            for got in [_ledger_storm(gid, now)] if got]


def _ledger_save(now, force=False):
    global _ledger_dirty, _ledger_saved_at
    import time
    if not _ledger_dirty or _ledger is None:
        return
    if not force and time.monotonic() - _ledger_saved_at < STORM_SAVE_MIN_S:
        return
    _ledger_dirty = False
    _ledger_saved_at = time.monotonic()
    keep = {}
    for gid, e in _ledger["gauges"].items():
        end = _parse_iso(e.get("end_latest"))
        if end and _age_hours(now, end) <= (OUTLOOK_HORIZON_DAYS + 2) * 24:
            keep[gid] = e
    doc = {"v": 1, "gauges": keep}
    path = os.environ.get("SOCAL_STORM_LEDGER_FILE")
    if path:
        try:
            with open(path, "w") as f:
                json.dump(doc, f, indent=1, sort_keys=True)
        except Exception:
            pass
        return
    env_name = "SOCAL_FEEDBACK_" + "GITHUB_TOKEN"
    token = os.environ.get(env_name)
    if not token:
        return
    try:
        _gh_put_ledger(doc, token)
    except Exception:
        pass


def _gh_put_ledger(doc, token):
    """Read-merge-write the ledger through the GitHub contents API,
    mirroring the feedback store. The merge keeps, per gauge, the
    entry with the later last_obs, so two instances racing lose an
    update at worst, never an entry. One retry on a sha conflict."""
    import base64
    import urllib.error
    import urllib.request
    url = ("https://api.github.com/repos/LincolnBeard/socal-coast/contents/"
           + STORM_LEDGER_PATH)

    def gh(method, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "User-Agent": "socal-coast-server",
            "Content-Type": "application/json",
        })
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())

    for attempt in range(2):
        sha, merged = None, {"v": 1, "gauges": {}}
        try:
            cur = gh("GET")
            sha = cur.get("sha")
            remote = json.loads(base64.b64decode(cur["content"]).decode())
            if isinstance(remote, dict) and isinstance(remote.get("gauges"), dict):
                merged = remote
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
        for gid, e in doc["gauges"].items():
            cur_e = merged["gauges"].get(gid)
            if cur_e is None or (e.get("last_obs") or "") >= (cur_e.get("last_obs") or ""):
                merged["gauges"][gid] = e
        payload = {"message": "storm ledger update",
                   "content": base64.b64encode(
                       json.dumps(merged, indent=1, sort_keys=True).encode()).decode(),
                   "branch": "main"}
        if sha:
            payload["sha"] = sha
        try:
            gh("PUT", payload)
            return
        except urllib.error.HTTPError as e:
            if e.code not in (409, 422) or attempt == 1:
                raise


def _norm_name(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def _outlook_entry(name, lat, lon):
    breaks = _load_outlook_breaks()
    if not breaks:
        return None
    want = _norm_name(name)
    best, best_km = None, 0.6
    for bname, entry in breaks.items():
        if _norm_name(bname) == want:
            return entry
        pin = entry.get("pin")
        if pin and lat is not None and lon is not None:
            km = (((pin[0] - lat) * 111) ** 2 + ((pin[1] - lon) * 92) ** 2) ** 0.5
            if km < best_km:
                best, best_km = entry, km
    return best


# Which breaks a county posting is about. keys are whole words looked
# for in one posting entry; streets are the numbered streets a break
# stands for, counted only under a Newport Beach heading. The county
# writes "Newport Beach: 300 feet between 15 th and 16 th Streets", so
# neither the break's name nor "15th street" is ever in the text.
# Any Seal Beach posting counts for the pier: it is the only break there.
COUNTY_BREAKS = {
    "Seal Beach Pier": {"keys": ["seal beach"]},
    "Bolsa Chica": {"keys": ["bolsa chica"]},
    "Huntington Cliffs": {"keys": ["huntington cliffs"]},
    "Huntington Beach Pier": {"keys": ["huntington beach pier", "huntington pier"]},
    "Huntington Pier": {"keys": ["huntington beach pier", "huntington pier"]},
    "Magnolia Street": {"keys": ["magnolia"]},
    "River Jetties": {"keys": ["river jetties", "santa ana river", "huntington state beach"]},
    "56th Street": {"streets": (56, 56)},
    "54th Street": {"streets": (54, 54)},
    "40th Street": {"streets": (40, 40)},
    "36th Street": {"streets": (36, 36)},
    "Newport, low 30s": {"streets": (30, 34)},
    "Blackies": {"keys": ["blackies", "newport pier"], "streets": (20, 26)},
    "Newport Pier": {"keys": ["blackies", "newport pier"], "streets": (20, 26)},
    "Blackies / Newport Pier": {"keys": ["blackies", "newport pier"], "streets": (20, 26)},
    "15th Street": {"streets": (15, 15)},
    "The Wedge": {"keys": ["wedge"]},
    "Corona del Mar": {"keys": ["corona del mar"]},
    "Crystal Cove": {"keys": ["crystal cove"]},
    "Crescent Bay": {"keys": ["crescent bay"]},
    "Rockpile": {"keys": ["rockpile"]},
    "Thalia Street": {"keys": ["thalia"]},
    "Agate Street": {"keys": ["agate"]},
    "Brooks Street": {"keys": ["brooks"]},
    "Aliso Beach": {"keys": ["aliso"]},
    "Salt Creek": {"keys": ["salt creek"]},
    "Doheny State Beach": {"keys": ["doheny", "san juan creek"]},
    "Poche Beach": {"keys": ["poche"]},
    "204s": {"keys": ["204s"]},
    "San Clemente Pier": {"keys": ["san clemente pier"]},
    "T-Street": {"keys": ["t street"]},
    "San Clemente State Beach": {"keys": ["san clemente state beach"]},
    "San Onofre": {"keys": ["san onofre"]},
    "Cottons": {"keys": ["cottons", "san mateo", "trestles"]},
    "Upper Trestles": {"keys": ["san mateo", "trestles"]},
    "Middles": {"keys": ["san mateo", "trestles"]},
    "Lower Trestles": {"keys": ["san mateo", "trestles"]},
    "Church": {"keys": ["church", "san mateo", "trestles"]},
}

# The page names a place once and lets the entries after it inherit it.
_COUNTY_PLACES = ("seal beach", "surfside", "sunset beach", "huntington harbour",
                  "huntington harbor", "huntington beach", "newport bay",
                  "newport beach", "laguna beach", "dana point",
                  "capistrano beach", "san clemente")
_COUNTY_BOILERPLATE = ("ocean and bay waters are", "ocean or bay water advisories are",
                       "no ocean", "click a")
_POSTED_ON = r"\((?:posted|updated) on [^)]*\)"


def _county_entries(text):
    """One county section split into its postings: [(place, words)].
    Words the parser cannot date still come back as an entry."""
    kept = " ".join(p for p in re.split(r"(?<=[.)])\s+", text or "")
                    if not p.lower().startswith(_COUNTY_BOILERPLATE)
                    and "currently in effect" not in p.lower())
    kept = re.sub(r"(\d)\s+(st|nd|rd|th)\b", r"\1\2", kept)
    out, place = [], None
    for m in re.finditer(r"(.+?)(" + _POSTED_ON + r"|$)", kept):
        words = m.group(0).strip()
        if not m.group(1).strip(" ."):
            continue
        low = m.group(1).lower()
        heads = re.findall(r"\b(" + "|".join(_COUNTY_PLACES) + r")\s*(?::|\s[\u2013\u2014-]\s)", low)
        named = re.match(r"\s*([a-z\u2019' ]{3,40}):", low)
        if heads:
            place = heads[-1]
        elif named:
            place = named.group(1).strip()
        said = [p for p in _COUNTY_PLACES if p in low]
        out.append((place if heads or named or not said else said[-1], words))
    return out


def _county_streets(hay):
    """Numbered streets in a normalized entry, as (first, last) pairs."""
    if not re.search(r"\b(streets?|sts?)\b", hay):
        return []
    n = r"(\d{1,3})(?:st|nd|rd|th)"
    spans = [(int(a), int(a)) for a in re.findall(r"\b" + n + r"\b", hay)]
    street = r"(?: streets?| st)?"
    for pat in (r"\bbetween (\d{1,3})(?:st|nd|rd|th)?" + street + r" and " + n + r"\b",
                r"\b" + n + street + r" (?:to|through|thru) " + n + r"\b"):
        for a, b in re.findall(pat, hay):
            spans.append((min(int(a), int(b)), max(int(a), int(b))))
    return spans


def _entry_matches(want, place, words):
    hay = _norm_name(re.sub(_POSTED_ON, "", words))
    if any(re.search(r"\b" + re.escape(k) + r"\b", hay)
           for k in want.get("keys") or []):
        return True
    if not want.get("streets") or place != "newport beach":
        return False
    lo, hi = want["streets"]
    return any(a <= hi and b >= lo for a, b in _county_streets(hay))


def _county_breaks(sections):
    """{break: [the county's own words]} for every break now posted."""
    entries = [e for text in sections for e in _county_entries(text)]
    out = {}
    for name, want in COUNTY_BREAKS.items():
        words = [w for place, w in entries if _entry_matches(want, place, w)]
        if words:
            out[name] = words
    return out


# The older whole-page search, kept beside the entry matcher so that a
# page laid out in a new way cannot drop a posting it used to find.
_OUTLET_POSTING_KEYS = {
    "river jetties": ["river jetties", "santa ana river"],
    "aliso beach": ["aliso"],
    "salt creek": ["salt creek"],
    "doheny state beach": ["doheny", "san juan creek"],
    "poche beach": ["poche"],
    "san onofre": ["san onofre", "san onofre creek"],
    "cottons": ["san mateo", "cottons"],
    "upper trestles": ["san mateo"],
    "middles": ["san mateo"],
    "lower trestles": ["san mateo", "lower trestles"],
    "church": ["san mateo", "church"],
}


def _county_posted(name, county):
    if not county:
        return False
    want = _norm_name(name)
    if any(_norm_name(b) == want for b in county.get("breaks") or {}):
        return True
    postings = (county.get("postings") or "").lower()
    if not postings:
        return False
    keys = _OUTLET_POSTING_KEYS.get(want) or [want]
    return any(k and k in postings for k in keys)


def _km_survival(steps, t):
    s = 1.0
    for day, val in steps:
        if t >= day:
            s = val
        else:
            break
    return s


def _outlook_p(entry, storm_in):
    pe = entry.get("p_exceed") or {}
    if pe.get("use_buckets"):
        for b in pe.get("buckets") or []:
            lo = b.get("lo") or 0
            hi = b.get("hi")
            if storm_in >= lo and (hi is None or hi >= 90 or storm_in < hi):
                return b.get("p")
    return pe.get("rate")


def _outlook_curve(entry, storm_in):
    """The compiled risk curve for this storm size, when the entry
    carries one: total exceedance risk per day since the storm, the
    dry baseline already blended in. Bucket boundaries mirror
    _outlook_p; a bucket without its own curve is absent here and the
    caller falls back to the entry's overall curve, then to the
    component formula."""
    rc = entry.get("risk_curve")
    if not isinstance(rc, dict):
        return None
    for b in rc.get("buckets") or []:
        lo = b.get("lo") or 0
        hi = b.get("hi")
        if storm_in >= lo and (hi is None or hi >= 90 or storm_in < hi):
            if b.get("curve"):
                return b["curve"]
            break
    return rc.get("curve")


def _outlook_risk(entry, storm_in, t, partial, runoff):
    base = (entry.get("dry_baseline") or {}).get("rate") or 0.0
    if storm_in is None or storm_in < RAIN_THRESHOLD_IN:
        return base
    p = _outlook_p(entry, storm_in)
    if p is None:
        return base
    if partial:
        # No fitted clearance curve: the level rides the flat engine.
        # While the flat rule still calls the water dirty (or rain is
        # falling), the exceedance probability stands; then baseline.
        return p if runoff and runoff.get("state") in ("dirty", "raining") else base
    curve = _outlook_curve(entry, storm_in)
    if curve:
        # The compiled curve is the fit's own day-by-day risk, served
        # as estimated. The component formula below cannot express a
        # day-0 risk above p + (1 - p) * base, which sits below the
        # observed day-0 failure rate at most breaks; that cap, not
        # the fit, was the v2 calibration defect.
        return curve[max(0, min(int(t), len(curve) - 1))]
    steps = (entry.get("clearance") or {}).get("km_optimistic") or []
    s = _km_survival(steps, t)
    return p * s + (1 - p * s) * base


def _outlook_level(r, base):
    if r >= OUTLOOK_HIGH:
        return "high"
    if r >= max(OUTLOOK_ELEVATED_MIN, base + OUTLOOK_ELEVATED_OVER_BASELINE):
        return "elevated"
    return "low"


def _outlook_reason(entry, level, posted, storm=False):
    if posted:
        return "County posting in effect for this beach. OC Health has the official status."
    base = (entry.get("dry_baseline") or {}).get("rate") or 0.0
    if level == "high":
        if entry.get("outlet"):
            return "Creek mouth: after rain this size, samples here usually fail for a week or more."
        return "After rain this size, samples here usually fail for days."
    if level == "elevated":
        return "After rain this size, this break fails more often than usual."
    if base >= 0.04:
        n = max(2, round(1 / base))
        return f"Typical for this break, which still fails about 1 in {n} samples in dry weather."
    if storm:
        # A storm is in the record and the model still calls it low:
        # say what that means next to a dirty flat-rule call instead
        # of "typical", which read as reassurance (audit W-3).
        return "Nothing beyond the 72-hour rule."
    return "Typical for this break."


def _outlook_compute(name, lat, lon, gauges, county, now):
    """Internal outlook computation. Returns the wire outlook plus the
    risk r exactly as issued and its inputs, for the Rule 5 private
    probability mirror (research/RULE5_PACKET.md). Never served: the
    wire shape stays level/window/reason only (spec section 6)."""
    entry = _outlook_entry(name, lat, lon)
    if not entry:
        return None
    status = entry.get("status") or ""
    if status.startswith("insufficient"):
        return None
    partial = status.startswith("partial")
    near, working_ids = near_gauges(gauges, lat, lon)
    gauge = pick_gauge(gauges, lat, lon) if gauges else None
    gin = gauge.get("in") if gauge else None
    runoff = runoff_status(gin, now)
    storm_in = storm_total(gin) if gin else None
    posted = _county_posted(name, county)
    base = (entry.get("dry_baseline") or {}).get("rate") or 0.0
    gid = gauge.get("id") if gauge else None
    for g in near:
        _ledger_observe(g.get("id"), storm_total(g["in"]),
                        runoff_status(g["in"], now), now, (g["lat"], g["lon"]))
    live = (runoff.get("state") in ("raining", "dirty")
            and storm_in is not None and storm_in >= RAIN_THRESHOLD_IN)
    if runoff.get("state") == "dirty":
        dry_h = ADVISORY_HOURS - (runoff.get("hours_left") or 0)
        t_now = max(0, int(dry_h // 24))
    else:
        t_now = 0
    # Every storm that could still be dirtying this break: the one the
    # reporting gauge sees now, and the ones remembered at the gauges
    # around it for the curve's full horizon. The riskiest one makes the
    # call each day. Not the largest: a newer, smaller storm can score
    # higher, and one wet gauge must not hide its neighbor's storm.
    # Partial breaks keep riding the flat engine alone, as the spec has
    # them. storm_source and storm_gauge_id are archive provenance.
    storms = [(storm_in, t_now, "live_gauge", gid)] if live else []
    if not partial:
        storms += [(size, age, "storm_ledger", g)
                   for size, age, g in _remembered_storms(
                       near, working_ids, lat, lon, now)]
    _ledger_save(now)
    if not storms:
        if runoff.get("state") == "unknown" and not posted:
            return None
        storms = [(storm_in, 0, "none", None)]
    by_storm = [[_outlook_risk(entry, size, age + d, partial, runoff)
                 for d in range(OUTLOOK_HORIZON_DAYS + 1)]
                for size, age, _, _ in storms]
    lead = max(range(len(storms)), key=lambda i: by_storm[i][0])
    storm_in, t_now, storm_source, storm_gid = storms[lead]
    levels = [_outlook_level(max(day), base) for day in zip(*by_storm)]
    level = "high" if posted else levels[0]
    window = None
    if not partial and levels[0] != "low":
        today = now.date()
        start = next((d for d in range(len(levels)) if levels[d] != "high"), None)
        end = next((d for d in range(len(levels)) if levels[d] == "low"), None)
        frm = today + timedelta(days=start if start is not None else OUTLOOK_HORIZON_DAYS)
        window = {"from": max(frm, today).isoformat(),
                  "to": (today + timedelta(days=end)).isoformat() if end is not None else None}
    reason = _outlook_reason(entry, level, posted,
                             storm=storm_in is not None
                             and storm_in >= RAIN_THRESHOLD_IN)
    if county is None and level == "low":
        # Only the rain part of the call is known.
        reason = "County status unavailable. This covers rain only."
    return {"outlook": {"level": level, "window": window, "reason": reason},
            "r": by_storm[lead][0], "level_pre_county": levels[0],
            "county_posted": bool(posted), "county_known": county is not None,
            "storm_in": storm_in,
            "storm_day_t": t_now, "storm_source": storm_source,
            "storm_gauge_id": storm_gid,
            "model_version_hash": outlook_model_version_hash(),
            "runoff_state": (runoff or {}).get("state"),
            "gauge_id": gid, "status": status, "partial": partial}


def outlook_for(name, lat, lon, gauges, county, now):
    """The fitted runoff outlook for one break, or None when the break
    has no fit or the gauge feed cannot support a call. Wire shape
    only (spec section 6): level, window dates, one-line reason."""
    got = _outlook_compute(name, lat, lon, gauges, county, now)
    return got["outlook"] if got else None


def all_outlook_risks(now=None):
    """Per-break risk r as issued, for the Rule 5 private mirror only.
    Not wired to any API route; r never leaves the server on the wire."""
    now = now or datetime.now().astimezone()
    breaks = _load_outlook_breaks()
    if not breaks:
        return {"updated": now.isoformat(), "breaks": []}
    try:
        gauges = fetch_json(GAUGES_API).get("gauges") or []
    except Exception:
        gauges = []
    county = county_latest()
    out = []
    for name, entry in sorted(breaks.items()):
        pin = entry.get("pin")
        if not pin:
            continue
        got = _outlook_compute(name, pin[0], pin[1], gauges, county, now)
        if got:
            row = {"name": name, "pin": pin}
            row.update(got)
            out.append(row)
    _ledger_save(now, force=True)
    return {"updated": now.isoformat(), "breaks": out}


def all_outlooks_with_provenance(now=None):
    """Outlooks plus per-break provenance, for the archive collector.

    Same computation and same wire outlook as all_outlooks(); the
    provenance block (storm size/age, gauge id, ledger-vs-live
    source, county-posted flag, model version hash) and the
    explicit outlook_status are archive material, never served.
    The risk r is not included. An empty result is labeled with
    why (no parameters, no breaks computed, partial coverage) so
    an empty day is a diagnosable hole, not a quiet ok."""
    now = now or datetime.now().astimezone()
    breaks = _load_outlook_breaks()
    diag = {"params_loaded": bool(breaks),
            "model_version_hash": outlook_model_version_hash(),
            "expected_breaks": 0, "computed_breaks": 0,
            "gauge_feed_ok": False, "county_feed_ok": False}
    if not breaks:
        return {"updated": now.isoformat(), "breaks": [],
                "outlook_status": "empty_no_params",
                "provenance_diagnostics": diag}
    expected = [name for name, entry in breaks.items()
                if entry.get("pin")
                and not (entry.get("status") or "").startswith(
                    "insufficient")]
    diag["expected_breaks"] = len(expected)
    try:
        gauges = fetch_json(GAUGES_API).get("gauges") or []
        diag["gauge_feed_ok"] = bool(gauges)
    except Exception:
        gauges = []
    county = county_latest()
    diag["county_feed_ok"] = bool(county)
    out = []
    for name, entry in sorted(breaks.items()):
        pin = entry.get("pin")
        if not pin:
            continue
        got = _outlook_compute(name, pin[0], pin[1], gauges, county, now)
        if got:
            out.append({
                "name": name, "pin": pin, "outlook": got["outlook"],
                "provenance": {
                    "storm_size_in": got["storm_in"],
                    "storm_age_days": got["storm_day_t"],
                    "gauge_id": got["gauge_id"],
                    "storm_source": got["storm_source"],
                    "storm_gauge_id": got["storm_gauge_id"],
                    "county_posted": got["county_posted"],
                    "county_known": got["county_known"],
                    "model_version_hash": got["model_version_hash"],
                    "partial": got["partial"],
                    "runoff_state": got["runoff_state"],
                }})
    _ledger_save(now, force=True)
    diag["computed_breaks"] = len(out)
    if not out:
        status = "empty_no_breaks_computed"
    elif len(out) < len(expected):
        status = "partial_coverage"
    else:
        status = "ok"
    return {"updated": now.isoformat(), "breaks": out,
            "outlook_status": status,
            "provenance_diagnostics": diag}


def all_outlooks(now=None):
    """Outlooks for every fitted or partial break, for /api/outlooks.
    The client joins its spots to these by name or pin. Wire shape
    unchanged: name, pin, outlook only."""
    doc = all_outlooks_with_provenance(now)
    return {"updated": doc["updated"],
            "breaks": [{"name": b["name"], "pin": b["pin"],
                        "outlook": b["outlook"]}
                       for b in doc["breaks"]]}


# ---------------- NWS surf zone forecast ----------------

ALERT_RANK = ("WARNING", "ADVISORY", "HAZARDS STATEMENT")


def srf_alerts(zone):
    """Every warning, advisory and beach hazards statement headline in
    the zone text, most serious first. Mirrored in docs/surf.js
    (srfAlerts)."""
    found = [" ".join(a.split()) for a in re.findall(
        r"\.\.\.([A-Z][A-Z\s]*?(?:WARNING|ADVISORY|HAZARDS STATEMENT)[^.]*)\.\.\.", zone)]
    live = [a for a in found if not re.search(r"CANCEL|EXPIRED", a)]
    return sorted(live, key=lambda a: next(i for i, k in enumerate(ALERT_RANK) if k in a))


def parse_srf():
    lst = fetch_json("https://api.weather.gov/products/types/SRF/locations/SGX")
    pid = lst["@graph"][0]["id"]
    text = fetch_json(f"https://api.weather.gov/products/{pid}")["productText"]
    m = re.search(r"Orange County Coastal Areas-(.*?)(?=\nCAZ\d|\$\$)", text, re.S)
    if not m:
        return None
    zone = m.group(1)
    out = {"source": "NWS San Diego, Surf Zone Forecast, Orange County Coastal Areas"}
    alerts = srf_alerts(zone)
    if alerts:
        # Clock and zone letters stay capitals, as in the app (alertCase).
        out["advisory"] = re.sub(r"\b(Am|Pm|Pst|Pdt)\b", lambda m: m.group().upper(), "; ".join(alerts).title())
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

GAUGE_MAX_KM = 50        # farther than this a gauge says nothing about the break
GAUGES_NEAR = 3          # how many working gauges speak for a break
DEAD_SEASON_IN = 1.0     # rain nearby that a working gauge could not have missed


def _dead_gauge(g, near):
    """A gauge at exactly zero for the season while one of the gauges
    around it has had an inch or more is broken, not dry (Newport Yacht
    Basin is a water-level station that always reports zeros)."""
    gin = g.get("in") or {}
    return (_present(gin, "season") == 0 and storm_total(gin) == 0
            and any((_present(x.get("in") or {}, "season") or 0) >= DEAD_SEASON_IN
                    for x in near))


def _km(g, lat, lon):
    return (((g["lat"] - lat) * 111) ** 2 + ((g["lon"] - lon) * 92) ** 2) ** 0.5


def near_gauges(gauges, lat, lon):
    """The three nearest working gauges, nearest first, and the ids of
    every working gauge in reach. See pick_gauge for what counts."""
    by = sorted(gauges or [], key=lambda g: (g["lat"] - lat) ** 2 + (g["lon"] - lon) ** 2)
    usable = [g for g in by if _km(g, lat, lon) <= GAUGE_MAX_KM
              and storm_total(g.get("in") or {}) is not None]
    working = [g for g in usable if not _dead_gauge(g, usable[:8])]
    return working[:GAUGES_NEAR], {g.get("id") for g in working}


def pick_gauge(gauges, lat, lon):
    """The reporting gauge for a spot: of the three nearest working
    gauges, the one with the highest storm total. Strictly-nearest is
    fragile in this feed, and picking the wettest of the near gauges is
    robust and conservative, which is the right bias for a runoff call.

    A gauge that publishes no usable total never takes one of the three
    places: on Dec 29, 2026 the feed added 209 stations with only a
    "today" total, and they crowded the working gauges out. Neither does
    a dead one (_dead_gauge). With no working gauge in reach the nearest
    station is returned as it is, and one with no total reads unknown.
    Mirrored in docs/surf.js (nearGauge)."""
    near, _ = near_gauges(gauges, lat, lon)
    if near:
        return max(near, key=lambda g: storm_total(g["in"]))
    # Nothing to go on: a station with no total, so the call is unknown.
    by = sorted(gauges, key=lambda g: (g["lat"] - lat) ** 2 + (g["lon"] - lon) ** 2)
    return next((g for g in by if storm_total(g.get("in") or {}) is None), None)


def next_tide():
    # Predictions come back in station-local time (lst_ldt). Both the
    # begin date and the parsed times must be read in Pacific time;
    # host-local readings shift the answer by the host's offset (the
    # audit's S1: wrong by hours on a UTC host).
    ymd = datetime.now(PT).strftime("%Y%m%d")
    url = ("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=predictions"
           f"&application=socal-coast&begin_date={ymd}&range=48&datum=MLLW&station=9410580"
           "&time_zone=lst_ldt&units=english&interval=hilo&format=json")
    preds = fetch_json(url).get("predictions") or []
    now_ts = time.time()
    for p in preds:
        t = datetime.strptime(p["t"], "%Y-%m-%d %H:%M").replace(tzinfo=PT)
        if t.timestamp() > now_ts:
            return {"kind": "High" if p["type"] == "H" else "Low",
                    "ft": float(p["v"]), "when": t.isoformat()}
    return None


# ---------------- CDIP MOP nearshore model ----------------
# Modeled significant wave height at 10 m depth at the break itself
# (CDIP MOP v1.1 alongshore, THREDDS NCSS point queries; the spot to
# point matching is research/cdip-mop-access.md Appendix C). Values
# are served exactly as returned, in meters; clients convert for
# display and credit CDIP, per its terms. Doheny's point sits outside
# the harbor mouth, so it is flagged as a proxy wherever it surfaces.
MOP_BASE = "https://thredds.cdip.ucsd.edu/thredds/ncss/point/cdip/model/MOP_alongshore/"
MOP_SPOTS = [
    ("Seal Beach Pier", "OC660", False), ("Bolsa Chica", "OC580", False),
    ("Huntington Cliffs", "OC544", False), ("Huntington Pier", "OC515", False),
    ("Huntington Beach Pier", "OC515", False), ("Magnolia Street", "OC483", False),
    ("River Jetties", "OC463", False), ("56th Street", "OC451", False),
    ("54th Street", "OC450", False), ("40th Street", "OC441", False),
    ("36th Street", "OC438", False), ("Blackies / Newport Pier", "OC427", False),
    ("Blackies", "OC427", False), ("Newport Pier", "OC425", False),
    ("Newport, low 30s", "OC447", False), ("15th Street", "OC419", False),
    ("The Wedge", "OC381", False), ("Corona del Mar", "OC376", False),
    ("Crystal Cove", "OC337", False), ("Crescent Bay", "OC285", False),
    ("Rockpile", "OC274", False), ("Thalia Street", "OC259", False),
    ("Agate Street", "OC249", False), ("Brooks Street", "OC218", False),
    ("Aliso Beach", "OC219", False), ("Salt Creek", "OC175", False),
    ("Doheny State Beach", "OC113", True), ("Poche Beach", "OC077", False),
    ("204s", "OC045", False), ("San Clemente Pier", "OC043", False),
    ("T-Street", "OC039", False), ("San Clemente State Beach", "OC019", False),
    ("San Onofre", "D1177", False), ("Cottons", "OC008", False),
    ("Upper Trestles", "OC003", False), ("Middles", "D1210", False),
    ("Lower Trestles", "D1207", False), ("Church", "D1202", False),
]
_mop_cache = {}


def _mop_latest(label):
    now = datetime.now(timezone.utc)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    url = (MOP_BASE + f"{label}_nowcast.nc?var=waveHs&var=waveTp&var=waveDp"
           f"&time_start={(now - timedelta(hours=6)).strftime(fmt)}"
           f"&time_end={now.strftime(fmt)}&accept=csv")
    rows = list(csv.reader(io.StringIO(fetch(url, timeout=30))))
    if len(rows) < 2:
        return None
    keys = [h.split("[")[0].strip() for h in rows[0]]

    def num(d, k):
        try:
            f = float(d.get(k) or "")
        except ValueError:
            return None
        return None if f != f else f

    for r in reversed(rows[1:]):
        d = dict(zip(keys, r))
        hs = num(d, "waveHs")
        if hs is None:
            continue
        tp, dp = num(d, "waveTp"), num(d, "waveDp")
        return {"point": label,
                "t": re.sub(r":00Z$", "Z", (d.get("time") or "").strip()),
                "hs_m": round(hs, 3),
                "tp_s": None if tp is None else round(tp, 1),
                "dp_deg": None if dp is None else round(dp)}
    return None


def _mop_doc(label, proxy):
    hit = _mop_cache.get(label)
    if hit and time.time() - hit[0] < 1200:
        doc = hit[1]
    else:
        try:
            doc = _mop_latest(label)
        except Exception:
            doc = None
        _mop_cache[label] = (time.time(), doc)
    return {**doc, "proxy": proxy} if doc else None


def mop_for(name):
    key = _norm_name(name)
    for disp, label, proxy in MOP_SPOTS:
        if _norm_name(disp) == key:
            return _mop_doc(label, proxy)
    return None


def all_mop():
    labels = {}
    for _disp, label, proxy in MOP_SPOTS:
        labels.setdefault(label, proxy)
    items = list(labels.items())
    with ThreadPoolExecutor(max_workers=8) as ex:
        docs = dict(zip([k for k, _v in items],
                        ex.map(lambda kv: _mop_doc(kv[0], kv[1]), items)))
    return {"updated": datetime.now(timezone.utc).isoformat(),
            "breaks": [{"name": disp, "mop": docs[label]}
                       for disp, label, _p in MOP_SPOTS if docs.get(label)]}


# ---------------- CDIP MOP partitions (/api/partitions) ----------------
# Per-break wave components partitioned from the MOP nowcast spectrum
# (brief: research/PARTITION_TILE_BRIEF.md, Kevin approved widening
# 2026-12-18). Same CDIP model output as /api/mop, split along
# frequency with the engine's peak-valley logic (server/engine/
# partition.py, verified 2026-12-06: band mean direction
# atan2(b1, a1) is a coming-from compass direction, and
# 4*sqrt(sum E*bw) reproduces waveHs to ~1e-7). The logic is copied
# here so the deployed file set (coast.py + api/*.py) stays
# self-contained; keep the two in step if either changes.
# Components are derived from public model output only: no fitted
# parameters, nothing private. At most three per break, ordered by
# energy; a component that does not exist is absent, never invented.
# On any per-break failure the MOP bulk rides as one component with
# kind "bulk" and the failure recorded in "error", so the client
# labels it combined rather than presenting a fabricated split.
MOP_DODS = "https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/"
_part_meta_cache = {"at": 0, "by_label": None}
_PART_QC_TOL = 0.05        # reconstructed Hs vs waveHs (engine gate)
_PART_MIN_HS_M = 0.1       # partitions below this are dropped (engine)
_PART_MAX_REL_DEG = 85.0   # partitions further off the shore normal drop
_PART_WIND_MAX_TP = 8.0    # Tp below this is wind sea (engine label)
_PART_FIXED_CUTS_HZ = (0.08, 0.125)


def _parse_opendap_ascii(text):
    """Minimal OPeNDAP .ascii parser (arrays and scalars), mirroring
    engine/net.py parse_ascii for the variables used here."""
    body = text.split("-" * 45, 1)[-1]
    out = {}
    for block in re.split(r"\n\s*\n", body):
        lines = [ln for ln in block.strip().splitlines() if ln.strip()]
        if not lines:
            continue
        first = lines[0].strip()
        sm = re.match(r"^([A-Za-z_][\w.]*),\s*(.+)$", first)
        if sm and not first.startswith("["):
            for ln in lines:
                sm = re.match(r"^([A-Za-z_][\w.]*),\s*(.+)$", ln.strip())
                if sm:
                    out[sm.group(1)] = _opendap_value(sm.group(2))
            continue
        m = re.match(r"^([A-Za-z_][\w.]*)((?:\[\d+\])+)$", first)
        if not m:
            continue
        dims = [int(d) for d in re.findall(r"\d+", m.group(2))]
        flat = []
        for ln in lines[1:]:
            ln = re.sub(r"^(?:\[\d+\])+,?\s*", "", ln.strip())
            for row in csv.reader(io.StringIO(ln), skipinitialspace=True):
                flat.extend(_opendap_value(t) for t in row if t != "")
        out[m.group(1)] = _opendap_reshape(flat, dims)
    return out


def _opendap_value(tok):
    tok = tok.strip()
    if tok.startswith('"'):
        return tok.strip('"').rstrip("_")
    try:
        return float(tok)
    except ValueError:
        return tok.rstrip("_")


def _opendap_reshape(flat, dims):
    if len(dims) <= 1:
        return flat
    step = len(flat) // dims[0]
    return [_opendap_reshape(flat[i * step:(i + 1) * step], dims[1:])
            for i in range(dims[0])]


def _mop_site_meta():
    """label -> (site index, shore normal) from the nowcast aggregate.
    Static metadata; cached in-process for a day."""
    if _part_meta_cache["by_label"] and time.time() - _part_meta_cache["at"] < 86400:
        return _part_meta_cache["by_label"]
    d = _parse_opendap_ascii(fetch(
        MOP_DODS + "socal_alongshore_nowcast.nc.ascii?metaSiteLabel,metaShoreNormal",
        timeout=30))
    by_label = {}
    for i, lab in enumerate(d["metaSiteLabel"]):
        sn = d["metaShoreNormal"][i]
        by_label[lab] = (i, None if sn is None or sn <= -999.0 else sn)
    _part_meta_cache.update(at=time.time(), by_label=by_label)
    return by_label


def _part_segments(E):
    """Peak-valley split of band indices (engine partition.segments)."""
    n = len(E)
    pk = []
    for i in range(n):
        left = E[i - 1] if i > 0 else -1.0
        right = E[i + 1] if i < n - 1 else -1.0
        if E[i] > 0 and E[i] >= left and E[i] > right:
            pk.append(i)
    if not pk:
        return [list(range(n))]
    changed = True
    while changed and len(pk) > 1:
        changed = False
        for j in range(len(pk) - 1):
            a, b = pk[j], pk[j + 1]
            if not min(E[a:b + 1]) < 0.5 * min(E[a], E[b]):
                pk.pop(j if E[a] < E[b] else j + 1)
                changed = True
                break
    cuts = []
    for j in range(len(pk) - 1):
        a, b = pk[j], pk[j + 1]
        v = min(range(a, b + 1), key=lambda i: E[i])
        cuts.append(v + 1 if E[a] >= E[b] else v)
    bounds = [0] + cuts + [n]
    return [list(range(bounds[k], bounds[k + 1]))
            for k in range(len(bounds) - 1) if bounds[k + 1] > bounds[k]]


def _part_describe(freq, bw, E, a1, b1, idx):
    w = [E[i] * bw[i] for i in idx]
    m0 = sum(w)
    ipk = max(idx, key=lambda i: E[i])
    dv = [(a1[i], b1[i], wi) for i, wi in zip(idx, w)
          if a1[i] is not None and b1[i] is not None]
    mdir = sum(x[2] for x in dv)
    if mdir > 0:
        dp = math.degrees(math.atan2(
            sum(x[1] * x[2] for x in dv) / mdir,
            sum(x[0] * x[2] for x in dv) / mdir)) % 360.0
    else:
        dp = None
    return {"hs_m": 4.0 * math.sqrt(max(m0, 0.0)), "m0": m0,
            "tp_s": 1.0 / freq[ipk], "dp_deg": dp}


def _part_kept(parts, shore_normal):
    kept = []
    for p in parts:
        if p["hs_m"] < _PART_MIN_HS_M:
            continue
        if p["dp_deg"] is not None and shore_normal is not None:
            rel = (p["dp_deg"] - shore_normal + 180.0) % 360.0 - 180.0
            if abs(rel) > _PART_MAX_REL_DEG:
                continue
        kept.append(p)
    return kept


def partition_spectrum(freq, bw, energy, a1, b1, wave_hs, shore_normal):
    """Partition one nowcast spectrum into at most three components,
    ordered by energy descending. Raises ValueError on QC failure
    (reconstructed Hs more than 5% from waveHs) so the caller falls
    back to labeled bulk instead of serving a bad split."""
    E = [e if e is not None and e > -999.0 else 0.0 for e in energy]
    a1 = [None if v is None or v <= -999.0 else v for v in a1]
    b1 = [None if v is None or v <= -999.0 else v for v in b1]
    hs_rec = 4.0 * math.sqrt(max(sum(e * b for e, b in zip(E, bw)), 0.0))
    if not wave_hs or wave_hs <= 0 or abs(hs_rec - wave_hs) / wave_hs >= _PART_QC_TOL:
        raise ValueError(f"partition QC: reconstructed {hs_rec:.3f} m "
                         f"vs waveHs {wave_hs}")
    kept = _part_kept([_part_describe(freq, bw, E, a1, b1, s)
                       for s in _part_segments(E)], shore_normal)
    if not kept or len(kept) > 3:
        # Fixed frequency cuts (engine fallback): also the cap path,
        # so three components still quadrature-sum to the spectrum.
        lo, hi = _PART_FIXED_CUTS_HZ
        segs = [[i for i, f in enumerate(freq) if f < lo],
                [i for i, f in enumerate(freq) if lo <= f < hi],
                [i for i, f in enumerate(freq) if f >= hi]]
        kept = _part_kept([_part_describe(freq, bw, E, a1, b1, s)
                           for s in segs if s], shore_normal)
    kept.sort(key=lambda p: -p["m0"])
    return [{"hs_m": round(p["hs_m"], 3), "tp_s": round(p["tp_s"], 1),
             "dp_deg": None if p["dp_deg"] is None else round(p["dp_deg"], 1),
             "kind": "wind_sea" if p["tp_s"] < _PART_WIND_MAX_TP else "swell"}
            for p in kept[:3]]


def _partitions_point(label, meta, time_idx):
    """Components for one MOP point at the given nowcast time index.
    Raises on any fetch/partition failure; caller records fallback."""
    idx, shore_normal = meta[label]
    sl = f"[{idx}:1:{idx}]"
    ti = f"[{time_idx}:1:{time_idx}]"
    spec = ["waveEnergyDensity", "waveA1Value", "waveB1Value"]
    tv = ",".join([f"{v}{ti}{sl}" for v in ("waveHs", "waveTp", "waveDp")]
                  + [f"{v}{ti}[0:1:19]{sl}" for v in spec])
    url = (MOP_DODS + "socal_alongshore_nowcast.nc.ascii?"
           f"waveTime{ti},waveFrequency,waveBandwidth,{tv}")
    d = _parse_opendap_ascii(fetch(url, timeout=30))

    def clean(v):
        return None if v is None or (isinstance(v, float) and (v != v or v <= -999.0)) else v

    hs = clean(d["waveHs"][0][0])
    if hs is None:
        raise ValueError("waveHs missing at latest nowcast step")
    comps = partition_spectrum(
        d["waveFrequency"], d["waveBandwidth"],
        [clean(v) for v in (row[0] for row in d["waveEnergyDensity"][0])],
        [clean(v) for v in (row[0] for row in d["waveA1Value"][0])],
        [clean(v) for v in (row[0] for row in d["waveB1Value"][0])],
        hs, shore_normal)
    if not comps:
        raise ValueError("no partition above the minimum height")
    t = datetime.fromtimestamp(int(d["waveTime"][0]), timezone.utc)
    return {"t": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "components": comps}


def _partitions_doc(label, proxy, meta, time_idx):
    try:
        return _partitions_point(label, meta, time_idx)
    except Exception as e:
        bulk = _mop_doc(label, proxy)
        if bulk and bulk.get("hs_m") is not None:
            return {"t": bulk["t"], "error": str(e),
                    "components": [{"hs_m": bulk["hs_m"], "tp_s": bulk["tp_s"],
                                     "dp_deg": bulk["dp_deg"], "kind": "bulk"}]}
        return {"t": None, "error": str(e), "components": []}


def all_partitions():
    meta = _mop_site_meta()
    d = _parse_opendap_ascii(fetch(
        MOP_DODS + "socal_alongshore_nowcast.nc.ascii?waveTime", timeout=30))
    time_idx = len(d["waveTime"]) - 1
    labels = {}
    for _disp, label, proxy in MOP_SPOTS:
        labels.setdefault(label, proxy)
    items = list(labels.items())
    with ThreadPoolExecutor(max_workers=8) as ex:
        docs = dict(zip([k for k, _v in items],
                        ex.map(lambda kv: _partitions_doc(kv[0], kv[1], meta, time_idx),
                               items)))
    return {"updated": datetime.now(timezone.utc).isoformat(),
            "breaks": [{"name": disp, **docs[label]}
                       for disp, label, _p in MOP_SPOTS]}


BUOY_MAX_AGE_H = 3


def buoy_too_old(time_utc, model_ft, now):
    """Mirror of buoyTooOld in docs/surf.js: past 3 hours a buoy reading
    no longer sets the call, provided the offshore model has a height to
    take over with."""
    t = _parse_iso(time_utc)
    return (t is not None and model_ft is not None
            and (now - t).total_seconds() > BUOY_MAX_AGE_H * 3600)


def model_sea(lat, lon, now):
    """The offshore model's sea state right now, in the buoy dict's
    shape: the same fields, hour and fallbacks loadSpot reads in
    docs/surf.js."""
    doc = fetch_json("https://marine-api.open-meteo.com/v1/marine?latitude=%s&longitude=%s"
                     "&current=wave_height&hourly=swell_wave_height,swell_wave_period,wind_wave_height"
                     "&forecast_days=1&timezone=America%%2FLos_Angeles" % (lat, lon))
    hourly, hour = doc.get("hourly") or {}, now.astimezone(PT).hour

    def at(key):
        vals = hourly.get(key) or []
        return vals[min(hour, len(vals) - 1)] if vals else None

    def feet(m):
        return None if m is None else m * 3.28084
    swell = feet(at("swell_wave_height"))
    total = feet((doc.get("current") or {}).get("wave_height"))
    return {"wvht_ft": swell if total is None else total, "swell_ft": swell,
            "swell_period": at("swell_wave_period"), "windwave_ft": feet(at("wind_wave_height"))}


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
    county = county_latest()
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
        runoff = runoff_status(gauge.get("in") if gauge else None, now)
        # The model is only asked for when the reading is already old.
        sea = None
        if buoy_too_old(buoy.get("time_utc"), 0, now):
            try:
                sea = model_sea(spot["lat"], spot["lon"], now)
            except Exception:
                pass
            if not sea or sea["wvht_ft"] is None:
                sea = None
        scored = apply_no_rain_cap(
            apply_water_cap(score_spot(sea or buoy, wind), runoff,
                            _county_posted(spot["name"], county)), runoff)
        try:
            outlook = outlook_for(spot["name"], spot["lat"], spot["lon"],
                                  gauges, county, now)
        except Exception:
            outlook = None
        try:
            mop = mop_for(spot["name"])
        except Exception:
            mop = None
        spots.append({
            "name": spot["name"], "lat": spot["lat"], "lon": spot["lon"],
            "buoy": buoy or None,
            # Set only when the model, not the buoy, made the call.
            "model_sea": sea,
            "wind": wind,
            "tide_next": tide,
            "gauge": ({"name": gauge.get("short") or gauge.get("name")} if gauge else None),
            "runoff": runoff,
            "outlook": outlook,
            "mop": mop,
            **scored,
        })
    _ledger_save(now, force=True)
    return {"updated": now.isoformat(), "nws": nws,
            "basin_buoy": buoys.get("46086"), "spots": spots}




def county_status():
    """Live OC Health beach postings from ocbeachinfo.com, parsed the
    same way the verification archive collector parses them. postings
    concatenates the section texts that are in effect, so clients can
    match beach names against what the county actually posted.

    Raises when any section has no text. The page prints a sentence
    under every heading even when nothing is posted, so an empty one
    means we could not read it, and the app must say the status is
    unavailable rather than "Not county-posted"."""
    req = urllib.request.Request("https://ocbeachinfo.com/", headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        html_doc = r.read().decode("utf-8", "replace")
    t = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", html_doc)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s+", " ", t.replace("&nbsp;", " ")).strip()
    parts = {}
    for name, nxt in (("closures", "WARNINGS"), ("warnings", "ADVISORIES"),
                      ("advisories", "The Environmental Health staff advises")):
        m = re.search(re.escape(name.upper()) + r"[:\s]([\s\S]*?)" + re.escape(nxt), t)
        seg = m.group(1).strip() if m else ""
        # Never cut: on a stormy day the last postings would be lost.
        parts[name] = {
            "none_in_effect": ("currently in effect" in seg and seg.lower().startswith(("ocean", "no ocean"))) or "No ocean" in seg,
            "text": seg,
        }
    missing = [name for name, p in parts.items() if not p["text"]]
    if missing:
        raise ValueError("county page unreadable: no text for "
                         + ", ".join(missing))
    live = [p["text"] for p in parts.values() if not p["none_in_effect"]]
    return {"ok": True, "fetched_at": datetime.now(timezone.utc).isoformat(),
            "source": "https://ocbeachinfo.com/", "sections": parts,
            "postings": " ".join(live), "breaks": _county_breaks(live)}


COUNTY_MAX_STALE_S = 6 * 3600   # same reach as /api/county
_county_good = {"doc": None, "at": 0.0}


def county_latest():
    """The county page for the outlooks: a fresh read, else the last
    good one for up to six hours, else None. None means we do not know,
    never that nothing is posted."""
    try:
        doc = county_status()
        _county_good.update(doc=doc, at=time.time())
        return doc
    except Exception:
        if _county_good["doc"] and time.time() - _county_good["at"] < COUNTY_MAX_STALE_S:
            return _county_good["doc"]
        return None
