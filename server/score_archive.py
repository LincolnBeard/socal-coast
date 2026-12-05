#!/usr/bin/env python3
"""Score the verification archive against reality.

Implements research/scoring-rules.md v2 (2026-12-05) exactly. Reads
only the committed files in data/archive/ (no network), writes
data/archive/scores.json, and prints a markdown scoreboard draft to
stdout. Run: python3 server/score_archive.py

v2 changes vs v1 (see the rules file for the governing text):
  - The v1 Rule 1 lead-0 skill (-1.257) is withdrawn: its targets all
    preceded capture. v2 measures lead in hours from capture, excludes
    past targets, and takes persistence from observations at or
    before issue.
  - Rule 1 scores Open-Meteo wave_height (total); the partition
    energy sum is the labeled diagnostic on pre-v4 archive files.
    Identical forecast series are deduplicated; results are per buoy
    before pooled; a MOP hindcast climatology baseline joins
    persistence; every metric carries a day-block bootstrap interval;
    nothing publishes below 30 distinct target days (counts only).
  - Rule 2 lead is in hours from forecast_issued; the forecast driver
    is recorded per cell where the archive states it.
  - Rule 4 splits by water-cap state.
  - Rule 6 (new): published forecasts scored per source. Hs-claim
    sources get Rule 1 measures against tiered truth. The NWS SRF is
    scored at zone level only, descriptively (ratio track, Spearman,
    change skill), always labeled "units differ: surf height vs
    significant height". No SRF coverage rate is ever reported.
"""

import glob
import json
import math
import os
import random
import statistics
import sys
from bisect import bisect_left
from datetime import datetime, time as dtime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coast  # for _county_posted: the scorer's "posted" must match production
from collect_archive import MOP_POINTS  # noqa: E402  spot <-> MOP point map

PT = ZoneInfo("America/Los_Angeles")
M2FT = 3.28084
RULES_VERSION = "v2 (2026-12-05)"
MIN_DAYS = 30
BOOT_SEED = 20261205
BOOT_N = 2000
SPOT_TO_LABEL = {v["spot"]: k for k, v in MOP_POINTS.items()}
LABEL_STATION = {"OC427": "46222", "OC447": "46222", "OC515": "46222",
                 "OC337": "46222", "OC043": "46224"}
COMPASS = {"N": 0, "NNE": 22.5, "NE": 45, "ENE": 67.5, "E": 90,
           "ESE": 112.5, "SE": 135, "SSE": 157.5, "S": 180,
           "SSW": 202.5, "SW": 225, "WSW": 247.5, "W": 270,
           "WNW": 292.5, "NW": 315, "NNW": 337.5}


def parse_z(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)


