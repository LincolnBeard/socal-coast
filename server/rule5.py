#!/usr/bin/env python3
"""Rule 5 packet machinery: frozen definitions, private r mirror with
hash commitments, level fallback, storm definition, join, scorer.

Governing packet: research/RULE5_PACKET.md (frozen 2026-12-18).
Rules: research/scoring-rules.md Rule 5 + v3 clause 12.
Brief: research/RULE5_PACKET_BRIEF.md.

Nothing here changes live behavior: no cap, verdict, or outlook wire
shape changes. r is captured privately only; public files carry hash
commitments, the station map, and the level fallback constants.

Layout:
  private mirror   ~/workspace/socal-coast-private/rule5-mirror/
                   <YYYY-MM-DD>.jsonl (one file per local day)
  public commits   data/rule5/commitments.jsonl (hash-chained)
  public packet    research/RULE5_PACKET.md
  public join keys data/rule5/station-map.json
  public fallback  data/rule5/level-fallback.json

Run (from server/):
  python3 rule5.py capture [--date YYYY-MM-DD]
  python3 rule5.py verify
  python3 rule5.py fallback   (regenerate level-fallback.json)
  python3 rule5.py synthetic  (scorer smoke run on synthetic labels)
"""
import argparse
import hashlib
import json
import math
import os
import random
import sys
from datetime import date, timedelta
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PACKET_DATE = "2026-12-18"
PACKET_VERSION = "rule5-packet-v1"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIVATE_DIR = os.environ.get(
    "SOCAL_RULE5_PRIVATE_DIR",
    os.path.expanduser("~/workspace/socal-coast-private/rule5-mirror"))
COMMITMENTS = os.path.join(REPO, "data", "rule5", "commitments.jsonl")
STATION_MAP = os.path.join(REPO, "data", "rule5", "station-map.json")
FALLBACK = os.path.join(REPO, "data", "rule5", "level-fallback.json")

RAIN_THRESHOLD_IN = 0.20
WINDOW_DAYS = 14          # scored break-days: storm day 0..14 inclusive
EXCEEDANCE_PER_100ML = 104
BOOTSTRAP_SEED = 20261218
BOOTSTRAP_RESAMPLES = 2000
ALPHA_FAMILY = 0.05
WINTER_LOOKS = (1, 2, 3, 4, 5, 6)   # looks after each winter
VERDICT_EARLIEST_WINTER = 4


# ---------------- level fallback (historical out-of-fold only) ------
# Derivation data, named and public: research/outlook-model-spec.md
# section 5.1, leave-one-water-year-out evaluation, post-storm days
# 0-14 pooled over fitted/partial sets: n=7855, fails=784,
# miss model_low=0.3048, false alarm model_elev=0.3161,
# miss rule=0.4477, false alarm rule=0.2168. The published aggregates
# identify exactly two outlook states (low vs elevated-or-high) and
# two rule states (clean vs dirty); elevated and high are not split
# because the aggregates do not identify the split. No live label
# enters these constants.
OOF = {"n": 7855, "fails": 784,
       "miss_model_low": 0.3048469387755102,
       "false_alarm_model_elev": 0.31607976240984303,
       "miss_rule": 0.4477040816326531,
       "false_alarm_rule": 0.2168010182435299}


def _rate(fails_in_state, passes_in_state):
    return fails_in_state / (fails_in_state + passes_in_state)


