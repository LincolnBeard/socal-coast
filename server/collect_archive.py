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
             judged against. From v7 the full section text is
             archived (the old 1500-character cap was a silent-miss
             risk on a many-posting storm day) with heading/length
             diagnostics and the county posting-event ledger rows
             for the day (server/county_ledger.py, versioned frozen
             matcher; agreement reporting, never accuracy).
  cdip_mop   CDIP MOP nearshore model output for the five core
             spots: the settled nowcast day (archive date minus 2
             days, so every hour is past the model's 8-hour revision
             window), the WW3 forecast as issued, and from v7 the
             ECMWF forecast (ecmwf_fc) beside it, derived spectral
             partitions for all three products (band edges from
             product metadata, raw spectra hashed not stored), and
             driver attributes per product. This is the MOP
             scale-gap discriminating archive (swarm item 5): the
             outcome tree is archived in the section, and no
             correction is fitted or published. Labeled
             model-as-truth. Spec: research/cdip-mop-access.md.
  nwps       From v7: NWPS SWAN point spectra at the two truth
             buoys (SGX 46224, LOX 46222), derived partitions plus
             the raw file hash, never the raw spectra.
             Verification-only until the 14-cycle and 30-day
             paired gates pass (swarm item 11).
  pier_wind  From v8: measured wind at San Clemente Pier (volunteer
             station FW1327, via the NWS API), the three full local
             days before the archive date. Optional: an outage is
             recorded but never fails the day.

From v7 (Batch A archive infra, swarm items 5 and 8-12): every
section carries per-part capture times and an arm label. The
primary window is the scheduled 06:12 PT slot plus 60 minutes; a
section completing after it, or a run starting more than 30
minutes after the slot, is a late capture and lands in the
separate late_arm, never in the primary section slot and never in
the completeness numerator. HTTP retries use jittered backoff and
honor Retry-After, bounded by the primary deadline.
`--late-salvage` captures only the primary file's failed sections
into <date>.late.json and never touches the primary file.
Provenance assertions run on the assembled day (empty outlooks are
a labeled hole that fails, the Dec 13 shape) with an alarm on two
consecutive failed days; the result is archived in `health` and
printed for the cron report. Exit code stays 0 on source failure.

Deliberately NOT archived: Surfline forecasts. Whether their terms
allow archiving or publishing comparisons is unchecked; do not add
them until that is resolved.

