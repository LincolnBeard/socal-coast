#!/usr/bin/env python3
"""Score the verification archive against reality.

Implements research/scoring-rules.md v1 exactly. Reads only the
committed files in data/archive/ (no network), writes
data/archive/scores.json, and prints a markdown scoreboard draft to
stdout. Run: python3 server/score_archive.py
"""

import glob
import json
import math
import os
import sys
from bisect import bisect_left
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coast  # for _county_posted: the scorer's "posted" must match production

PT = ZoneInfo("America/Los_Angeles")
M2FT = 3.28084
RULES_VERSION = "v1 (2026-12-04)"


def parse_z(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)


def metrics(errors):
    """errors: list of (forecast - observed)."""
    if not errors:
        return {"n": 0, "mae": None, "bias": None, "rmse": None}
    n = len(errors)
    return {
        "n": n,
        "mae": round(sum(abs(e) for e in errors) / n, 3),
        "bias": round(sum(errors) / n, 3),
        "rmse": round(math.sqrt(sum(e * e for e in errors) / n), 3),
    }


def load_days(root):
    days = []
    for path in sorted(glob.glob(os.path.join(root, "data", "archive", "20*.json"))):
        with open(path, encoding="utf-8") as f:
            days.append(json.load(f))
    return days


def buoy_index(days):
    """station -> (sorted times, {time: wvht_m}) across all files."""
    raw = {}
    for d in days:
        nd = d.get("ndbc") or {}
        if nd.get("status") != "ok":
            continue
        for stn, sdoc in (nd.get("stations") or {}).items():
            for row in sdoc.get("rows_tail") or []:
                if row.get("wvht_m") is None:
                    continue
                raw.setdefault(stn, {})[parse_z(row["t"])] = row["wvht_m"]
    out = {}
    for stn, m in raw.items():
        times = sorted(m)
        out[stn] = (times, m)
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


def rule1_openmeteo(days, idx):
    """Open-Meteo total height vs buoy WVHT, by lead day (feet)."""
    by_lead, by_lead_p = {}, {}
    skipped = 0
    for d in days:
        om = d.get("openmeteo") or {}
        if om.get("status") != "ok":
            skipped += 1
            continue
        issue_date = datetime.strptime(d["meta"]["date"], "%Y-%m-%d").date()
        # persistence: this file's latest buoy value per station
        persist = {}
        nd = (d.get("ndbc") or {}).get("stations") or {}
        for stn, sdoc in nd.items():
            if sdoc.get("latest") and sdoc["latest"].get("wvht_m") is not None:
                persist[stn] = sdoc["latest"]["wvht_m"] * M2FT
        # station per spot from the same morning's own document
        station_for = {}
        for s in ((d.get("ours") or {}).get("doc") or {}).get("spots") or []:
            if s.get("buoy"):
                station_for[s["name"]] = s["buoy"]["station"]
        for name, sdoc in (om.get("spots") or {}).items():
            stn = station_for.get(name)
            mh = sdoc.get("marine_hourly") or {}
            times = mh.get("time") or []
            sw = mh.get("swell_wave_height") or []
            ww = mh.get("wind_wave_height") or []
            if not stn or len(times) != len(sw) or len(times) != len(ww):
                continue
            for i, t in enumerate(times):
                if sw[i] is None or ww[i] is None:
                    continue
                local = datetime.strptime(t, "%Y-%m-%dT%H:%M").replace(tzinfo=PT)
                lead = (local.date() - issue_date).days
                if lead < 0 or lead > 5:
                    continue
                obs = nearest_obs(idx, stn, local.astimezone(timezone.utc))
                if obs is None:
                    continue
                fc_ft = math.hypot(sw[i], ww[i]) * M2FT
                by_lead.setdefault(lead, []).append(fc_ft - obs * M2FT)
                if stn in persist:
                    by_lead_p.setdefault(lead, []).append(persist[stn] - obs * M2FT)
    out = {}
    for lead in sorted(set(by_lead) | set(by_lead_p)):
        m = metrics(by_lead.get(lead, []))
        mp = metrics(by_lead_p.get(lead, []))
        skill = None
        if m["mae"] and mp["mae"]:
            skill = round(1 - m["mae"] / mp["mae"], 3)
        out[str(lead)] = {"model": m, "persistence": mp, "skill_vs_persistence": skill}
    return out, skipped