def derive_fallback(oof=OOF):
    n, fails = oof["n"], oof["fails"]
    passes = n - fails
    f_low = oof["miss_model_low"] * fails
    p_flag = oof["false_alarm_model_elev"] * passes
    f_flag = fails - f_low
    p_low = passes - p_flag
    f_rule_clean = oof["miss_rule"] * fails
    p_rule_dirty = oof["false_alarm_rule"] * passes
    f_rule_dirty = fails - f_rule_clean
    p_rule_clean = passes - p_rule_dirty
    return {
        "version": "rule5-level-fallback-v1",
        "frozen": PACKET_DATE,
        "derivation": ("research/outlook-model-spec.md section 5.1 "
                       "leave-one-water-year-out post-storm aggregates "
                       "(n=7855, fails=784); two-state rates solved "
                       "exactly from published miss/false-alarm rates; "
                       "no live label used"),
        "level_probability": {
            "low": _rate(f_low, p_low),
            "elevated": _rate(f_flag, p_flag),
            "high": _rate(f_flag, p_flag),
        },
        "level_split_note": ("elevated and high share the flagged rate: "
                             "published aggregates do not identify the "
                             "split, and inventing one would be tuning"),
        "calibrated_rule_probability": {
            "dirty": _rate(f_rule_dirty, p_rule_dirty),
            "clean": _rate(f_rule_clean, p_rule_clean),
        },
        "persistence_probability": {
            "prior_fail": _rate(f_flag, p_flag),
            "prior_pass": _rate(f_low, p_low),
            "no_prior": fails / n,
        },
        "pooled_fail_rate": fails / n,
    }


def load_fallback():
    with open(FALLBACK) as f:
        return json.load(f)


# ---------------- storm definition ----------------------------------
def storm_days_from_archive(days):
    """Implementation A. Input: {date_iso: archive_doc}. A storm day 0
    is a local date whose archived core-spot runoff shows
    rain_72h_in >= 0.20 at any core spot, preceded by a date below
    threshold or absent (run start). Scored window: day 0..14 after
    each storm day 0; overlapping windows merge, storm id is the
    earliest contributing day 0. Returns {date_iso: storm_id}."""
    wet = {}
    for d_iso, doc in days.items():
        spots = ((doc.get("ours") or {}).get("doc") or {}).get("spots") or []
        vals = [(s.get("runoff") or {}).get("rain_72h_in") for s in spots]
        vals = [v for v in vals if isinstance(v, (int, float))]
        wet[d_iso] = bool(vals) and max(vals) >= RAIN_THRESHOLD_IN
    starts = []
    for d_iso in sorted(wet):
        if not wet[d_iso]:
            continue
        prev = (date.fromisoformat(d_iso) - timedelta(days=1)).isoformat()
        if not wet.get(prev):
            starts.append(d_iso)
    out = {}
    for s in starts:
        d0 = date.fromisoformat(s)
        for k in range(WINDOW_DAYS + 1):
            key = (d0 + timedelta(days=k)).isoformat()
            out.setdefault(key, s)
    return out


def storm_days_from_archive_b(days):
    """Implementation B, independent formulation for the agreement
    test: scan dates in order, track current storm start, emit the
    window when a wet run begins."""
    out = {}
    prev_wet = False
    for d_iso in sorted(days):
        doc = days[d_iso]
        spots = ((doc.get("ours") or {}).get("doc") or {}).get("spots") or []
        wet = any(isinstance((s.get("runoff") or {}).get("rain_72h_in"),
                             (int, float))
                  and s["runoff"]["rain_72h_in"] >= RAIN_THRESHOLD_IN
                  for s in spots)
        if wet and not prev_wet:
            d0 = date.fromisoformat(d_iso)
            for k in range(WINDOW_DAYS + 1):
                out.setdefault((d0 + timedelta(days=k)).isoformat(), d_iso)
        prev_wet = wet
    return out


def scored_break_day(storm_in, storm_day_t):
    """Prospective form, from mirror fields: a break-day is scored
    when the issued storm total is at/over threshold and the storm
    day t is within 0..14. Routine stratum: storm_in below threshold
    (dual-gate candidate reporting only, not a Rule 5 gate)."""
    if storm_in is None:
        return False
    return storm_in >= RAIN_THRESHOLD_IN and 0 <= storm_day_t <= WINDOW_DAYS


# ---------------- join ----------------------------------------------
def load_station_map():
    with open(STATION_MAP) as f:
        return json.load(f)


