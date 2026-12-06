"""Run the offline surf engine for the five core spots over the daylight
windows of the archived NWS SRF "TODAY" periods, and compare with the
SRF descriptively (Phase 3.2; ratio and overlap, both in surf units,
never an error against Hs).

Run: cd server && python3 -m engine.run_prototype [--out PATH]
Writes the full per-hour JSON to PATH (default: the engine cache dir,
outside the repo) and prints the summary tables.

Every number here is model-derived: MOP (model-as-truth at 10 m) through
an uncalibrated transform with C_spot = 1.2 (a prior, not a fit).
"""
import json
import os
import re
import statistics
import sys
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from . import mop, tide, windsea
from .net import CACHE_DIR
from .partition import PartitionQCError, partition
from .transform import SPOT_PROFILES, face_from_partitions

PT = ZoneInfo("America/Los_Angeles")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CORE = [("Blackies / Newport Pier", "OC427", 33.607, -117.929),
        ("Newport, low 30s", "OC447", 33.618, -117.945),
        ("Huntington Pier", "OC515", 33.655, -118.003),
        ("Crystal Cove", "OC337", 33.575, -117.842),
        ("San Clemente Pier", "OC043", 33.418, -117.622)]
SAMPLE = ("Blackies / Newport Pier", "Huntington Pier")
WW_BUOY = {"OC043": "46224"}  # else 46222, matching coast.py's buoy map


def srf_days():
    out = []
    adir = os.path.join(REPO, "data", "archive")
    for fn in sorted(os.listdir(adir)):
        if not re.match(r"\d{4}-\d{2}-\d{2}\.json$", fn):
            continue
        a = json.load(open(os.path.join(adir, fn)))
        s = a.get("nws_srf") or {}
        if s.get("status") != "ok":
            continue
        txt = s.get("section_text", "")
        m = re.search(r"\.TODAY\.\.\..*?Surf Height\.+([^\n]+)", txt, re.S)
        if not m:
            continue
        claim = m.group(1).strip()
        r = re.search(r"(\d+)\s+to\s+(\d+)\s+feet", claim)
        one = re.search(r"(\d+)\s+feet", claim)
        lo, hi = (float(r.group(1)), float(r.group(2))) if r else \
            ((float(one.group(1)),) * 2 if one else (None, None))
        sets = re.search(r"sets to (\d+)", claim)
        out.append({"date": fn[:10], "issued": s.get("issued"), "claim": claim,
                    "lo_ft": lo, "hi_ft": hi,
                    "sets_ft": float(sets.group(1)) if sets else None,
                    "header": re.findall(r"\.\.\.(OBSERVED TIDES[^.]*)\.\.\.", txt)})
    return out


def daylight(date_s):
    d = datetime.strptime(date_s, "%Y-%m-%d").date()
    t0 = datetime.combine(d, time(7), PT).astimezone(timezone.utc)
    t1 = datetime.combine(d, time(17), PT).astimezone(timezone.utc)
    return t0, t1


def hour_key(t):
    return t.strftime("%Y-%m-%d %H")


def run_spot(name, label, lat, lon, t0, t1, pred, resid, wind, ww):
    s = mop.site_series(label, "nowcast", t0, t1)
    if not s:
        return []
    sn, h10 = s["meta"]["shore_normal"], s["meta"]["depth_m"]
    prof = SPOT_PROFILES.get(name, SPOT_PROFILES["default"])
    hours = []
    for r in s["records"]:
        t = r["t"]
        rec = {"t": t.strftime("%Y-%m-%dT%H:%MZ"), "mop_hs_m": r["waveHs"],
               "flag": r.get("waveFlagPrimary"), "input_source": r.get("input_source")}
        try:
            pt = partition(s["freq"], s["bw"], r["waveEnergyDensity"], r["waveA1Value"],
                           r["waveB1Value"], r["waveHs"], sn)
        except PartitionQCError as e:
            rec["qc_rejected"] = str(e)
            hours.append(rec)
            continue
        parts = list(pt["partitions"])
        w = wind.get(hour_key(t), (None, None))
        wwv = ww.get(hour_key(t), (None, None, None))
        add, why = windsea.blend(s["freq"], s["bw"], r["waveEnergyDensity"], sn,
                                 w[0], w[1], *wwv)
        if add:
            parts.append(add)
        rec["blend"] = why
        out = {}
        base_parts = list(pt["partitions"])
        for variant, res, use in (("predicted", None, parts), ("plus_residual", resid, parts),
                                  ("mop_only", None, base_parts)):
            eta, used = tide.eta(t, pred, res)
            f = face_from_partitions(use, h10, eta, prof)
            out[variant] = {"eta_m": eta, "residual_m": used,
                            "face_min_ft": f["face_min_ft"], "face_max_ft": f["face_max_ft"],
                            "face_set_ft": f["face_set_ft"], "hb_tot_m": f["hb_tot_m"],
                            "depth_capped": f["any_depth_capped"]}
            if variant == "predicted":
                rec["partitions"] = [{k: (round(v, 3) if isinstance(v, float) else v)
                                      for k, v in p.items()
                                      if k in ("role", "hs_m", "tp_s", "dp_deg", "rel_deg",
                                               "spread_deg", "estimated", "hb_m",
                                               "depth_capped", "basis")}
                                     for p in f["partitions"]]
                rec["method"] = pt["method"]
        rec["surf"] = out
        hours.append(rec)
    return hours


