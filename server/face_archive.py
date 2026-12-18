#!/usr/bin/env python3
"""Face forecast archive: capture as issued, commit by hash, coarsen late.

Implements research/FACE_ARCHIVE_BRIEF.md (swarm review 1, item 3).
Governing rules: research/scoring-rules.md Rule 7 and the check-in
privacy rules; CLAUDE.md lockdown.

Why a standalone script beside collect_archive.py, not a collector
section: the exact archive is private and must never enter the public
repo, while every collector section lands in data/archive/. Keeping
the two writers separate makes the private/public boundary structural
instead of a convention inside one file. It also does not touch the
collector's existing sections or any live server code path; nothing
in server/api/ imports this module.

Engine source identity (Rule 7: every engine version is a separate
source, never pooled): CDIP MOP forecast aggregate spectra
(socal_alongshore_forecast.nc, 3-hourly steps, 28 bands) through
engine.partition + engine.transform, MOP-only (the wind-sea blend is
parked), C_spot = 1.2 published prior (not fitted), R_spot = 1.0,
tide = CO-OPS 9410580 predicted eta only (the observed residual is
unavailable for future target hours). Face output label, unchanged:
"model estimate of face height (CDIP MOP model input, uncalibrated)".

Hourly rows: MOP forecast steps are 3-hourly; Rule 7 matches a
check-in to the forecast hour equal to its local hour. Rows are
therefore issued hourly, with F_lo/F_hi/face_set linearly
interpolated between adjacent native steps and flagged
interpolated=true; native-step rows carry interpolated=false. The
interpolation is part of this engine version's identity.

Layout:
  private exact archive  ~/workspace/socal-coast-private/face-archive/
                         <YYYY-MM-DD>.jsonl (one file per local day)
  public commitments     data/face-archive/commitments.jsonl
                         {date, archive_sha256, prev_commitment_sha256,
                          engine_version, status}; genesis prev is null;
                         prev is the SHA-256 of the previous line's
                         bytes, so the chain verifies from the public
                         file alone and each day's digest pins the
                         private file without revealing values.
  public coarsened       data/face-archive/coarsened/<date>.jsonl,
                         cluster medians rounded to 1 ft, published
                         only after COARSEN_DELAY_DAYS.

A failed capture writes a labeled hole in both the private archive
and the commitments file. Silence is a failure mode, not a state.
Re-capturing a date that already has a commitment is refused:
the archive is append-only and as-issued.

Run (from server/):
  python3 face_archive.py capture [--date YYYY-MM-DD]
  python3 face_archive.py verify
  python3 face_archive.py publish-coarsened
"""
import argparse
import hashlib
import json
import os
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import coast  # MOP_SPOTS: single source of truth for break -> MOP point
from engine import mop, tide
from engine.net import fetch, parse_ascii
from engine.partition import PartitionQCError, partition
from engine.transform import SPOT_PROFILES, face_from_partitions

PT = ZoneInfo("America/Los_Angeles")
ENGINE_VERSION = "face-engine-v1-mop-forecast"
LABEL = "model estimate of face height (CDIP MOP model input, uncalibrated)"
COARSEN_DELAY_DAYS = 30
COARSEN_RESOLUTION_FT = 1.0
LEAD_MAX_H = 72

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PRIVATE_DIR = os.environ.get(
    "SOCAL_FACE_ARCHIVE_DIR",
    os.path.expanduser("~/workspace/socal-coast-private/face-archive"))
COMMITMENTS = os.path.join(REPO, "data", "face-archive", "commitments.jsonl")
COARSENED_DIR = os.path.join(REPO, "data", "face-archive", "coarsened")