def parse_iso(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def lead_bin(hours):
    if hours is None or hours < 0 or hours >= 144:
        return None
    lo = int(hours // 24) * 24
    return f"{lo}-{lo + 24}"


def _stats(pairs):
    n = len(pairs)
    if not n:
        return {"n": 0, "mae": None, "bias": None, "rmse": None,
                "correlation": None, "scatter_index": None}
    errs = [f - o for f, o in pairs]
    mae = sum(abs(e) for e in errs) / n
    bias = sum(errs) / n
    rmse = math.sqrt(sum(e * e for e in errs) / n)
    mf = sum(f for f, _ in pairs) / n
    mo = sum(o for _, o in pairs) / n
    vf = sum((f - mf) ** 2 for f, _ in pairs)
    vo = sum((o - mo) ** 2 for _, o in pairs)
    corr = None
    if vf > 0 and vo > 0:
        corr = sum((f - mf) * (o - mo) for f, o in pairs) / math.sqrt(vf * vo)
    return {"n": n, "mae": round(mae, 3), "bias": round(bias, 3),
            "rmse": round(rmse, 3),
            "correlation": round(corr, 3) if corr is not None else None,
            "scatter_index": round(rmse / mo, 3) if mo else None}


def _boot_ci(day_lists, stat_keys):
    """Day-block bootstrap 95% intervals for the pooled stats."""
    if len(day_lists) < 2:
        return None
    rng = random.Random(BOOT_SEED)
    acc = {k: [] for k in stat_keys}
    for _ in range(BOOT_N):
        pooled = []
        for _ in day_lists:
            pooled.extend(rng.choice(day_lists))
        s = _stats(pooled)
        for k in stat_keys:
            if s[k] is not None:
                acc[k].append(s[k])
    out = {}
    for k, vals in acc.items():
        if len(vals) < 100:
            out[k] = None
            continue
        vals.sort()
        out[k] = [round(vals[int(0.025 * len(vals))], 3),
                  round(vals[min(len(vals) - 1, int(0.975 * len(vals)))], 3)]
    return out


def cell(pairs_by_day):
    """pairs_by_day: {day_str: [(forecast, observed), ...]} -> gated metrics."""
    days = sorted(pairs_by_day)
    pooled = [p for d in days for p in pairs_by_day[d]]
    s = _stats(pooled)
    s["n_days"] = len(days)
    s["ci95"] = _boot_ci([pairs_by_day[d] for d in days],
                         ["mae", "bias", "rmse", "correlation", "scatter_index"])
    s["published"] = len(days) >= MIN_DAYS
    return s


def score_rows(rows_by_day):
    """rows: {day: [(fc, obs, persistence, climatology), ...]} (None ok
    for the baselines). Returns model/persistence/climatology cells
    plus bootstrap skills computed on the hours where all three meet."""
    def pick(i, j):
        out = {}
        for d, rows in rows_by_day.items():
            ps = [(r[i], r[j]) for r in rows if r[i] is not None and r[j] is not None]
            if ps:
                out[d] = ps
        return out

    def skill(base_i):
        trip = {}
        for d, rows in rows_by_day.items():
            ts = [(r[0], r[base_i], r[1]) for r in rows
                  if r[0] is not None and r[base_i] is not None and r[1] is not None]
            if ts:
                trip[d] = ts
        days = sorted(trip)
        pooled = [t for d in days for t in trip[d]]
        if not pooled:
            return {"value": None, "ci95": None, "published": False, "n_days": 0}
        mae_m = sum(abs(f - o) for f, _, o in pooled) / len(pooled)
        mae_b = sum(abs(b - o) for _, b, o in pooled) / len(pooled)
        val = round(1 - mae_m / mae_b, 3) if mae_b else None
        ci = None
        if len(days) >= 2 and val is not None:
            rng = random.Random(BOOT_SEED)
            lists = [trip[d] for d in days]
            vals = []
            for _ in range(BOOT_N):
                sample = []
                for _ in lists:
                    sample.extend(rng.choice(lists))
                mm = sum(abs(f - o) for f, _, o in sample) / len(sample)
                mb = sum(abs(b - o) for _, b, o in sample) / len(sample)
                if mb:
                    vals.append(1 - mm / mb)
            if len(vals) >= 100:
                vals.sort()
                ci = [round(vals[int(0.025 * len(vals))], 3),
                      round(vals[min(len(vals) - 1, int(0.975 * len(vals)))], 3)]
        return {"value": val, "ci95": ci,
                "published": len(days) >= MIN_DAYS, "n_days": len(days)}

    return {
        "model": cell(pick(0, 1)),
        "persistence": cell(pick(2, 1)),
        "climatology": cell(pick(3, 1)),
        "skill_vs_persistence": skill(2),
        "skill_vs_climatology": skill(3),
    }


def load_days(root):
    days = []
    for path in sorted(glob.glob(os.path.join(root, "data", "archive", "20*.json"))):
        with open(path, encoding="utf-8") as f:
            days.append(json.load(f))
    return days


def load_climatology(root):
    path = os.path.join(root, "data", "climatology", "mop-hindcast-medians.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    return {label: p["median_by_doy_m"] for label, p in doc["points"].items()}


def buoy_index(days):
    """station -> (sorted times, {time: wvht_m}) across all files."""
    raw = {}
    for d in days:
        nd = d.get("ndbc") or {}
        if nd.get("status") != "ok":
            continue
        for stn, sdoc in (nd.get("stations") or {}).items():
            if "error" in sdoc:
                continue
            for row in sdoc.get("rows_tail") or []:
                if row.get("wvht_m") is None:
                    continue
                raw.setdefault(stn, {})[parse_z(row["t"])] = row["wvht_m"]
    out = {}
    for stn, m in raw.items():
        out[stn] = (sorted(m), m)
    return out


def spec_index(days):
    """station -> (sorted times, {time: (direction_deg, swell_period_s)})."""
    raw = {}
    for d in days:
        nd = d.get("ndbc") or {}
        if nd.get("status") != "ok":
            continue
        for stn, sdoc in (nd.get("stations") or {}).items():
            if "error" in sdoc:
                continue
            for row in sdoc.get("spec_rows") or []:
                t, swp, swd = row[0], row[2], row[5] if len(row) > 5 else None
                raw.setdefault(stn, {})[parse_z(t)] = (COMPASS.get(swd), swp)
    out = {}
    for stn, m in raw.items():
        out[stn] = (sorted(m), m)
    return out


def nearest_obs(idx, stn, when, tol_min=45):
    if stn not in idx:
        return None
    times, m = idx[stn]
    i = bisect_left(times, when)
    best = None
    for j in (i - 1, i):
        if 0 <= j < len(times):
            dt = abs((times[j] - when).total_seconds()) / 60
            if dt <= tol_min and (best is None or dt < best[0]):
                best = (dt, m[times[j]])
    return best[1] if best else None


def obs_at_or_before(idx, stn, when):
    if stn not in idx:
        return None
    times, m = idx[stn]
    i = bisect_left(times, when)
    if i < len(times) and times[i] == when:
        return m[times[i]]
    if i == 0:
        return None
    return m[times[i - 1]]


def nearest_spec(idx, stn, when, tol_min=45):
    if stn not in idx:
        return (None, None)
    times, m = idx[stn]
    i = bisect_left(times, when)
    best = None
    for j in (i - 1, i):
        if 0 <= j < len(times):
            dt = abs((times[j] - when).total_seconds()) / 60
            if dt <= tol_min and (best is None or dt < best[0]):
                best = (dt, m[times[j]])
    return best[1] if best else (None, None)


def station_map(day_doc):
    out = {}
    for s in ((day_doc.get("ours") or {}).get("doc") or {}).get("spots") or []:
        if s.get("buoy"):
            out[s["name"]] = s["buoy"]["station"]
    return out


def rule1_openmeteo(days, idx, sidx, clim):
    """Open-Meteo vs buoy WVHT, v2. Returns per-buoy cells, the pooled
    cells, direction/period/tercile diagnostics, and coverage notes."""
    rows = {}          # station -> bin -> {day: [(fc, obs, pers, clim)]} in feet
    diag_pairs = {}    # for diagnostics: list of (fc, obs, dir_deg, period, day)
    skipped = 0
    quantity = "wave_height"
    for d in days:
        om = d.get("openmeteo") or {}
        if om.get("status") != "ok":
            skipped += 1
            continue
        captured = parse_iso(d["meta"]["captured_at"])
        day_key = d["meta"]["date"]
        station_for = station_map(d)
        seen_series = set()
        for name, sdoc in (om.get("spots") or {}).items():
            stn = station_for.get(name)
            mh = sdoc.get("marine_hourly") or {}
            times = mh.get("time") or []
            if not stn or not times:
                continue
            if mh.get("wave_height"):
                series = mh["wave_height"]
                q = "wave_height"
            else:
                sw, ww = mh.get("swell_wave_height") or [], mh.get("wind_wave_height") or []
                if len(sw) != len(times) or len(ww) != len(times):
                    continue
                series = [None if (a is None or b is None) else math.hypot(a, b)
                          for a, b in zip(sw, ww)]
                q = "partition_sum_diagnostic"
            if q != "wave_height":
                quantity = q
            sig = (stn, tuple(None if v is None else round(v, 4) for v in series))
            if sig in seen_series:
                continue  # identical series on the same buoy: count once
            seen_series.add(sig)
            label = SPOT_TO_LABEL.get(name)
            persist_ft = None
            pv = obs_at_or_before(idx, stn, captured)
            if pv is not None:
                persist_ft = pv * M2FT
            for i, t in enumerate(times):
                v = series[i]
                if v is None:
                    continue
                local = datetime.strptime(t, "%Y-%m-%dT%H:%M").replace(tzinfo=PT)
                when = local.astimezone(timezone.utc)
                b = lead_bin((when - captured).total_seconds() / 3600)
                if b is None:
                    continue
                obs = nearest_obs(idx, stn, when)
                if obs is None:
                    continue
                clim_ft = None
                if label and clim.get(label):
                    med = clim[label][min(local.timetuple().tm_yday, 365) - 1]
                    if med is not None:
                        clim_ft = med * M2FT
                row = (v * M2FT, obs * M2FT, persist_ft, clim_ft)
                rows.setdefault(stn, {}).setdefault(b, {}).setdefault(day_key, []).append(row)
                dd, pp = nearest_spec(sidx, stn, when)
                diag_pairs.setdefault(stn, []).append((row[0], row[1], dd, pp, day_key))
    out = {"quantity": quantity, "units": "feet",
           "note": "Truth is deep offshore water; absolute error includes "
                   "representativeness error. Rankings on the same truth "
                   "are the primary use.",
           "per_buoy": {}, "pooled": {}}
    pooled = {}
    for stn, bins in rows.items():
        out["per_buoy"][stn] = {b: score_rows(r) for b, r in sorted(bins.items())}
        for b, r in bins.items():
            tgt = pooled.setdefault(b, {})
            for dk, rs in r.items():
                tgt.setdefault(dk, []).extend(rs)
    out["pooled"] = {b: score_rows(r) for b, r in sorted(pooled.items())}
    # Diagnostics, pooled across lead bins (descriptive; same gating).
    all_pairs = [p for stn in diag_pairs for p in diag_pairs[stn]]
    obs_vals = sorted(p[1] for p in all_pairs)

    def tercile(v):
        if not obs_vals:
            return "all"
        t1 = obs_vals[len(obs_vals) // 3]
        t2 = obs_vals[2 * len(obs_vals) // 3]
        return "low" if v <= t1 else "mid" if v <= t2 else "high"

    def sector(deg):
        if deg is None:
            return "unknown"
        for name, lo, hi in (("S", 170, 220), ("SW", 220, 250),
                             ("W", 250, 285), ("NW", 285, 320)):
            if lo <= deg < hi:
                return name
        return "other"

    def pband(p):
        if p is None:
            return "unknown"
        return "under 8 s" if p < 8 else "8-12 s" if p <= 12 else "over 12 s"

    diag = {}
    for key_name, key_fn in (("by_direction_sector", lambda p: sector(p[2])),
                             ("by_observed_tercile", lambda p: tercile(p[1])),
                             ("by_period_band", lambda p: pband(p[3]))):
        groups = {}
        for fc, ob, dd, pp, dk in all_pairs:
            groups.setdefault(key_fn((fc, ob, dd, pp, dk)), {}).setdefault(dk, []).append((fc, ob))
        diag[key_name] = {g: cell(r) for g, r in sorted(groups.items())}
    out["diagnostics"] = diag
    return out, skipped


def rule2_cdip(days, clim):
    """CDIP forecast vs CDIP nowcast (model-as-truth), v2, meters."""
    nowcast = {}
    for d in days:
        cd = d.get("cdip_mop") or {}
        if cd.get("status") != "ok":
            continue
        for label, pdoc in (cd.get("points") or {}).items():
            for row in pdoc.get("nowcast") or []:
                if row[1] is not None:
                    nowcast[(label, row[0])] = row[1]
    rows = {}
    drivers = {}
    awaiting = 0
    for d in days:
        cd = d.get("cdip_mop") or {}
        if cd.get("status") != "ok" or not cd.get("forecast_issued"):
            continue
        issued = parse_iso(cd["forecast_issued"])
        day_key = d["meta"]["date"]
        attrs = cd.get("forecast_attrs") or []
        drv = "; ".join(attrs) if attrs else "driver unknown (not stated in archive)"
        for label, pdoc in (cd.get("points") or {}).items():
            nc = sorted((parse_z(r[0]), r[1]) for r in pdoc.get("nowcast") or []
                        if r[1] is not None)
            persist = None
            for t, v in nc:
                if t <= issued:
                    persist = v
                else:
                    break
            for row in pdoc.get("forecast") or []:
                ts, hs = row[0], row[1]
                if hs is None:
                    continue
                when = parse_z(ts)
                b = lead_bin((when - issued).total_seconds() / 3600)
                if b is None:
                    continue
                obs = nowcast.get((label, ts))
                if obs is None:
                    awaiting += 1
                    continue
                clim_v = None
                if clim.get(label):
                    med = clim[label][min(when.astimezone(PT).timetuple().tm_yday, 365) - 1]
                    clim_v = med
                rows.setdefault(b, {}).setdefault(day_key, []).append(
                    (hs, obs, persist, clim_v))
                drivers.setdefault(b, set()).add(drv)
    out = {b: score_rows(r) for b, r in sorted(rows.items())}
    drv_out = {b: (next(iter(s)) if len(s) == 1 else "mixed drivers")
               for b, s in drivers.items()}
    return out, awaiting, drv_out


def rule3_water(days):
    """Our morning flag vs the county's posting that day (agreement)."""
    counts = {"flagged_posted": 0, "flagged_not": 0, "not_posted": 0, "neither": 0}
    per_break = {}
    library_days = 0

    def tally(name, flagged, posted):
        slot = per_break.setdefault(name, {"flagged_posted": 0, "flagged_not": 0,
                                           "not_posted": 0, "neither": 0})
        k = ("flagged_posted" if (flagged, posted) == (True, True) else
             "flagged_not" if (flagged, posted) == (True, False) else
             "not_posted" if (flagged, posted) == (False, True) else "neither")
        counts[k] += 1
        slot[k] += 1

    for d in days:
        oc = d.get("ochca") or {}
        if oc.get("status") != "ok":
            continue
        text = " ".join((s.get("text") or "") for s in (oc.get("sections") or {}).values())
        county = {"postings": text}
        ours = (d.get("ours") or {}).get("doc") or {}
        for s in ours.get("spots") or []:
            rs = (s.get("runoff") or {}).get("state")
            ol = (s.get("outlook") or {}).get("level")
            flagged = rs in ("dirty", "raining") or ol in ("high", "elevated")
            tally(s["name"], flagged, coast._county_posted(s["name"], county))
        lib = (d.get("ours") or {}).get("library_outlooks")
        if lib:
            library_days += 1
            for b in lib.get("breaks") or []:
                ol = (b.get("outlook") or {}).get("level")
                flagged = ol in ("high", "elevated")
                tally(b["name"], flagged, coast._county_posted(b["name"], county))
    return {"counts": counts, "per_break": per_break, "library_outlook_days": library_days}


def rule4_verdicts(days, idx):
    """Morning verdict vs that local day's observed buoy WVHT (ft),
    split by water-cap state (v2)."""
    agg = {"capped": {}, "uncapped": {}}
    for d in days:
        ours = (d.get("ours") or {}).get("doc") or {}
        day = datetime.strptime(d["meta"]["date"], "%Y-%m-%d").date()
        for s in ours.get("spots") or []:
            stn = (s.get("buoy") or {}).get("station")
            if not stn or stn not in idx:
                continue
            times, m = idx[stn]
            vals = [m[t] * M2FT for t in times if t.astimezone(PT).date() == day]
            if not vals:
                continue
            capped = ((s.get("runoff") or {}).get("state") in ("dirty", "raining")
                      or (s.get("outlook") or {}).get("level") in ("high", "elevated"))
            slot = agg["capped" if capped else "uncapped"].setdefault(
                s["verdict"], {"days": 0, "mean_sum": 0.0, "max_sum": 0.0})
            slot["days"] += 1
            slot["mean_sum"] += sum(vals) / len(vals)
            slot["max_sum"] += max(vals)

    def render(a):
        return {v: {"days": x["days"],
                    "mean_daily_mean_ft": round(x["mean_sum"] / x["days"], 2),
                    "mean_daily_max_ft": round(x["max_sum"] / x["days"], 2)}
                for v, x in sorted(a.items())}

    out = {"capped": render(agg["capped"]), "uncapped": render(agg["uncapped"])}
    if not agg["uncapped"]:
        out["note"] = ("No uncapped spot-days yet: the table so far "
                       "describes capped days only.")
    return out


def _spearman(xs, ys):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2 + 1
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r
    if len(xs) < 3:
        return None
    rx, ry = ranks(xs), ranks(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 3) if den else None


def rule6_srf(days, idx):
    """The NWS SRF, zone level only, descriptive (Rule 6)."""
    import re
    # MOP nowcast index across all files: (label, ts) -> Hs m
    nowcast = {}
    for d in days:
        cd = d.get("cdip_mop") or {}
        if cd.get("status") != "ok":
            continue
        for label, pdoc in (cd.get("points") or {}).items():
            for row in pdoc.get("nowcast") or []:
                if row[1] is not None:
                    nowcast[(label, row[0])] = row[1]

    def zone_truth_t3(day):
        means = []
        for label in MOP_POINTS:
            vals = []
            for h in range(7, 18):
                t = datetime.combine(day, dtime(h), tzinfo=PT).astimezone(timezone.utc)
                v = nowcast.get((label, t.strftime("%Y-%m-%dT%H:%MZ")))
                if v is not None:
                    vals.append(v)
            if len(vals) >= 6:
                means.append(sum(vals) / len(vals))
        if len(means) < 3:
            return None
        return {"median_m": round(statistics.median(means), 3),
                "min_m": round(min(means), 3), "max_m": round(max(means), 3)}

    def zone_truth_t1(day):
        vals = []
        for stn in ("46222", "46224"):
            if stn not in idx:
                continue
            times, m = idx[stn]
            vals.extend(m[t] for t in times
                        if t.astimezone(PT).date() == day
                        and 7 <= t.astimezone(PT).hour < 18)
        if len(vals) < 6:
            return None
        return round(sum(vals) / len(vals), 3)

    claims = {}  # target date -> (issue_utc, L, U, sets)
    for d in days:
        srf = d.get("nws_srf") or {}
        if srf.get("status") != "ok" or not srf.get("issued"):
            continue
        issued = parse_iso(srf["issued"])
        issued_local = issued.astimezone(PT)
        text = srf.get("section_text") or ""
        blocks = re.split(r"\n\.([A-Z]+)\.\.\.", "\n" + text)
        # blocks: [pre, NAME, body, NAME, body, ...]
        for i in range(1, len(blocks) - 1, 2):
            body = blocks[i + 1]
            m = re.search(r"Surf Height\.*\s*([0-9]+)(?:\s*to\s*([0-9]+))?\s*feet"
                          r"(?:\s*with sets to\s*([0-9]+)\s*feet)?", body)
            if not m:
                continue
            period_idx = (i - 1) // 2
            target = issued_local.date() + timedelta(days=period_idx)
            if issued_local >= datetime.combine(target, dtime(7), tzinfo=PT):
                continue  # daylight window already begun: not a forecast
            lo = float(m.group(1))
            hi = float(m.group(2)) if m.group(2) else lo
            sets = float(m.group(3)) if m.group(3) else None
            prev = claims.get(target)
            if prev is None or issued > prev[0]:
                claims[target] = (issued, lo, hi, sets)
    rows = []
    for target in sorted(claims):
        _, lo, hi, sets = claims[target]
        t3 = zone_truth_t3(target)
        t1 = zone_truth_t1(target)
        rows.append({
            "date": target.isoformat(),
            "claim_ft": {"low": lo, "high": hi, "sets": sets,
                         "mid": (lo + hi) / 2},
            "truth_T3_model": t3,
            "truth_T1_m": t1,
        })
    scored = [r for r in rows if r["truth_T3_model"] or r["truth_T1_m"] is not None]
    summary = {"n_days_claimed": len(rows), "n_days_with_truth": len(scored),
               "labels": ["human forecast (NWS)",
                          "units differ: surf height vs significant height"]}
    if len(scored) >= MIN_DAYS:
        def ratio_block(key_ft, truth_m):
            vals = []
            for r in scored:
                tm = truth_m(r)
                if tm:
                    vals.append(r["claim_ft"]["mid"] / (tm * M2FT))
            if len(vals) < 3:
                return None
            vals_s = sorted(vals)
            q = statistics.quantiles(vals_s, n=4, method="inclusive")
            return {"n_days": len(vals), "median": round(statistics.median(vals_s), 3),
                    "iqr": [round(q[0], 3), round(q[2], 3)]}
        summary["ratio_vs_T3"] = ratio_block(
            "mid", lambda r: (r["truth_T3_model"] or {}).get("median_m"))
        summary["ratio_vs_T1"] = ratio_block("mid", lambda r: r["truth_T1_m"])
        for key, get_t in (("T3", lambda r: (r["truth_T3_model"] or {}).get("median_m")),
                           ("T1", lambda r: r["truth_T1_m"])):
            xs = [r["claim_ft"]["mid"] for r in scored if get_t(r)]
            ys = [get_t(r) * M2FT for r in scored if get_t(r)]
            summary[f"spearman_vs_{key}"] = _spearman(xs, ys)
        # change skill on consecutive claimed days (T3 truth)
        pairs = []
        by_date = {r["date"]: r for r in scored}
        for ds, r in by_date.items():
            prev_day = (datetime.strptime(ds, "%Y-%m-%d").date()
                        - timedelta(days=1)).isoformat()
            if prev_day not in by_date:
                continue
            p = by_date[prev_day]
            if not (p["truth_T3_model"] and r["truth_T3_model"]):
                continue
            dfc = r["claim_ft"]["mid"] - p["claim_ft"]["mid"]
            fc_cls = "up" if dfc > 0.5 else "down" if dfc < -0.5 else "flat"
            pt, ct = p["truth_T3_model"]["median_m"], r["truth_T3_model"]["median_m"]
            rel = (ct - pt) / pt if pt else 0
            tr_cls = "up" if rel > 0.10 else "down" if rel < -0.10 else "flat"
            pairs.append((fc_cls, tr_cls))
        if pairs:
            match = sum(1 for a, b in pairs if a == b) / len(pairs)
            from collections import Counter
            base = Counter(b for _, b in pairs).most_common(1)[0][1] / len(pairs)
            summary["change_skill_T3"] = {
                "n_pairs": len(pairs), "match_share": round(match, 3),
                "climatological_base_rate": round(base, 3)}
        summary["published"] = True
    else:
        summary["published"] = False
        summary["note"] = (f"Counts only until {MIN_DAYS} days with truth "
                           "are archived (Rule 6 minimum sample).")
    return {"per_day": rows, "summary": summary}


def rule6_hs(days, idx, clim):
    """Hs-claim sources vs tiered truth (Rule 6), meters."""
    out = {}

    def add_rows(source, truth_tier, stn, label, day_key, rows_iter, issue):
        slot = out.setdefault(source, {}).setdefault(truth_tier, {})
        for when, fc_m in rows_iter:
            b = lead_bin((when - issue).total_seconds() / 3600)
            if b is None or fc_m is None:
                continue
            obs = nearest_obs(idx, stn, when)
            if obs is None:
                continue
            pv = obs_at_or_before(idx, stn, issue)
            clim_v = None
            if label and clim.get(label):
                med = clim[label][min(when.astimezone(PT).timetuple().tm_yday, 365) - 1]
                clim_v = med
            slot.setdefault(b, {}).setdefault(day_key, []).append(
                (fc_m, obs, pv, clim_v))

    for d in days:
        day_key = d["meta"]["date"]
        captured = parse_iso(d["meta"]["captured_at"])
        station_for = station_map(d)
        om = d.get("openmeteo") or {}
        if om.get("status") == "ok":
            seen = set()
            for name, sdoc in (om.get("spots") or {}).items():
                stn = station_for.get(name)
                mh = sdoc.get("marine_hourly") or {}
                series = mh.get("wave_height")
                if not stn or not series:
                    continue
                sig = (stn, tuple(None if v is None else round(v, 4) for v in series))
                if sig in seen:
                    continue
                seen.add(sig)
                rows_iter = []
                for t, v in zip(mh.get("time") or [], series):
                    local = datetime.strptime(t, "%Y-%m-%dT%H:%M").replace(tzinfo=PT)
                    rows_iter.append((local.astimezone(timezone.utc), v))
                add_rows("Open-Meteo best match (model output)", "T1", stn,
                         SPOT_TO_LABEL.get(name), day_key, rows_iter, captured)
            for mid, per_spot in (om.get("models") or {}).items():
                if "error" in per_spot:
                    continue
                label_name = (om.get("model_labels") or {}).get(mid, mid)
                seen = set()
                for name, sdoc in per_spot.items():
                    stn = station_for.get(name)
                    mh = sdoc.get("hourly") or {}
                    series = mh.get("wave_height")
                    if not stn or not series:
                        continue
                    sig = (stn, tuple(None if v is None else round(v, 4) for v in series))
                    if sig in seen:
                        continue
                    seen.add(sig)
                    rows_iter = []
                    for t, v in zip(mh.get("time") or [], series):
                        local = datetime.strptime(t, "%Y-%m-%dT%H:%M").replace(tzinfo=PT)
                        rows_iter.append((local.astimezone(timezone.utc), v))
                    add_rows(f"Open-Meteo {label_name} (model output)", "T1", stn,
                             SPOT_TO_LABEL.get(name), day_key, rows_iter, captured)
        cd = d.get("cdip_mop") or {}
        if cd.get("status") == "ok" and cd.get("forecast_issued"):
            issued = parse_iso(cd["forecast_issued"])
            for label, pdoc in (cd.get("points") or {}).items():
                rows_iter = [(parse_z(r[0]), r[1]) for r in pdoc.get("forecast") or []]
                add_rows("CDIP MOP forecast (model output)", "T1",
                         LABEL_STATION[label], label, day_key, rows_iter, issued)
                if label == "OC043":
                    add_rows("CDIP MOP forecast (model output)", "T2",
                             "46285", label, day_key, rows_iter, issued)
    return {src: {tier: {b: score_rows(r) for b, r in sorted(bins.items())}
                  for tier, bins in tiers.items()}
            for src, tiers in out.items()}


def fmt_cell(c):
    if not c or c.get("n", 0) == 0:
        return "no scored hours yet"
    base = (f"n={c['n']} over {c['n_days']}d, MAE {c['mae']}, "
            f"bias {c['bias']:+}, RMSE {c['rmse']}")
    return base if c["published"] else base + " (counts only, below the 30-day minimum)"


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    days = load_days(root)
    idx = buoy_index(days)
    sidx = spec_index(days)
    clim = load_climatology(root)
    r1, om_skipped = rule1_openmeteo(days, idx, sidx, clim)
    r2, cdip_awaiting, r2_drivers = rule2_cdip(days, clim)
    r3 = rule3_water(days)
    r4 = rule4_verdicts(days, idx)
    r6hs = rule6_hs(days, idx, clim)
    r6srf = rule6_srf(days, idx)
    dates = [d["meta"]["date"] for d in days]
    scores = {
        "rules_version": RULES_VERSION,
        "archive_days": dates,
        "restatement": {
            "withdrawn": ("v1 Rule 1 lead-0 skill -1.257 (n=35) is withdrawn: "
                          "all target hours preceded the file's capture time, "
                          "and its persistence baseline used a later buoy "
                          "observation. See research/scoring-rules.md, Rules "
                          "v2 restatement (2026-12-05)."),
            "climatology_available": bool(clim),
        },
        "rule1_openmeteo_vs_buoy_ft": r1,
        "rule2_cdip_model_truth_m": r2,
        "rule2_drivers": r2_drivers,
        "rule2_note": ("Model-as-truth. Non-independence: the MOP nowcast's "
                       "inputs include CDIP 092 (NDBC 46222), the same buoy "
                       "Rule 1 uses as truth."),
        "rule3_water_agreement": r3,
        "rule4_verdict_calibration": r4,
        "rule6_hs_claim_sources_m": r6hs,
        "rule6_srf_zone": r6srf,
        "coverage": {"openmeteo_days_skipped": om_skipped,
                     "cdip_forecast_hours_awaiting_nowcast": cdip_awaiting},
    }
    out_path = os.path.join(root, "data", "archive", "scores.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(scores, f, indent=1)

    print(f"# Scoreboard draft, {dates[0]} to {dates[-1]} ({len(dates)} archive days)")
    print(f"Rules: research/scoring-rules.md {RULES_VERSION}. "
          "Numbers computed only from the committed archive.")
    print("Note: the v1 Rule 1 lead-0 skill (-1.257) is withdrawn under the "
          "v2 restatement; v2 publishes counts until a cell reaches 30 days.\n")
    print("## Wave height: Open-Meteo forecast vs the buoys (feet, pooled)")
    for b, v in r1["pooled"].items():
        sk = v["skill_vs_persistence"]
        line = f"- Lead {b}h: {fmt_cell(v['model'])}"
        if sk["value"] is not None and sk["published"]:
            line += f"; skill vs persistence {sk['value']:+}"
        print(line)
    if om_skipped:
        print(f"- ({om_skipped} archive day(s) had no Open-Meteo section and contributed nothing.)")
    print("\n## Nearshore height: CDIP forecast vs CDIP nowcast (meters, model-as-truth)")
    for b, v in r2.items():
        print(f"- Lead {b}h: {fmt_cell(v['model'])} "
              f"[driver: {r2_drivers.get(b, 'driver unknown (not stated in archive)')}]")
    print(f"- ({cdip_awaiting} forecast hours are still waiting for their nowcast day to be archived.)")
    print("- Non-independence: the nowcast's inputs include the same buoy Rule 1 uses as truth.")
    c = r3["counts"]
    print("\n## Water: our morning flag vs the county posting (agreement, not accuracy)")
    print(f"- Flagged and posted: {c['flagged_posted']}. Flagged, not posted: {c['flagged_not']}. "
          f"Not flagged, posted: {c['not_posted']}. Neither: {c['neither']}.")
    print(f"- Library-break outlooks are archived on {r3['library_outlook_days']} day(s) so far.")
    print("\n## Verdict calibration (morning verdict vs that day's buoy, feet)")
    for state in ("capped", "uncapped"):
        for v, a in r4[state].items():
            print(f"- [{state}] {v}: {a['days']} spot-days, mean daily mean "
                  f"{a['mean_daily_mean_ft']} ft, mean daily max {a['mean_daily_max_ft']} ft.")
    if "note" in r4:
        print(f"- {r4['note']}")
    print("\n## Published forecasts (Rule 6)")
    for src, tiers in r6hs.items():
        for tier, bins in tiers.items():
            for b, v in bins.items():
                print(f"- {src} vs {tier}, lead {b}h: {fmt_cell(v['model'])}")
    s = r6srf["summary"]
    print(f"- NWS SRF (human forecast, zone level): {s['n_days_claimed']} days claimed, "
          f"{s['n_days_with_truth']} with truth. Units differ: surf height vs "
          "significant height. " + (s.get("note") or ""))
    print("\nMachine-readable scores: data/archive/scores.json")


if __name__ == "__main__":
    main()