def summarize(hours, variant="predicted"):
    ok = [h["surf"][variant] for h in hours if "surf" in h]
    if not ok:
        return None
    return {"n_hours": len(ok),
            "face_min_ft": statistics.mean(x["face_min_ft"] for x in ok),
            "face_max_ft": statistics.mean(x["face_max_ft"] for x in ok),
            "face_set_ft": statistics.mean(x["face_set_ft"] for x in ok),
            "mop_hs_ft": statistics.mean(h["mop_hs_m"] for h in hours if "surf" in h) * 3.28084,
            "capped_hours": sum(1 for x in ok if x["depth_capped"]),
            "eta_mean_m": statistics.mean(x["eta_m"] for x in ok if x["eta_m"] is not None)}


def compare(engine_lo, engine_hi, srf_lo, srf_hi):
    """Descriptive only, both in surf units (face ft)."""
    mid_e, mid_s = (engine_lo + engine_hi) / 2, (srf_lo + srf_hi) / 2
    ov = max(0.0, min(engine_hi, srf_hi) - max(engine_lo, srf_lo))
    return {"ratio_mid": mid_e / mid_s if mid_s else None,
            "overlap_share_of_engine": ov / (engine_hi - engine_lo) if engine_hi > engine_lo else None,
            "overlap_share_of_srf": ov / (srf_hi - srf_lo) if srf_hi > srf_lo else None,
            "engine_mid_inside_srf": srf_lo <= mid_e <= srf_hi}


def main():
    out_path = os.path.join(CACHE_DIR, "engine-prototype-output.json")
    if "--out" in sys.argv:
        out_path = sys.argv[sys.argv.index("--out") + 1]
    days = srf_days()
    now = datetime.now(timezone.utc)
    result = {"generated_at": now.isoformat(), "label":
              "model-derived: CDIP MOP nowcast (model-as-truth, 10 m) through an "
              "uncalibrated transform, C_spot=1.2 prior", "days": []}
    ww_cache = {b: windsea.ndbc_spec(b) for b in ("46222", "46224")}
    for day in days:
        t0, t1 = daylight(day["date"])
        t1c = min(t1, now - timedelta(hours=1))
        pred = tide.predicted(t0, t1)
        resid = tide.residual(t0, t1)
        drec = {**day, "window_utc": [t0.isoformat(), t1.isoformat()], "spots": {}}
        for name, label, lat, lon in CORE:
            wind = windsea.openmeteo_wind(lat, lon)
            ww = ww_cache[WW_BUOY.get(label, "46222")]
            hours = run_spot(name, label, lat, lon, t0, t1c, pred, resid, wind, ww)
            drec["spots"][name] = {"mop": label, "hours": hours,
                                   "summary": summarize(hours),
                                   "summary_plus_residual": summarize(hours, "plus_residual"),
                                   "summary_mop_only": summarize(hours, "mop_only")}
        # zone engine range: median across the five core spots (Rule 6 style)
        for key, zkey in (("summary", "zone"), ("summary_mop_only", "zone_mop_only")):
            sums = [v[key] for v in drec["spots"].values() if v[key]]
            if not sums or day["lo_ft"] is None:
                continue
            zlo = statistics.median(s["face_min_ft"] for s in sums)
            zhi = statistics.median(s["face_max_ft"] for s in sums)
            drec[zkey] = {"face_min_ft": zlo, "face_max_ft": zhi,
                          "vs_srf": compare(zlo, zhi, day["lo_ft"], day["hi_ft"])}
            for nm in SAMPLE:
                sm = drec["spots"][nm][key]
                if sm:
                    sm["vs_srf"] = compare(sm["face_min_ft"], sm["face_max_ft"],
                                           day["lo_ft"], day["hi_ft"])
        result["days"].append(drec)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=1, default=str)
    print("wrote", out_path)
    for d in result["days"]:
        print(f"\n== {d['date']} SRF TODAY: {d['claim']}  (issued {d['issued']})")
        for nm in [c[0] for c in CORE]:
            s, s2 = d["spots"][nm]["summary"], d["spots"][nm]["summary_plus_residual"]
            s3 = d["spots"][nm]["summary_mop_only"]
            if not s:
                print(f"  {nm:24} no hours")
                continue
            print(f"  {nm:24} n={s['n_hours']:2} MOP Hs {s['mop_hs_ft']:.1f} ft | face "
                  f"{s['face_min_ft']:.1f}-{s['face_max_ft']:.1f} (sets {s['face_set_ft']:.1f}) | "
                  f"+resid {s2['face_min_ft']:.2f}-{s2['face_max_ft']:.2f} capped {s['capped_hours']}/{s2['capped_hours']}"
                  + (f" | ratio {s['vs_srf']['ratio_mid']:.2f}" if 'vs_srf' in s else "")
                  + f" || MOP-only {s3['face_min_ft']:.1f}-{s3['face_max_ft']:.1f}"
                  + (f" ratio {s3['vs_srf']['ratio_mid']:.2f}" if 'vs_srf' in s3 else ""))
        for zk in ("zone", "zone_mop_only"):
            if zk not in d:
                continue
            z = d[zk]
            print(f"  {zk} median {z['face_min_ft']:.1f}-{z['face_max_ft']:.1f} ft vs SRF "
                  f"{d['lo_ft']:.0f}-{d['hi_ft']:.0f}: {json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in z['vs_srf'].items()})}")


if __name__ == "__main__":
    main()