def sample_outcome(rows):
    """Worst-of-day across replicates and the break station set.
    rows: [{station, result, qualifier}]. Exceedance >104; '<'/ND
    pass; '>'/'>=' at or above 104 fail (spec section 1.1)."""
    worst = None
    for r in rows:
        q = (r.get("qualifier") or "").strip()
        v = r.get("result")
        if q in ("<", "ND") or v is None:
            fail = False
        elif q in (">", ">="):
            fail = v >= EXCEEDANCE_PER_100ML
        else:
            fail = v > EXCEEDANCE_PER_100ML
        worst = fail if worst is None else (worst or fail)
    return worst


def join_labels(predictions, samples, packet_date=PACKET_DATE,
                first_join_date=None):
    """Join BeachWatch sample rows to issued predictions.
    predictions: [{break, date, r, level, county_posted, storm_id}]
    samples: [{station, date, result, qualifier}]
    Refuses to run against an undated packet or a packet dated after
    the first join (pass test 1). Date alignment: sample date joins
    the outlook issued the morning of the sample date (same local
    date). Unmatched stations logged, never reassigned."""
    if not packet_date:
        raise ValueError("undated packet: join refused")
    if first_join_date and packet_date > first_join_date:
        raise ValueError("packet post-dates first join: join refused")
    smap = load_station_map()["breaks"]
    station_to_breaks = {}
    for name, ent in smap.items():
        for st in ent["stations"]:
            station_to_breaks.setdefault(st, []).append(name)
    by_break_date = {}
    unmatched = set()
    for s in samples:
        names = station_to_breaks.get(s["station"])
        if not names:
            unmatched.add(s["station"])
            continue
        for name in names:
            by_break_date.setdefault((name, s["date"]), []).append(s)
    joined, excluded = [], []
    for p in predictions:
        ent = smap.get(p["break"])
        if ent is None or not ent["stations"] or \
                ent["status"].startswith("insufficient"):
            excluded.append({**p, "exclude_reason": "no-station-or-insufficient"})
            continue
        rows = by_break_date.get((p["break"], p["date"]))
        if not rows:
            continue
        joined.append({**p, "fail": sample_outcome(rows),
                       "n_samples": len(rows)})
    return {"joined": joined, "excluded": excluded,
            "unmatched_stations": sorted(unmatched)}


# ---------------- scorer --------------------------------------------
def _brier(rows, key):
    return sum((r[key] - (1.0 if r["fail"] else 0.0)) ** 2
               for r in rows) / len(rows)


def _skill(rows, key, base_key):
    b, bb = _brier(rows, key), _brier(rows, base_key)
    return 1.0 - b / bb if bb > 0 else 0.0


def _miss_rate(rows, flagged_key):
    fails = [r for r in rows if r["fail"]]
    if not fails:
        return None
    return sum(1 for r in fails if not r[flagged_key]) / len(fails)


def storm_bootstrap_skill(rows, key="p_model", base_key="p_rule",
                          resamples=BOOTSTRAP_RESAMPLES,
                          seed=BOOTSTRAP_SEED):
    """Bootstrap over storms (cluster unit), not rows or years."""
    storms = {}
    for r in rows:
        storms.setdefault(r["storm_id"], []).append(r)
    ids = sorted(storms)
    if not ids:
        return {"skill": None, "ci95": [None, None], "n_storms": 0}
    rng = random.Random(seed)
    vals = []
    for _ in range(resamples):
        sample = []
        for _ in ids:
            sample.extend(storms[rng.choice(ids)])
        vals.append(_skill(sample, key, base_key))
    vals.sort()
    return {"skill": _skill(rows, key, base_key),
            "ci95": [vals[int(0.025 * resamples)],
                     vals[min(resamples - 1, int(0.975 * resamples))]],
            "n_storms": len(ids)}