def rule2_cdip(days):
    """CDIP forecast vs CDIP nowcast (model-as-truth), by lead day (m)."""
    nowcast = {}
    for d in days:
        cd = d.get("cdip_mop") or {}
        if cd.get("status") != "ok":
            continue
        for label, pdoc in (cd.get("points") or {}).items():
            for row in pdoc.get("nowcast") or []:
                nowcast[(label, row[0])] = row[1]
    by_lead, by_lead_p, awaiting = {}, {}, 0
    for d in days:
        cd = d.get("cdip_mop") or {}
        if cd.get("status") != "ok" or not cd.get("forecast_issued"):
            continue
        issued = datetime.strptime(cd["forecast_issued"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        for label, pdoc in (cd.get("points") or {}).items():
            # persistence: this file's nowcast value nearest the issue time
            nc = [(r[0], r[1]) for r in pdoc.get("nowcast") or [] if r[1] is not None]
            persist = None
            if nc:
                persist = min(nc, key=lambda r: abs((parse_z(r[0]) - issued).total_seconds()))[1]
            for row in pdoc.get("forecast") or []:
                ts, hs = row[0], row[1]
                if hs is None:
                    continue
                when = parse_z(ts)
                if when < issued:
                    continue
                lead = (when.date() - issued.date()).days
                if lead < 0 or lead > 7:
                    continue
                obs = nowcast.get((label, ts))
                if obs is None:
                    awaiting += 1
                    continue
                by_lead.setdefault(lead, []).append(hs - obs)
                if persist is not None:
                    by_lead_p.setdefault(lead, []).append(persist - obs)
    out = {}
    for lead in sorted(set(by_lead) | set(by_lead_p)):
        m = metrics(by_lead.get(lead, []))
        mp = metrics(by_lead_p.get(lead, []))
        skill = None
        if m["mae"] and mp["mae"]:
            skill = round(1 - m["mae"] / mp["mae"], 3)
        out[str(lead)] = {"model": m, "persistence": mp, "skill_vs_persistence": skill}
    return out, awaiting


def rule3_water(days):
    """Our morning flag vs the county's posting that day (agreement)."""
    counts = {"flagged_posted": 0, "flagged_not": 0, "not_posted": 0, "neither": 0}
    per_break = {}
    library_days = 0

    def tally(name, flagged, posted):
        key = (flagged, posted)
        slot = per_break.setdefault(name, {"flagged_posted": 0, "flagged_not": 0, "not_posted": 0, "neither": 0})
        k = ("flagged_posted" if key == (True, True) else
             "flagged_not" if key == (True, False) else
             "not_posted" if key == (False, True) else "neither")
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
    """Morning verdict vs that local day's observed buoy WVHT (ft)."""
    agg = {}
    for d in days:
        ours = (d.get("ours") or {}).get("doc") or {}
        day = datetime.strptime(d["meta"]["date"], "%Y-%m-%d").date()
        for s in ours.get("spots") or []:
            stn = (s.get("buoy") or {}).get("station")
            if not stn or stn not in idx:
                continue
            times, m = idx[stn]
            vals = [m[t] * M2FT for t in times
                    if t.astimezone(PT).date() == day]
            if not vals:
                continue
            slot = agg.setdefault(s["verdict"], {"days": 0, "mean_sum": 0.0, "max_sum": 0.0})
            slot["days"] += 1
            slot["mean_sum"] += sum(vals) / len(vals)
            slot["max_sum"] += max(vals)
    return {v: {"days": a["days"],
                "mean_daily_mean_ft": round(a["mean_sum"] / a["days"], 2),
                "mean_daily_max_ft": round(a["max_sum"] / a["days"], 2)}
            for v, a in sorted(agg.items())}


def fmt(m):
    if not m or m["n"] == 0:
        return "no scored hours yet"
    return f"n={m['n']}, MAE {m['mae']}, bias {m['bias']:+}, RMSE {m['rmse']}"


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    days = load_days(root)
    idx = buoy_index(days)
    r1, om_skipped = rule1_openmeteo(days, idx)
    r2, cdip_awaiting = rule2_cdip(days)
    r3 = rule3_water(days)
    r4 = rule4_verdicts(days, idx)
    dates = [d["meta"]["date"] for d in days]
    scores = {
        "rules_version": RULES_VERSION,
        "archive_days": dates,
        "rule1_openmeteo_vs_buoy_ft": r1,
        "rule2_cdip_model_truth_m": r2,
        "rule3_water_agreement": r3,
        "rule4_verdict_calibration": r4,
        "coverage": {"openmeteo_days_skipped": om_skipped,
                     "cdip_forecast_hours_awaiting_nowcast": cdip_awaiting},
    }
    out_path = os.path.join(root, "data", "archive", "scores.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(scores, f, indent=1)

    print(f"# Scoreboard draft, {dates[0]} to {dates[-1]} ({len(dates)} archive days)")
    print(f"Rules: research/scoring-rules.md {RULES_VERSION}. "
          "Numbers computed only from the committed archive.\n")
    print("## Wave height: Open-Meteo forecast vs the buoys (feet)")
    for lead, v in r1.items():
        sk = v["skill_vs_persistence"]
        print(f"- Lead {lead}d: {fmt(v['model'])}"
              + (f"; persistence {fmt(v['persistence'])}; skill {sk:+}" if sk is not None else ""))
    if om_skipped:
        print(f"- ({om_skipped} archive day(s) had no Open-Meteo section and contributed nothing.)")
    print("\n## Nearshore height: CDIP forecast vs CDIP nowcast (meters, model-as-truth)")
    for lead, v in r2.items():
        sk = v["skill_vs_persistence"]
        print(f"- Lead {lead}d: {fmt(v['model'])}"
              + (f"; persistence {fmt(v['persistence'])}; skill {sk:+}" if sk is not None else ""))
    print(f"- ({cdip_awaiting} forecast hours are still waiting for their nowcast day to be archived.)")
    c = r3["counts"]
    print("\n## Water: our morning flag vs the county posting (agreement, not accuracy)")
    print(f"- Flagged and posted: {c['flagged_posted']}. Flagged, not posted: {c['flagged_not']}. "
          f"Not flagged, posted: {c['not_posted']}. Neither: {c['neither']}.")
    print(f"- Library-break outlooks are archived on {r3['library_outlook_days']} day(s) so far.")
    print("\n## Verdict calibration (morning verdict vs that day's buoy, feet)")
    for v, a in r4.items():
        print(f"- {v}: {a['days']} spot-days, mean daily mean {a['mean_daily_mean_ft']} ft, "
              f"mean daily max {a['mean_daily_max_ft']} ft.")
    print(f"\nMachine-readable scores: data/archive/scores.json")


if __name__ == "__main__":
    main()