Every section is independent: a failed source is recorded as
{"status": "error", ...} in the file, never silently skipped, and the
script still exits 0. Run: python3 server/collect_archive.py [date]
[--late-salvage] [--force-primary]. Output dir: SOCAL_ARCHIVE_DIR.
"""

import contextvars
import csv
import hashlib
import io
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive_health  # noqa: E402
import coast  # noqa: E402
import county_ledger  # noqa: E402
import spectral_partitions  # noqa: E402

UA = {"User-Agent": "socal-coast-archive/1.0 (daily verification snapshot)"}
PT = ZoneInfo("America/Los_Angeles")
COLLECTOR_VERSION = "v8"
EXPECTED_SECTIONS = list(archive_health.EXPECTED_SECTIONS_V7)
# Captured after the expected sections, and never counted in
# completeness or health: a volunteer station can go quiet.
OPTIONAL_SECTIONS = ["pier_wind"]
SCHEDULED_HOUR, SCHEDULED_MINUTE = 6, 12
PRIMARY_WINDOW_MIN = 60
PRIMARY_START_TOLERANCE_MIN = 30

# Per-section capture context: primary deadline + HTTP attempt log.
_capture_ctx = contextvars.ContextVar("capture_ctx", default=None)


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def _retry_after_seconds(headers):
    raw = None
    for k, v in (headers or {}).items():
        if k.lower() == "retry-after":
            raw = v
            break
    if raw is None:
        return None
    try:
        return max(0.0, float(raw))
    except (TypeError, ValueError):
        pass
    try:
        when = parsedate_to_datetime(raw)
        if when is not None:
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            return max(0.0, (when - datetime.now(timezone.utc))
                       .total_seconds())
    except Exception:
        pass
    return None


def _deadline():
    ctx = _capture_ctx.get()
    return ctx.get("deadline") if ctx else None


def _record_attempt(url, status, started, retry_after=None):
    ctx = _capture_ctx.get()
    if ctx is None:
        return
    parts = urllib.parse.urlsplit(url)
    ctx["http_attempts"].append({
        "url": f"{parts.scheme}://{parts.netloc}{parts.path}",
        "status": status,
        "started_at": started,
        "completed_at": _now_iso(),
        "retry_after_s": retry_after,
    })


def _sleep_within_deadline(wait):
    """Sleep wait seconds unless that crosses the primary deadline.
    Returns False when the wait was refused (deadline would pass)."""
    deadline = _deadline()
    if deadline is not None:
        remaining = (deadline - datetime.now(timezone.utc)).total_seconds()
        if wait > remaining:
            return False
    if wait > 0:
        time.sleep(wait)
    return True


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
                or lk in ("retry-after", "content-type",
                          "last-modified")):
            keep[lk] = v
    return keep


def get_bytes(url, timeout=30, attempts=4):
    """GET with jittered backoff, Retry-After honored, bounded by
    the primary deadline. Retries 429/5xx and network errors only;
    other 4xx fail at once. Every attempt is logged to the section
    capture record."""
    last = None
    for attempt in range(attempts):
        started = _now_iso()
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                _record_attempt(url, r.status, started,
                                _retry_after_seconds(r.headers))
                return body
        except urllib.error.HTTPError as e:
            retry_after = _retry_after_seconds(e.headers)
            _record_attempt(url, e.code, started, retry_after)
            meta = {"status": e.code, "headers": _header_subset(e.headers)}
            last = HttpCallError(f"HTTP {e.code}", meta)
            if e.code != 429 and e.code < 500:
                raise last
            wait = max(retry_after or 0.0,
                       (2, 6, 18)[min(attempt, 2)]
                       * random.uniform(0.5, 1.5))
        except Exception as e:
            _record_attempt(url, None, started)
            last = HttpCallError(
                f"{type(e).__name__}: {e}",
                {"status": None, "headers": {}})
            wait = (2, 6, 18)[min(attempt, 2)] * random.uniform(0.5, 1.5)
        if attempt == attempts - 1 or not _sleep_within_deadline(wait):
            raise last
    raise last


def get(url, timeout=30):
    return get_bytes(url, timeout=timeout).decode("utf-8", "replace")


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


def run_section(name, fn, deadline, primary_eligible):
    """Run one section with per-part capture timing. The arm is
    primary only when the run started in the primary slot and the
    section completed by the primary deadline."""
    ctx = {"deadline": deadline, "http_attempts": []}
    token = _capture_ctx.set(ctx)
    started = datetime.now(timezone.utc)
    try:
        out = section(fn)
    finally:
        _capture_ctx.reset(token)
    completed = datetime.now(timezone.utc)
    arm = ("primary" if primary_eligible and completed <= deadline
           else "late")
    out["capture"] = {
        "section": name,
        "started_at": started.isoformat(),
        "completed_at": completed.isoformat(),
        "arm": arm,
        "http_attempts": ctx["http_attempts"],
    }
    return out


def our_doc():
    started = _now_iso()
    doc = {"doc": coast.build()}
    doc["capture_parts"] = {"build_completed_at": _now_iso(),
                            "started_at": started}
    try:
        # The library breaks' outlooks ride along so the scorer can
        # grade the water call at all 32 breaks, not just the core
        # five (the outlook spec's live-scoring plan requires the
        # outlook to be stored daily from launch). From v7 each
        # break carries provenance (storm size/age, gauge id,
        # ledger-vs-live source, county-posted flag, model version
        # hash) and the day carries an explicit outlook_status, so
        # an empty day is a labeled hole (the Dec 13 shape), never
        # a quiet ok. The risk r is never archived here.
        lib = coast.all_outlooks_with_provenance()
        doc["library_outlooks"] = lib
        doc["outlook_status"] = lib.get("outlook_status")
        doc["provenance_diagnostics"] = lib.get(
            "provenance_diagnostics")
    except Exception as e:
        doc["library_outlooks"] = {"updated": _now_iso(), "breaks": []}
        doc["outlook_status"] = f"error:{type(e).__name__}: {e}"
        doc["provenance_diagnostics"] = {"params_loaded": None,
                                         "expected_breaks": None,
                                         "computed_breaks": 0,
                                         "gauge_feed_ok": False,
                                         "county_feed_ok": False}
    doc["capture_parts"]["outlooks_completed_at"] = _now_iso()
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


def get_json_meta(url, timeout=30):
    """One JSON GET. Returns (doc, {status, headers}); failures
    raise HttpCallError with the same metadata shape."""
    started = _now_iso()
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            meta = {"status": r.status,
                    "headers": _header_subset(r.headers)}
            body = r.read()
            _record_attempt(url, r.status, started,
                            _retry_after_seconds(r.headers))
            return json.loads(body.decode("utf-8", "replace")), meta
    except urllib.error.HTTPError as e:
        meta = {"status": e.code, "headers": _header_subset(e.headers)}
        _record_attempt(url, e.code, started,
                        _retry_after_seconds(e.headers))
        detail = ""
        try:
            body = json.loads(e.read().decode("utf-8", "replace"))
            detail = str(body.get("reason") or "")[:200]
        except Exception:
            pass
        raise HttpCallError(
            f"HTTP {e.code}" + (f": {detail}" if detail else ""), meta)
    except Exception as e:
        _record_attempt(url, None, started)
        raise HttpCallError(f"{type(e).__name__}: {e}",
                            {"status": None, "headers": {}})


def get_json_slow_meta(url):
    # Open-Meteo's free tier rate-limits bursts (429s), and this
    # collector shares an egress IP with the live app. Pace and retry
    # with a longer ladder than v3: the 429s on 2026-12-03 and
    # 2026-12-05 erased the section those days. From v7 the ladder
    # is jittered, honors Retry-After, and stops at the primary
    # deadline instead of overrunning it; every attempt's
    # status/headers are recorded. A section that cannot land in
    # the primary window is a labeled hole for the late arm to
    # salvage, never a late success wearing a primary label.
    attempts = []
    last = None
    for base_wait in (0, 10, 30, 90, 240):
        if base_wait:
            wait = base_wait * random.uniform(0.5, 1.5)
            if last is not None:
                retry_after = _retry_after_seconds(
                    last.http_meta.get("headers"))
                wait = max(wait, retry_after or 0.0)
            if not _sleep_within_deadline(wait):
                break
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


PIER_WIND_STATION = "F1327"
PIER_WIND_DAYS = 3


def pier_wind(day):
    # Measured wind for grading the wind start time
    # (San Clemente Pier, a volunteer station shared through the NWS).
    # The API keeps about 7 days, so each file holds the 3 full local
    # days before the archive date; the overlap is deliberate, so one
    # or two missed mornings lose nothing. Values as returned (km/h).
    # Sensor height and placement are unknown.
    end = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=PT)
    start = end - timedelta(days=PIER_WIND_DAYS)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    doc = get_json(f"https://api.weather.gov/stations/{PIER_WIND_STATION}"
                   f"/observations?start={start.astimezone(timezone.utc).strftime(fmt)}"
                   f"&end={end.astimezone(timezone.utc).strftime(fmt)}&limit=500")
    rows, days = [], {}
    for i in range(PIER_WIND_DAYS):
        days[(start + timedelta(days=i)).strftime("%Y-%m-%d")] = 0
    for f in doc.get("features") or []:
        p = f.get("properties") or {}
        speed, direction, gust = (p.get(k) or {} for k in
                                  ("windSpeed", "windDirection", "windGust"))
        try:
            local = datetime.fromisoformat(p["timestamp"]).astimezone(PT)
        except (KeyError, TypeError, ValueError):
            continue
        if not start <= local < end:
            continue
        for q in (speed, gust):
            if q.get("value") is not None and q.get("unitCode") != "wmoUnit:km_h-1":
                raise ValueError(f"unexpected wind unit {q.get('unitCode')!r}")
        rows.append([p["timestamp"], speed.get("value"),
                     direction.get("value"), gust.get("value"),
                     speed.get("qualityControl")])
        if speed.get("value") is not None:
            days[local.strftime("%Y-%m-%d")] += 1
    if not any(days.values()):
        raise ValueError("no wind readings from the pier station")
    rows.sort(key=lambda r: datetime.fromisoformat(r[0]))
    return {"source": "FW1327 San Clemente Pier, volunteer station via "
                      "api.weather.gov (APRSWXNET)",
            "station": PIER_WIND_STATION, "lat": 33.4192, "lon": -117.621,
            "columns": ["time", "speed_kmh", "direction_deg", "gust_kmh",
                        "speed_qc"],
            "readings_by_local_day": days, "rows": rows}


def _parse_county(html_doc):
    """County page to (plain text, sections)."""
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
            # Full text from v7: the old 1500-character cap would
            # silently truncate postings on a many-posting storm
            # day. Length, heading, and truncation state are
            # recorded so a parser miss is diagnosable, not silent.
            "text": seg,
            "text_len": len(seg),
            "heading_found": m is not None,
            "truncated": False,
        }
    return t, parts


# Waits between tries when the county page comes back unreadable.
OCHCA_RETRY_WAITS = (5, 20, 60)


def ochca(day=None):
    # The county site sometimes answers HTTP 202 with an empty body
    # (Dec 19, 25 and 28, 2026). get_bytes takes any 2xx, so the page
    # itself is checked here: try again, then record an error. An
    # unread page is never archived as "nothing posted".
    for wait in OCHCA_RETRY_WAITS + (None,):
        t, parts = _parse_county(get("https://ocbeachinfo.com/"))
        if county_ledger.sections_readable(parts):
            break
        if wait is None or not _sleep_within_deadline(
                wait * random.uniform(0.8, 1.2)):
            missing = [k for k in county_ledger.COUNTY_SECTIONS
                       if not parts[k]["text"]]
            raise ValueError(
                f"county page unreadable: no text for "
                f"{', '.join(missing)} ({len(t)} characters)")
    out = {"source": "https://ocbeachinfo.com/", "sections": parts,
           "raw_text_sha256": hashlib.sha256(t.encode()).hexdigest(),
           "raw_text_len": len(t),
           "matcher_version": county_ledger.MATCHER_VERSION}
    # Posting-event ledger rows for this day, disposition fixed as
    # issued under the versioned frozen matcher. Unmatched text is
    # logged in the row, never dropped.
    out["ledger"] = county_ledger.ledger_rows_for_day(
        {"meta": {"date": day}, "ochca": {"status": "ok",
                                          "sections": parts}})
    return out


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


def _driver_block(attrs):
    init_file = (attrs or {}).get("MOP_initialization_file")
    return {
        "initialization_file": init_file,
        "driver": ("ecmwf" if init_file and "ecmwf" in init_file.lower()
                   else "ww3" if init_file and "ww3" in init_file.lower()
                   else "buoy_nowcast" if init_file
                   and "nowcast" in init_file.lower()
                   else None),
        "global_attrs": attrs or {},
        "note": "driver derived from MOP_initialization_file; null "
                "when the file does not name a known driver",
    }


def cdip_mop(day):
    # The nowcast recomputes its trailing 8 hours each run, so archive
    # the local day that ended two days before the archive date: every
    # hour in it is settled. The forecasts are stored whole, as issued
    # (all 80 rows including the 3-day lookback); scorers filter by
    # forecast_issued. Values are stored exactly as returned, in
    # meters, per CDIP's terms.
    #
    # From v7 (swarm items 5 and 12): ecmwf_fc bulk rows beside the
    # WW3 forecast, derived spectral partitions for forecast,
    # ecmwf_fc, and the settled nowcast day (band edges from product
    # metadata; raw spectra hashed, not stored), and driver
    # attributes per product. Together these are the scale-gap
    # discriminating archive; the predeclared outcome tree rides in
    # the section and no correction is fitted or published. A
    # spectral failure is recorded per point/product and never
    # takes the bulk rows down with it.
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
    global_attrs = {}
    gm = re.search(r"NC_GLOBAL\s*\{([\s\S]*?)\n\s*\}", das)
    if gm:
        for name, val in re.findall(r'(\w+)\s+"([^"]{1,500})";',
                                    gm.group(1)):
            global_attrs[name] = val
    forecast_driver = _driver_block(global_attrs)
    forecast_driver["note"] = (
        "driver derived from MOP_initialization_file; null when "
        "the file does not name a known driver")

    def _get_bytes(url, timeout=60):
        return get_bytes(url, timeout=timeout)

    product_drivers = {"forecast": forecast_driver}
    product_issued = {"forecast": m.group(1) if m else None}
    for product in ("ecmwf_fc", "nowcast"):
        try:
            attrs = spectral_partitions.fetch_cdip_das_attrs(
                "OC337", product, get=_get_bytes)
            product_drivers[product] = _driver_block(attrs)
            product_issued[product] = attrs.get("date_created")
        except Exception as e:
            product_drivers[product] = {
                "driver": None,
                "error": f"{type(e).__name__}: {e}"}
            product_issued[product] = None

    nowcast_lo = spectral_partitions.cdip_time_index("nowcast", t0)
    band_metadata = {}
    points = {}
    for label, meta in MOP_POINTS.items():
        point = {**meta, "depth_m": 10.0}
        capture_parts = {}
        try:
            nc = _mop_csv(MOP_BASE + f"{label}_nowcast.nc?var=waveHs&var=waveTp&var=waveDp&var=waveDm"
                          f"&var=waveFlagPrimary&var=waveFlagSecondary&var=waveModelInputSource"
                          f"&time_start={t0.strftime(fmt)}&time_end={t1.strftime(fmt)}&accept=csv")
            capture_parts["nowcast_bulk_at"] = _now_iso()
            time.sleep(0.25)
            fc = _mop_csv(MOP_BASE + f"{label}_forecast.nc?var=waveHs&var=waveTp&var=waveDp&var=waveDm"
                          f"&var=waveFlagPrimary&temporal=all&accept=csv")
            capture_parts["forecast_bulk_at"] = _now_iso()
            time.sleep(0.25)
            point["nowcast"] = nc
            point["forecast"] = fc
        except Exception as e:
            point["error"] = f"{type(e).__name__}: {e}"
            point["capture_parts"] = capture_parts
            points[label] = point
            continue
        spectral_errors = {}
        for product, key, lo, hi in (
                ("forecast", "forecast_partitions", None, None),
                ("ecmwf_fc", "ecmwf_fc_partitions", None, None),
                ("nowcast", "nowcast_partitions",
                 nowcast_lo, nowcast_lo + 23)):
            try:
                doc = spectral_partitions.fetch_cdip_spectral(
                    label, product, lo, hi, get=_get_bytes)
                if product == "nowcast":
                    want = (t0.strftime("%Y-%m-%dT%H:%MZ"),
                            t1.strftime("%Y-%m-%dT%H:%MZ"))
                    got = (doc["rows"][0][0], doc["rows"][-1][0]) \
                        if doc["rows"] else (None, None)
                    if got != want:
                        raise ValueError(
                            f"nowcast spectral slice {got} != "
                            f"settled day {want}")
                # Band tables are product metadata, identical at
                # every point: archive once per product at section
                # level. A point whose table differs keeps its own
                # copy, labeled, rather than being silently merged.
                bm = doc.pop("band_metadata", None)
                if product not in band_metadata:
                    band_metadata[product] = bm
                elif band_metadata[product] != bm:
                    doc["band_metadata_point_override"] = bm
                point[key] = doc
                capture_parts[f"{product}_partitions_at"] = _now_iso()
                if product == "ecmwf_fc":
                    # Bulk rows in the same shape as forecast, from
                    # the same file the partitions came from.
                    # row columns: spectral_partitions.CDIP_ROW_LEGEND
                    point["ecmwf_fc"] = [
                        [r[0],
                         None if r[1] is None else round(r[1], 3),
                         None if r[2] is None else round(r[2], 1),
                         None if r[3] is None else round(r[3], 1),
                         None if r[4] is None else round(r[4], 1),
                         r[5]]
                        for r in doc["rows"]]
            except Exception as e:
                spectral_errors[product] = f"{type(e).__name__}: {e}"
            time.sleep(0.25)
        if spectral_errors:
            point["spectral_errors"] = spectral_errors
        point["capture_parts"] = capture_parts
        points[label] = point
    return {
        "source": "CDIP MOP v1.1 alongshore, THREDDS NCSS + OPeNDAP",
        "attribution": "Data courtesy of CDIP, Scripps Institution of Oceanography (https://cdip.ucsd.edu/)",
        "label": "model-as-truth: modeled Hs at 10 m depth, not surf face height",
        "forecast_issued": product_issued["forecast"],
        "ecmwf_fc_issued": product_issued["ecmwf_fc"],
        "forecast_attrs": fc_attrs,
        "forecast_driver": forecast_driver,
        "product_drivers": product_drivers,
        "scale_gap_diagnostic": archive_health.SCALE_GAP_TREE,
        "band_metadata_by_product": band_metadata,
        "nowcast_day": target,
        "points": points,
    }


def nwps():
    # NWPS SWAN point spectra at both truth buoys (swarm item 11):
    # SGX at 46224, LOX at 46222, verified served on NOMADS
    # 2026-12-18. Derived partitions plus the raw file hash; raw
    # spectra are never archived. Verification-only until the
    # 14-cycle and 30-day paired gates pass.
    stations, errors = {}, {}
    for stn in ("46224", "46222"):
        try:
            stations[stn] = spectral_partitions.fetch_nwps_station(
                stn, get=lambda url, timeout=60: get_bytes(
                    url, timeout=timeout))
        except Exception as e:
            errors[stn] = f"{type(e).__name__}: {e}"
    if not stations:
        raise RuntimeError(f"NWPS failed at both buoys: {errors}")
    return {
        "source": "NOAA NWPS (SWAN) point spectra via NOMADS, "
                  "derived partitions only",
        "label": "verification-only until 14 cycles and a 30-day "
                 "paired comparison pass; not a scored source yet",
        "stations": stations,
        "station_errors": errors,
        "complete": len(stations) == 2 and not errors,
    }


def _section_fns(day):
    return {
        "ours": our_doc,
        "nws_srf": nws_srf,
        "openmeteo": openmeteo,
        "ndbc": ndbc,
        "coops": coops,
        "usgs": lambda: usgs(day),
        "ochca": lambda: ochca(day),
        "cdip_mop": lambda: cdip_mop(day),
        "nwps": nwps,
        "pier_wind": lambda: pier_wind(day),
    }


def _primary_window(day, started, force_primary=False):
    """Primary slot for an archive date: scheduled 06:12 PT, start
    tolerance 30 min, completion deadline start + 60 min. A forced
    run (manual verification into a temp dir) is labeled forced in
    the file; it is never silent."""
    scheduled = datetime.strptime(day, "%Y-%m-%d").replace(
        hour=SCHEDULED_HOUR, minute=SCHEDULED_MINUTE, tzinfo=PT)
    eligible = started <= scheduled.astimezone(timezone.utc) + timedelta(
        minutes=PRIMARY_START_TOLERANCE_MIN)
    return {
        "scheduled_at": scheduled.isoformat(),
        "started_at": started.isoformat(),
        "deadline": (started + timedelta(
            minutes=PRIMARY_WINDOW_MIN)).isoformat(),
        "primary_eligible": bool(eligible or force_primary),
        "forced_primary": bool(force_primary and not eligible),
        "window_min": PRIMARY_WINDOW_MIN,
        "start_tolerance_min": PRIMARY_START_TOLERANCE_MIN,
    }


def _assemble(day, started, window, only_sections=None):
    deadline = datetime.fromisoformat(window["deadline"])
    eligible = window["primary_eligible"]
    fns = _section_fns(day)
    names = only_sections or EXPECTED_SECTIONS + OPTIONAL_SECTIONS
    doc = {"meta": {
        "date": day,
        "captured_at": started.isoformat(),
        "collector": f"server/collect_archive.py {COLLECTOR_VERSION}",
        "arm": "primary" if eligible else "late",
        "expected_sections": EXPECTED_SECTIONS,
        "primary_window": window,
        "note": "Daily verification snapshot. v7 Batch A archive "
                "infra (swarm items 5, 8-12): ecmwf_fc + MOP "
                "derived partitions + driver attrs, county ledger, "
                "outlook provenance + explicit outlook_status, "
                "per-part capture times with primary/late arms, "
                "NWPS derived partitions. v8 adds pier_wind, "
                "optional and outside completeness. See "
                "research/ARCHIVE_INFRA_BATCH_A.md.",
    }}
    late_arm = {}
    for name in names:
        out = run_section(name, fns[name], deadline, eligible)
        if out["capture"]["arm"] == "late" \
                and out.get("status") == "ok":
            # Late success is salvage, not primary: payload moves
            # to the labeled late arm so no scorer can read it as
            # the as-issued primary capture.
            late_arm[name] = out
            doc[name] = {
                "status": "error",
                "error": "captured_after_primary_window: payload in "
                         "late_arm, not counted as primary",
                "capture": out["capture"],
            }
        else:
            doc[name] = out
    if late_arm:
        doc["late_arm"] = late_arm
    return doc


def _health_for(doc, outdir, day):
    """Provenance assertions for this day plus the
    two-consecutive-failure alarm against yesterday's file in the
    same output dir, when present."""
    health = archive_health.provenance_assertions(doc)
    prev_day = (datetime.strptime(day, "%Y-%m-%d")
                - timedelta(days=1)).strftime("%Y-%m-%d")
    prev_path = os.path.join(outdir, f"{prev_day}.json")
    prev_passed = None
    if os.path.exists(prev_path):
        try:
            with open(prev_path, encoding="utf-8") as f:
                prev = json.load(f)
            prev_passed = archive_health.provenance_assertions(
                prev)["passed"]
        except Exception:
            prev_passed = False
    health["previous_day"] = prev_day
    health["previous_day_passed"] = prev_passed
    health["alarm_two_consecutive_failures"] = bool(
        not health["passed"] and prev_passed is False)
    health["completeness"] = archive_health.day_completeness(doc)
    return health


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    late_salvage = "--late-salvage" in argv
    force_primary = "--force-primary" in argv
    positional = [a for a in argv if not a.startswith("--")]
    unknown = [a for a in argv if a.startswith("--")
               and a not in ("--late-salvage", "--force-primary")]
    if unknown or len(positional) > 1:
        print("usage: collect_archive.py [YYYY-MM-DD] "
              "[--late-salvage] [--force-primary]", file=sys.stderr)
        return 2
    day = positional[0] if positional else datetime.now(PT).strftime(
        "%Y-%m-%d")
    started = datetime.now(timezone.utc)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    outdir = os.environ.get("SOCAL_ARCHIVE_DIR") or os.path.join(
        root, "data", "archive")
    os.makedirs(outdir, exist_ok=True)
    primary_path = os.path.join(outdir, f"{day}.json")

    if late_salvage:
        # Salvage arm: capture only the primary file's failed or
        # missing sections, into a separate labeled file. The
        # primary file is never touched and the salvage never
        # counts toward primary completeness.
        only = list(EXPECTED_SECTIONS)
        if os.path.exists(primary_path):
            with open(primary_path, encoding="utf-8") as f:
                primary = json.load(f)
            comp = archive_health.day_completeness(primary)
            only = comp["missing_or_failed"]
        window = _primary_window(day, started, force_primary=False)
        window["primary_eligible"] = False
        window["forced_primary"] = False
        doc = _assemble(day, started, window, only_sections=only)
        doc["meta"]["arm"] = "late"
        doc["meta"]["salvage_of"] = f"{day}.json"
        doc["meta"]["salvage_sections"] = only
        # In salvage mode the payload is the point: keep it in the
        # section slots of the .late.json file itself, labeled
        # late in meta and in every capture record.
        for name, payload in (doc.pop("late_arm", {}) or {}).items():
            doc[name] = payload
        path = os.path.join(outdir, f"{day}.late.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=1)
        summary = {k: v.get("status") for k, v in doc.items()
                   if isinstance(v, dict) and "status" in v}
        print(f"{path} ({os.path.getsize(path)} bytes) late-arm "
              f"salvage {summary}")
        return 0

    window = _primary_window(day, started, force_primary)
    if not window["primary_eligible"] and os.path.exists(primary_path):
        # A late rerun must not overwrite the as-issued primary
        # file. It becomes a salvage capture instead.
        print(f"primary file exists and run is outside the primary "
              f"slot; writing late salvage instead of overwriting "
              f"{primary_path}")
        return main([day, "--late-salvage"])
    doc = _assemble(day, started, window)
    doc["health"] = _health_for(doc, outdir, day)
    with open(primary_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    summary = {k: v.get("status") for k, v in doc.items()
               if isinstance(v, dict) and "status" in v}
    comp = doc["health"]["completeness"]
    print(f"{primary_path} ({os.path.getsize(primary_path)} bytes) "
          f"{summary} primary "
          f"{len(comp['primary_ok'])}/{len(comp['expected_sections'])} "
          f"health={'pass' if doc['health']['passed'] else 'FAIL ' + ','.join(doc['health']['failures'])}")
    if doc["health"]["alarm_two_consecutive_failures"]:
        print(f"ALARM: archive health failed two consecutive days "
              f"({doc['health']['previous_day']} and {day}): "
              f"{doc['health']['failures']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