def alpha_boundaries(looks=WINTER_LOOKS, alpha=ALPHA_FAMILY):
    """Lan-DeMets O'Brien-Fleming spending across winter looks,
    same family form as scoring-rules v3 clause 14."""
    z = NormalDist().inv_cdf(1 - alpha / 2)
    spent = []
    for k in looks:
        t = k / looks[-1]
        spent.append(2 * (1 - NormalDist().cdf(z / math.sqrt(t))))
    crit = []
    prev = 0.0
    for s in spent:
        incr = max(s - prev, 1e-12)
        crit.append(NormalDist().inv_cdf(1 - incr / 2))
        prev = s
    return {"family_alpha": alpha,
            "spending": "Lan-DeMets O'Brien-Fleming",
            "looks_winters": list(looks),
            "cumulative_alpha_spent": [round(s, 6) for s in spent],
            "critical_z": [round(c, 3) for c in crit],
            "verdict_earliest_winter": VERDICT_EARLIEST_WINTER}


def score(rows, winter_index=1):
    """Rule 5 scoring from packet definitions alone.
    rows: joined break-days with p_model, p_rule, p_persist,
    flagged_model (level != low), flagged_rule (rule dirty),
    county_posted, storm_id, fail, routine (bool).
    Primary stratum excludes county-posted break-days (level forced
    high by posting is circular, spec 5.2); all-days stratum reported
    alongside. Dual-gate routine skill is reported as a candidate
    stratum only; it is not a Rule 5 gate (v3 clause 12 bar is
    unchanged; dual gate belongs to the item 7 challenger)."""
    primary = [r for r in rows if not r.get("county_posted")]
    routine = [r for r in rows if r.get("routine")]
    boot = storm_bootstrap_skill(primary)
    out = {
        "packet_version": PACKET_VERSION,
        "winter_index": winter_index,
        "n_primary": len(primary),
        "n_all": len(rows),
        "n_county_posted_excluded": len(rows) - len(primary),
        "brier_skill_vs_rule": boot["skill"],
        "brier_skill_ci95_storm_bootstrap": boot["ci95"],
        "n_storms": boot["n_storms"],
        "brier_skill_vs_persistence":
            _skill(primary, "p_model", "p_persist") if primary else None,
        "miss_rate_model": _miss_rate(primary, "flagged_model"),
        "miss_rate_rule": _miss_rate(primary, "flagged_rule"),
        "routine_stratum_candidate": {
            "n": len(routine),
            "brier_skill_vs_rule":
                _skill(routine, "p_model", "p_rule") if routine else None,
            "status": "candidate reporting only, not a Rule 5 gate",
        },
        "alpha": alpha_boundaries(),
    }
    miss_ok = (out["miss_rate_model"] is not None
               and out["miss_rate_rule"] is not None
               and out["miss_rate_rule"] - out["miss_rate_model"] >= 0.10)
    out["bar"] = {
        "skill_at_least_0.03": bool(boot["skill"] is not None
                                    and boot["skill"] >= 0.03),
        "bootstrap_lower_bound_above_0":
            bool(boot["ci95"][0] is not None and boot["ci95"][0] > 0),
        "miss_at_least_10_points_under_rule": bool(miss_ok),
        "skill_vs_persistence_above_0":
            bool(out["brier_skill_vs_persistence"] is not None
                 and out["brier_skill_vs_persistence"] > 0),
    }
    out["verdict_allowed"] = winter_index >= VERDICT_EARLIEST_WINTER
    out["beats_rule"] = bool(out["verdict_allowed"]
                             and all(out["bar"].values()))
    if not out["verdict_allowed"]:
        out["verdict_note"] = ("descriptive only before winter %d; "
                               "no water accuracy claim"
                               % VERDICT_EARLIEST_WINTER)
    return out


# ---------------- private r mirror + hash commitments ---------------
def _sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def _commitment_lines():
    if not os.path.exists(COMMITMENTS):
        return []
    with open(COMMITMENTS, "rb") as f:
        return [ln for ln in f.read().splitlines() if ln.strip()]