# Rule 7 clusters (scoring-rules.md names them; assignment is this
# archive's, by geography north to south, documented in
# research/face-archive-results.md).
CLUSTERS = {
    "Seal Beach Pier": "north OC beach breaks",
    "Bolsa Chica": "north OC beach breaks",
    "Huntington Cliffs": "north OC beach breaks",
    "Huntington Pier": "north OC beach breaks",
    "Huntington Beach Pier": "north OC beach breaks",
    "Magnolia Street": "north OC beach breaks",
    "River Jetties": "north OC beach breaks",
    "56th Street": "Newport",
    "54th Street": "Newport",
    "40th Street": "Newport",
    "36th Street": "Newport",
    "Blackies / Newport Pier": "Newport",
    "Blackies": "Newport",
    "Newport Pier": "Newport",
    "Newport, low 30s": "Newport",
    "15th Street": "Newport",
    "The Wedge": "Newport",
    "Corona del Mar": "Newport",
    "Crystal Cove": "Laguna",
    "Crescent Bay": "Laguna",
    "Rockpile": "Laguna",
    "Thalia Street": "Laguna",
    "Agate Street": "Laguna",
    "Brooks Street": "Laguna",
    "Aliso Beach": "Laguna",
    "Salt Creek": "Laguna",
    "Doheny State Beach": "south OC",
    "Poche Beach": "south OC",
    "204s": "south OC",
    "San Clemente Pier": "south OC",
    "T-Street": "south OC",
    "San Clemente State Beach": "south OC",
    "San Onofre": "south OC",
    "Cottons": "south OC",
    "Upper Trestles": "south OC",
    "Middles": "south OC",
    "Lower Trestles": "south OC",
    "Church": "south OC",
}


def code_hash():
    """SHA-256 over the code that produces a capture. The break->point
    mapping is hashed separately (mapping_sha256 in the header) so an
    unrelated coast.py edit does not mint a false new source."""
    h = hashlib.sha256()
    for rel in ("face_archive.py", "engine/mop.py", "engine/net.py",
                "engine/partition.py", "engine/tide.py",
                "engine/transform.py"):
        with open(os.path.join(HERE, rel), "rb") as f:
            h.update(rel.encode())
            h.update(f.read())
    return h.hexdigest()


def mapping_hash():
    return hashlib.sha256(
        json.dumps(coast.MOP_SPOTS).encode()).hexdigest()


# ---------------- input fetch (MOP forecast aggregate, sliced) ----------------

def forecast_times():
    d = parse_ascii(fetch(
        mop.DODS + "socal_alongshore_forecast.nc.ascii?waveTime", ttl=600))
    return [datetime.fromtimestamp(int(x), timezone.utc)
            for x in d["waveTime"]]


def forecast_slice(site_idx, a, b):
    """Steps a..b inclusive for one site, with spectra. Mirrors
    engine.mop.aggregate_series but slices time so a daily capture
    does not download the full 240 h horizon for 36 points."""
    i = int(site_idx)
    sl = f"[{i}:1:{i}]"
    tv = ",".join(
        [f"{v}[{a}:1:{b}]{sl}" for v in mop.BULK + ["waveModelInputSource"]]
        + [f"{v}[{a}:1:{b}][0:1:27]{sl}" for v in mop.SPEC])
    url = (mop.DODS + "socal_alongshore_forecast.nc.ascii?"
           f"waveTime[{a}:1:{b}],waveFrequency,waveBandwidth,"
           f"metaSiteLabel{sl},metaShoreNormal{sl},metaWaterDepth{sl},{tv}")
    d = parse_ascii(fetch(url, ttl=1800))
    nt, nf = len(d["waveTime"]), len(d["waveFrequency"])
    recs = mop._records(d["waveTime"], d, nt, lambda arr, t: arr[t][0],
                        lambda arr, t, f: arr[t][f][0], nf)
    meta = {"label": d["metaSiteLabel"][0],
            "shore_normal": mop._clean(d["metaShoreNormal"][0]),
            "depth_m": d["metaWaterDepth"][0],
            "file": "socal_alongshore_forecast.nc"}
    return {"freq": d["waveFrequency"], "bw": d["waveBandwidth"],
            "meta": meta, "records": recs}