def capture(date_iso=None, risks=None):
    """Capture one day of issued r privately; append public hash
    commitment. Append-only: recapture of a committed date refused.
    A capture with no risks writes a labeled hole."""
    date_iso = date_iso or date.today().isoformat()
    lines = _commitment_lines()
    for ln in lines:
        if json.loads(ln)["date"] == date_iso:
            raise ValueError("date already committed; mirror is append-only")
    if risks is None:
        import coast
        risks = coast.all_outlook_risks()
    rows = risks.get("breaks") or []
    os.makedirs(PRIVATE_DIR, exist_ok=True)
    path = os.path.join(PRIVATE_DIR, date_iso + ".jsonl")
    status = "ok" if rows else "hole"
    with open(path, "w") as f:
        f.write(json.dumps({"date": date_iso, "status": status,
                            "packet_version": PACKET_VERSION,
                            "issued_at": risks.get("updated")},
                           sort_keys=True) + "\n")
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    with open(path, "rb") as f:
        digest = _sha256_bytes(f.read())
    prev = _sha256_bytes(lines[-1]) if lines else None
    commit = {"date": date_iso, "archive_sha256": digest,
              "prev_commitment_sha256": prev,
              "packet_version": PACKET_VERSION, "status": status,
              "n_breaks": len(rows)}
    os.makedirs(os.path.dirname(COMMITMENTS), exist_ok=True)
    with open(COMMITMENTS, "a") as f:
        f.write(json.dumps(commit, sort_keys=True) + "\n")
    return commit


def verify():
    lines = _commitment_lines()
    prev = None
    results = []
    for ln in lines:
        c = json.loads(ln)
        ok_prev = c["prev_commitment_sha256"] == prev
        path = os.path.join(PRIVATE_DIR, c["date"] + ".jsonl")
        ok_file = False
        if os.path.exists(path):
            with open(path, "rb") as f:
                ok_file = _sha256_bytes(f.read()) == c["archive_sha256"]
        results.append({"date": c["date"], "status": c["status"],
                        "chain_ok": ok_prev, "file_ok": ok_file})
        prev = _sha256_bytes(ln)
    return results


def synthetic_rows(n_storms=12, seed=7):
    rng = random.Random(seed)
    fb = derive_fallback()
    rows = []
    for s in range(n_storms):
        for b in range(20):
            fail = rng.random() < 0.18
            p_model = 0.35 if rng.random() < (0.7 if fail else 0.3) else 0.05
            rows.append({
                "break": "Synthetic", "date": "2027-01-01",
                "storm_id": "synthetic-%02d" % s, "fail": fail,
                "p_model": p_model,
                "p_rule": fb["calibrated_rule_probability"]["dirty"]
                          if b < 6 else
                          fb["calibrated_rule_probability"]["clean"],
                "p_persist": fb["persistence_probability"]["no_prior"],
                "flagged_model": p_model > 0.10,
                "flagged_rule": b < 6,
                "county_posted": b == 0,
                "routine": False,
            })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["capture", "verify", "fallback",
                                    "synthetic"])
    ap.add_argument("--date")
    a = ap.parse_args()
    if a.cmd == "capture":
        print(json.dumps(capture(a.date), indent=1))
    elif a.cmd == "verify":
        print(json.dumps(verify(), indent=1))
    elif a.cmd == "fallback":
        os.makedirs(os.path.dirname(FALLBACK), exist_ok=True)
        with open(FALLBACK, "w") as f:
            json.dump(derive_fallback(), f, indent=1)
            f.write("\n")
        print(json.dumps(derive_fallback(), indent=1))
    elif a.cmd == "synthetic":
        print(json.dumps(score(synthetic_rows(), winter_index=1),
                         indent=1))


if __name__ == "__main__":
    main()