def native_steps(series, eta_pred):
    """Engine output at each native 3-hourly step of one MOP point."""
    sn, h10 = series["meta"]["shore_normal"], series["meta"]["depth_m"]
    prof = SPOT_PROFILES["default"]
    out = []
    for r in series["records"]:
        step = {"t": r["t"], "mop_hs_m": r["waveHs"],
                "flag": r.get("waveFlagPrimary"),
                "input_source": r.get("input_source")}
        if r["waveHs"] is None:
            step.update(status="hole", reason="mop_hs_missing")
            out.append(step)
            continue
        try:
            pt = partition(series["freq"], series["bw"],
                           r["waveEnergyDensity"], r["waveA1Value"],
                           r["waveB1Value"], r["waveHs"], sn)
        except PartitionQCError as e:
            step.update(status="hole", reason=f"partition_qc: {e}")
            out.append(step)
            continue
        eta, _ = tide.eta(r["t"], eta_pred)
        f = face_from_partitions(pt["partitions"], h10, eta, prof)
        step.update(status="ok", F_lo=f["face_min_ft"],
                    F_hi=f["face_max_ft"], face_set_ft=f["face_set_ft"],
                    partitions_kept=len(pt["partitions"]),
                    partition_method=pt["method"],
                    depth_capped=f["any_depth_capped"], eta_m=eta)
        out.append(step)
    return out


def hourly_rows(break_name, label, proxy, steps, issue):
    """Hourly rows for target hours in (issue, issue+72h], linearly
    interpolated between native steps. A target hour bracketed by a
    hole step is itself a labeled hole, never interpolated across."""
    rows = []
    first = issue.replace(minute=0, second=0, microsecond=0)
    if first <= issue:
        first += timedelta(hours=1)
    t = first
    while t <= issue + timedelta(hours=LEAD_MAX_H):
        before = [s for s in steps if s["t"] <= t]
        after = [s for s in steps if s["t"] >= t]
        row = {"break": break_name, "mop_point": label, "proxy": proxy,
               "cluster": CLUSTERS[break_name],
               "target_time_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
               "target_date_local": t.astimezone(PT).strftime("%Y-%m-%d"),
               "target_hour_local": t.astimezone(PT).hour,
               "lead_h": round((t - issue).total_seconds() / 3600.0, 3)}
        if not before or not after:
            row.update(status="hole", reason="outside_forecast_steps")
        elif before[-1]["t"] == t:
            s = before[-1]
            if s["status"] != "ok":
                row.update(status="hole", reason=s.get("reason"))
            else:
                row.update(status="ok", interpolated=False,
                           F_lo=round(s["F_lo"], 3), F_hi=round(s["F_hi"], 3),
                           face_set_ft=round(s["face_set_ft"], 3),
                           partitions_kept=s["partitions_kept"],
                           mop_hs_m=s["mop_hs_m"], eta_m=s["eta_m"],
                           depth_capped=s["depth_capped"])
        else:
            a, b = before[-1], after[0]
            if a["status"] != "ok" or b["status"] != "ok":
                row.update(status="hole",
                           reason="bracketing_step_hole: "
                                  + str(a.get("reason") or b.get("reason")))
            else:
                w = (t - a["t"]).total_seconds() / (b["t"] - a["t"]).total_seconds()
                row.update(
                    status="ok", interpolated=True,
                    F_lo=round(a["F_lo"] + w * (b["F_lo"] - a["F_lo"]), 3),
                    F_hi=round(a["F_hi"] + w * (b["F_hi"] - a["F_hi"]), 3),
                    face_set_ft=round(
                        a["face_set_ft"] + w * (b["face_set_ft"] - a["face_set_ft"]), 3),
                    partitions_kept=None, mop_hs_m=None,
                    eta_m=None, depth_capped=None)
        rows.append(row)
        t += timedelta(hours=1)
    return rows


# ---------------- archive + commitment writers ----------------

def _write_private(private_dir, date_s, header, rows):
    os.makedirs(private_dir, exist_ok=True)
    path = os.path.join(private_dir, f"{date_s}.jsonl")
    if os.path.exists(path):
        raise FileExistsError(f"private archive already exists: {path}")
    with open(path, "w") as f:
        f.write(json.dumps({"type": "header", **header}) + "\n")
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return path


def _commit(commitments_path, date_s, private_path, status):
    os.makedirs(os.path.dirname(commitments_path), exist_ok=True)
    prev = None
    if os.path.exists(commitments_path):
        with open(commitments_path, "rb") as f:
            lines = [ln for ln in f.read().split(b"\n") if ln.strip()]
        for ln in lines:
            if json.loads(ln)["date"] == date_s:
                raise FileExistsError(
                    f"commitment already exists for {date_s}; "
                    "the archive is append-only")
        if lines:
            prev = hashlib.sha256(lines[-1]).hexdigest()
    with open(private_path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    row = {"date": date_s, "archive_sha256": digest,
           "prev_commitment_sha256": prev,
           "engine_version": ENGINE_VERSION, "status": status}
    with open(commitments_path, "a") as f:
        f.write(json.dumps(row) + "\n")
    return row


def capture(date_s=None, issue=None, private_dir=PRIVATE_DIR,
            commitments_path=COMMITMENTS, simulate_failure=False):
    """One day's capture. Returns the commitment row. Any failure
    still writes a labeled hole and its commitment, then re-raises
    only if even the hole could not be written."""
    issue = issue or datetime.now(timezone.utc)
    date_s = date_s or issue.astimezone(PT).strftime("%Y-%m-%d")
    header = {"date": date_s,
              "issue_time_utc": issue.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "engine_version": ENGINE_VERSION,
              "code_sha256": code_hash(),
              "mapping_sha256": mapping_hash(),
              "label": LABEL,
              "input": "CDIP MOP forecast aggregate spectra "
                       "(socal_alongshore_forecast.nc), MOP-only "
                       "partitions, predicted tide eta",
              "status": "ok"}
    try:
        if simulate_failure:
            raise RuntimeError("simulated engine failure (test)")
        attrs = mop.file_attrs("socal_alongshore_forecast.nc")
        header["input_file_date_created"] = attrs.get("date_created")
        header["input_file_history"] = attrs.get("history")
        times = forecast_times()
        lo = issue - timedelta(hours=3)
        hi = issue + timedelta(hours=LEAD_MAX_H + 3)
        idx = [i for i, t in enumerate(times) if lo <= t <= hi]
        if not idx or times[idx[-1]] < issue + timedelta(hours=LEAD_MAX_H):
            raise RuntimeError(
                f"forecast steps {times[0]}..{times[-1]} do not cover "
                f"leads 0-{LEAD_MAX_H}h from {issue}")
        a, b = idx[0], idx[-1]
        meta = {m["label"]: m for m in mop.aggregate_meta("forecast")}
        labels = sorted({label for _n, label, _p in coast.MOP_SPOTS})
        missing = [l for l in labels if l not in meta]
        if missing:
            raise RuntimeError(f"MOP points missing from aggregate: {missing}")
        try:
            eta_pred = tide.predicted(lo, hi)
            header["tide"] = "CO-OPS 9410580 predicted, metres MLLW"
        except Exception as e:
            eta_pred = {}
            header["tide"] = f"unavailable ({e}); eta null, depth cap " \
                             "uses control depth only"
        with ThreadPoolExecutor(max_workers=8) as ex:
            series = dict(zip(labels, ex.map(
                lambda l: forecast_slice(meta[l]["idx"], a, b), labels)))
        steps = {l: native_steps(series[l], eta_pred) for l in labels}
        rows = []
        for name, label, proxy in coast.MOP_SPOTS:
            rows.extend(hourly_rows(name, label, proxy, steps[label], issue))
        header["breaks"] = len(coast.MOP_SPOTS)
        header["mop_points"] = len(labels)
        header["rows"] = len(rows)
        header["rows_ok"] = sum(1 for r in rows if r["status"] == "ok")
        header["rows_hole"] = header["rows"] - header["rows_ok"]
        if header["rows_ok"] == 0:
            raise RuntimeError("capture produced zero ok rows")
        path = _write_private(private_dir, date_s, header, rows)
        return _commit(commitments_path, date_s, path, "ok")
    except FileExistsError:
        raise
    except Exception as e:
        header["status"] = "hole"
        header["hole_reason"] = f"{type(e).__name__}: {e}"
        path = _write_private(private_dir, date_s, header, [])
        return _commit(commitments_path, date_s, path, "hole")


def verify(private_dir=PRIVATE_DIR, commitments_path=COMMITMENTS):
    """Verify the public chain and each private file's digest.
    Returns (ok, messages)."""
    msgs = []
    if not os.path.exists(commitments_path):
        return False, ["no commitments file"]
    with open(commitments_path, "rb") as f:
        lines = [ln for ln in f.read().split(b"\n") if ln.strip()]
    prev = None
    for ln in lines:
        row = json.loads(ln)
        if row["prev_commitment_sha256"] != prev:
            msgs.append(f"{row['date']}: chain break, prev mismatch")
        path = os.path.join(private_dir, f"{row['date']}.jsonl")
        if not os.path.exists(path):
            msgs.append(f"{row['date']}: private file missing")
        else:
            with open(path, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            if digest != row["archive_sha256"]:
                msgs.append(f"{row['date']}: archive digest mismatch "
                            "(tampered or rewritten)")
        prev = hashlib.sha256(ln).hexdigest()
    return (not msgs), msgs or [f"chain ok, {len(lines)} commitment(s)"]


# ---------------- delayed coarsened cluster archive ----------------

def coarsen(private_path):
    """Cluster-hour medians over distinct MOP points, rounded to
    COARSEN_RESOLUTION_FT. Returns (header, rows)."""
    with open(private_path) as f:
        header = json.loads(f.readline())
        rows = [json.loads(ln) for ln in f if ln.strip()]
    by = {}
    for r in rows:
        if r["status"] != "ok":
            continue
        key = (r["cluster"], r["target_time_utc"])
        # distinct MOP points only: duplicate break names sharing a
        # point must not double-weight the median
        by.setdefault(key, {})[r["mop_point"]] = r
    out = []
    for (cluster, t), pts in sorted(by.items()):
        vals = list(pts.values())
        def med(k):
            return round(statistics.median(v[k] for v in vals)
                         / COARSEN_RESOLUTION_FT) * COARSEN_RESOLUTION_FT
        out.append({"cluster": cluster, "target_time_utc": t,
                    "F_lo_median_ft": med("F_lo"),
                    "F_hi_median_ft": med("F_hi"),
                    "face_set_median_ft": med("face_set_ft"),
                    "mop_points": len(vals)})
    cheader = {"type": "header", "date": header["date"],
               "engine_version": header["engine_version"],
               "label": LABEL,
               "coarsening": f"cluster median over distinct MOP points, "
                             f"rounded to {COARSEN_RESOLUTION_FT} ft; "
                             f"delay {COARSEN_DELAY_DAYS} days"}
    return cheader, out


def publish_coarsened(private_dir=PRIVATE_DIR, coarsened_dir=COARSENED_DIR,
                      today=None):
    """Publish coarsened files for captures at least
    COARSEN_DELAY_DAYS old. Returns list of dates published."""
    today = today or datetime.now(PT).date()
    published = []
    if not os.path.isdir(private_dir):
        return published
    for fn in sorted(os.listdir(private_dir)):
        if not fn.endswith(".jsonl"):
            continue
        date_s = fn[:-6]
        try:
            d = datetime.strptime(date_s, "%Y-%m-%d").date()
        except ValueError:
            continue
        if (today - d).days < COARSEN_DELAY_DAYS:
            continue
        out_path = os.path.join(coarsened_dir, fn)
        if os.path.exists(out_path):
            continue
        header, rows = coarsen(os.path.join(private_dir, fn))
        if not rows:
            continue
        os.makedirs(coarsened_dir, exist_ok=True)
        with open(out_path, "w") as f:
            f.write(json.dumps(header) + "\n")
            for r in rows:
                f.write(json.dumps(r) + "\n")
        published.append(date_s)
    return published


# ---------------- Rule 7 cell reconstruction ----------------

BANDS_FT = [(0.0, 1.0), (1.0, 3.0), (3.0, 4.0), (4.0, 6.0),
            (6.0, float("inf"))]


def lead_bin(lead_h):
    for lo, hi in ((0, 24), (24, 48), (48, 72)):
        if lo <= lead_h < hi or (hi == 72 and lead_h == 72):
            return f"{lo}-{hi}"
    return None


def reconstruct_cell(private_dir, cluster, bin_label, checkins):
    """Rule 7 cell from the private archive alone: match check-in
    records ({break, date, hour, size_band}) to archived rows by
    break, local date and hour, filter to cluster and lead bin, and
    compute band hit rate, band distance, width. Daylight and edit
    window exclusions are the scorer's; this proves the archive
    carries everything matching needs. Nothing is recomputed."""
    rows = {}
    for fn in sorted(os.listdir(private_dir)):
        if not fn.endswith(".jsonl"):
            continue
        with open(os.path.join(private_dir, fn)) as f:
            header = json.loads(f.readline())
            for ln in f:
                if not ln.strip():
                    continue
                r = json.loads(ln)
                if r["status"] != "ok":
                    continue
                key = (r["break"], r["target_date_local"],
                       r["target_hour_local"])
                # earliest issue wins for a given target hour
                if key not in rows or header["issue_time_utc"] < rows[key][0]:
                    rows[key] = (header["issue_time_utc"], r)
    matched = []
    for c in checkins:
        hit = rows.get((c["break"], c["date"], c["hour"]))
        if not hit:
            continue
        r = hit[1]
        if r["cluster"] != cluster or lead_bin(r["lead_h"]) != bin_label:
            continue
        blo, bhi = BANDS_FT[c["size_band"]]
        overlap = r["F_lo"] < bhi and blo < r["F_hi"]
        if overlap:
            dist = 0
        else:
            spanned = [i for i, (l, h) in enumerate(BANDS_FT)
                       if r["F_lo"] < h and l < r["F_hi"]]
            dist = min(abs(i - c["size_band"]) for i in spanned)
        matched.append({"break": c["break"], "date": c["date"],
                        "hour": c["hour"], "size_band": c["size_band"],
                        "F_lo": r["F_lo"], "F_hi": r["F_hi"],
                        "lead_h": r["lead_h"], "hit": overlap,
                        "band_distance": dist,
                        "width_ft": round(r["F_hi"] - r["F_lo"], 3)})
    if not matched:
        return {"cluster": cluster, "lead_bin": bin_label, "matched": 0}
    return {"cluster": cluster, "lead_bin": bin_label,
            "matched": len(matched),
            "band_hit_rate": sum(m["hit"] for m in matched) / len(matched),
            "mean_band_distance":
                sum(m["band_distance"] for m in matched) / len(matched),
            "mean_width_ft":
                sum(m["width_ft"] for m in matched) / len(matched),
            "records": matched}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    cap = sub.add_parser("capture")
    cap.add_argument("--date")
    cap.add_argument("--simulate-failure", action="store_true",
                     help="test only: write a labeled hole")
    sub.add_parser("verify")
    sub.add_parser("publish-coarsened")
    args = ap.parse_args()
    if args.cmd == "capture":
        row = capture(date_s=args.date,
                      simulate_failure=args.simulate_failure)
        print(json.dumps(row))
        return 0 if row["status"] == "ok" else 1
    if args.cmd == "verify":
        ok, msgs = verify()
        for m in msgs:
            print(m)
        return 0 if ok else 1
    if args.cmd == "publish-coarsened":
        print(json.dumps(publish_coarsened()))
        return 0


if __name__ == "__main__":
    sys.exit(main())
