#!/usr/bin/env python3
"""Score the verification archive against reality.

Implements research/scoring-rules.md v3 (adopted 2026-12-17).
Reads committed archive files in data/archive/, the public face
archive commitments, and (for Rule 7 only) the private exact face
archive plus check-in records when present. Writes
data/archive/scores.json and prints a markdown scoreboard draft.
Run: python3 server/score_archive.py

v3 changes (see rules file): suppression of below-minimum metrics
(counts only, values absent), issue-day sampling unit, complete
bins only, circular moving-block bootstrap (block 4 issue days,
3/5 sensitivity), paired-difference ranking against delta_min with
Holm adjustment, .spec period index correction, frozen terciles,
Rule 3 one row per break-day under a frozen county matcher, SRF
period cells, climatology-vs-offshore retirement, named-model
identity/null integrity, Rule 5 packet freeze by reference (absent
until frozen and joined), Rule 7 archive discipline, and
champion/challenger alpha spending. The withdrawn v1 skill figure
stays withdrawn and is never emitted as a result.
"""

import glob
import hashlib
import json
import math
import os
import random
import re
import statistics
from bisect import bisect_left
from collections import Counter
from datetime import date, datetime, time as dtime, timedelta, timezone
from statistics import NormalDist
from zoneinfo import ZoneInfo

PT = ZoneInfo("America/Los_Angeles")
M2FT = 3.28084
RULES_VERSION = "v3 (2026-12-17)"
MIN_DAYS = 30
BOOT_SEED = 20261205
BOOT_N = 2000
BLOCK_LEN = 4
BLOCK_SENSITIVITY = (3, 5)
COMPLETE_FRACTION = 0.5
DELTA_MIN_HS_M = 0.02
DELTA_MIN_FACE_HIT_POINTS = 10.0
DELTA_MIN_FACE_INTERVAL_GAIN = 0.05
DELTA_MIN_RULE5_BRIER_SKILL = 0.03
ALPHA_FAMILY = 0.05
ALPHA_LOOK_DAYS = (30, 60, 90, 180)
FUTILITY_CONDITIONAL_POWER = 0.20
CHALLENGER_CAP_PER_QUARTER = 2
ALL_NULL_RETURN_DAYS = 7
# Frozen terciles (D7): NDBC historical stdmet WVHT, metres,
# 2015-2025 inclusive, missing (>=99) excluded, linear-interpolation
# quantiles at 1/3 and 2/3. Computed at adoption 2026-12-17 from
# https://www.ndbc.noaa.gov/data/historical/stdmet/{stn}h{year}.txt.gz
# n=188820 (46222), n=187334 (46224). See scoring-rules.md v3 clause 7.
TERCILES_M = {"46222": (0.76, 1.00), "46224": (0.77, 0.98)}
OUTLETS = {"River Jetties", "Salt Creek", "Aliso Beach", "Poche Beach",
           "Doheny State Beach", "San Onofre", "Cottons",
           "Upper Trestles", "Middles", "Lower Trestles", "Church"}
LABEL_STATION = {"OC427": "46222", "OC447": "46222", "OC515": "46222",
                 "OC337": "46222", "OC043": "46224"}
MOP_POINTS = {"OC427": {"spot": "Blackies / Newport Pier"},
              "OC447": {"spot": "Newport, low 30s"},
              "OC515": {"spot": "Huntington Pier"},
              "OC337": {"spot": "Crystal Cove"},
              "OC043": {"spot": "San Clemente Pier"}}
try:
    from collect_archive import MOP_POINTS as _COLLECTOR_MOP_POINTS
    MOP_POINTS = _COLLECTOR_MOP_POINTS
except Exception:
    pass
SPOT_TO_LABEL = {v["spot"]: k for k, v in MOP_POINTS.items()}
COMPASS = {"N": 0, "NNE": 22.5, "NE": 45, "ENE": 67.5, "E": 90,
           "ESE": 112.5, "SE": 135, "SSE": 157.5, "S": 180,
           "SSW": 202.5, "SW": 225, "WSW": 247.5, "W": 270,
           "WNW": 292.5, "NW": 315, "NNW": 337.5}
BANDS_FT = [(0.0, 1.0), (1.0, 3.0), (3.0, 4.0), (4.0, 6.0),
            (6.0, float("inf"))]

# Frozen county matcher (v3 clause 8). Keys are normalized substrings
# matched against a parsed posting entry, never the whole section
# text (boilerplate must not match). This table is printed in
# research/scoring-rules.md; the two must agree exactly. The scorer
# deliberately does not import the live production matcher.
COUNTY_MATCHER = {
    "15th Street": ["15th street"],
    "204s": ["204s"],
    "36th Street": ["36th street"],
    "40th Street": ["40th street"],
    "54th Street": ["54th street"],
    "56th Street": ["56th street"],
    "Agate Street": ["agate street"],
    "Aliso Beach": ["aliso"],
    "Blackies / Newport Pier": ["blackies", "newport pier"],
    "Bolsa Chica": ["bolsa chica"],
    "Brooks Street": ["brooks street"],
    "Church": ["church", "san mateo creek"],
    "Corona del Mar": ["corona del mar"],
    "Cottons": ["cottons", "san mateo creek"],
    "Crescent Bay": ["crescent bay"],
    "Crystal Cove": ["crystal cove"],
    "Doheny State Beach": ["doheny", "san juan creek"],
    "Huntington Cliffs": ["huntington cliffs"],
    "Huntington Pier": ["huntington pier", "huntington beach pier"],
    "Lower Trestles": ["lower trestles", "san mateo creek"],
    "Magnolia Street": ["magnolia street"],
    "Middles": ["middles", "san mateo creek"],
    "Newport Pier": ["newport pier"],
    "Newport, low 30s": ["newport low 30s", "32nd street", "30th street"],
    "Poche Beach": ["poche"],
    "River Jetties": ["river jetties", "santa ana river"],
    "Rockpile": ["rockpile"],
    "Salt Creek": ["salt creek"],
    "San Clemente Pier": ["san clemente pier"],
    "San Clemente State Beach": ["san clemente state beach"],
    "San Onofre": ["san onofre"],
    "Seal Beach Pier": ["seal beach"],
    "T-Street": ["t street", "t-street"],
    "Thalia Street": ["thalia street"],
    "The Wedge": ["the wedge"],
    "Upper Trestles": ["upper trestles", "san mateo creek"],
}
# Posting places that are explicitly not a scored break. An entry
# matching one of these is listed as no-break with this reason,
# never silently dropped (v3 clause 8).
COUNTY_NO_BREAK = {
    "broadway creek": "Broadway Creek at Laguna Main Beach is not a scored break",
    "laguna main beach": "Laguna Main Beach is not a scored break",
    "huntington harbour": "Huntington Harbour is not a scored break",
    "coral cay": "Coral Cay Beach is not a scored break",
    "newport bay": "Newport Bay is not a scored break",
    "tower harbor": "Tower Harbor Marina is not a scored break",
}
CANONICAL_BREAK = {"Blackies": "Blackies / Newport Pier",
                   "Huntington Beach Pier": "Huntington Pier"}


def parse_z(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)


def parse_iso(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def lead_bin(hours):
    if hours is None or hours < 0 or hours >= 144:
        return None
    lo = int(hours // 24) * 24
    return f"{lo}-{lo + 24}"


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


# ---------------- statistics core (suppression first) ----------------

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


def _block_resample(day_lists, rng, block_len=BLOCK_LEN):
    """One circular moving-block resample of issue days (v3 clause 4)."""
    n = len(day_lists)
    if n == 0:
        return []
    out = []
    while len(out) < n:
        start = rng.randrange(n)
        for j in range(block_len):
            out.append(day_lists[(start + j) % n])
            if len(out) >= n:
                break
    return out


def _ci_from_values(vals):
    if len(vals) < 100:
        return None
    vals = sorted(vals)
    return [round(vals[int(0.025 * len(vals))], 3),
            round(vals[min(len(vals) - 1, int(0.975 * len(vals)))], 3)]


def _boot_ci(day_lists, stat_keys, block_len=BLOCK_LEN):
    if len(day_lists) < 2:
        return None
    rng = random.Random(BOOT_SEED)
    acc = {k: [] for k in stat_keys}
    for _ in range(BOOT_N):
        pooled = []
        for dl in _block_resample(day_lists, rng, block_len):
            pooled.extend(dl)
        s = _stats(pooled)
        for k in stat_keys:
            if s[k] is not None:
                acc[k].append(s[k])
    return {k: _ci_from_values(v) for k, v in acc.items()}


def _target_days(rows_by_day):
    days = set()
    for rows in rows_by_day.values():
        for r in rows:
            if len(r) > 4 and r[4]:
                days.add(str(r[4])[:10])
    return len(days)


def cell(pairs_by_day):
    """Gated metrics. Below MIN_DAYS issue days: counts only, every
    metric null (v3 clause 1). pairs_by_day rows may be (fc, obs) or
    longer tuples whose first two items are (fc, obs)."""
    days = sorted(pairs_by_day)
    pooled = [(r[0], r[1]) for d in days for r in pairs_by_day[d]]
    published = len(days) >= MIN_DAYS
    out = {"n": len(pooled), "n_days": len(days),
           "n_target_days": _target_days(pairs_by_day),
           "published": published,
           "mae": None, "bias": None, "rmse": None,
           "correlation": None, "scatter_index": None,
           "ci95": None, "ci95_sensitivity": None}
    if not published:
        return out
    s = _stats(pooled)
    out.update({k: s[k] for k in ("mae", "bias", "rmse", "correlation",
                                  "scatter_index")})
    day_lists = [[(r[0], r[1]) for r in pairs_by_day[d]] for d in days]
    keys = ["mae", "bias", "rmse", "correlation", "scatter_index"]
    out["ci95"] = _boot_ci(day_lists, keys, BLOCK_LEN)
    out["ci95_sensitivity"] = {
        str(L): _boot_ci(day_lists, keys, L) for L in BLOCK_SENSITIVITY}
    return out


def _complete_filter(rows_by_day, meta):
    """v3 clause 3. meta: {expected: {day:{series:count}},
    bin_end: {day:datetime}, truth_end: datetime}. Returns
    (filtered_rows_by_day, excluded[{date, reason}])."""
    if not meta:
        return rows_by_day, []
    expected = meta.get("expected") or {}
    bin_end = meta.get("bin_end") or {}
    truth_end = meta.get("truth_end")
    kept, excluded = {}, []
    for day in sorted(set(rows_by_day) | set(expected)):
        rows = rows_by_day.get(day) or []
        exp = expected.get(day) or {}
        be = bin_end.get(day)
        if be is not None and truth_end is not None and truth_end <= be:
            excluded.append({"date": day,
                             "reason": "bin window not elapsed or truth "
                                       "coverage does not extend past bin end"})
            continue
        if not exp:
            if rows:
                kept[day] = rows
            continue
        scored = Counter(r[5] if len(r) > 5 else "series" for r in rows)
        short = [s for s, e in exp.items()
                 if e > 0 and scored.get(s, 0) / e < COMPLETE_FRACTION]
        if short:
            excluded.append({"date": day,
                             "reason": "scored fraction below one half "
                                       "for at least one series"})
            continue
        if rows:
            kept[day] = rows
    return kept, excluded


def score_rows(rows_by_day, meta=None, include_climatology=True):
    """rows: {issue_day: [(fc, obs, persistence, climatology,
    target_iso, series_id), ...]}. Returns (cells, excluded_days)."""
    rows_by_day, excluded = _complete_filter(rows_by_day, meta)

    def pick(i, j):
        out = {}
        for d, rows in rows_by_day.items():
            ps = [r for r in rows if r[i] is not None and r[j] is not None]
            # cell() reads r[0], r[1]; rebuild so fc/obs lead
            ps = [(r[i], r[j], None, None,
                   r[4] if len(r) > 4 else None,
                   r[5] if len(r) > 5 else "series") for r in ps]
            if ps:
                out[d] = ps
        return out

    def skill(base_i):
        trip = {}
        for d, rows in rows_by_day.items():
            ts = [(r[0], r[base_i], r[1]) for r in rows
                  if r[0] is not None and r[base_i] is not None
                  and r[1] is not None]
            if ts:
                trip[d] = ts
        days = sorted(trip)
        pooled = [t for d in days for t in trip[d]]
        published = len(days) >= MIN_DAYS
        out = {"value": None, "ci95": None, "ci95_sensitivity": None,
               "published": published, "n": len(pooled),
               "n_days": len(days),
               "n_target_days": _target_days(rows_by_day)}
        if not pooled or not published:
            return out
        mae_m = sum(abs(f - o) for f, _, o in pooled) / len(pooled)
        mae_b = sum(abs(b - o) for _, b, o in pooled) / len(pooled)
        out["value"] = round(1 - mae_m / mae_b, 3) if mae_b else None
        if len(days) >= 2 and out["value"] is not None:
            lists = [trip[d] for d in days]

            def boot(block_len):
                rng = random.Random(BOOT_SEED)
                vals = []
                for _ in range(BOOT_N):
                    sample = []
                    for dl in _block_resample(lists, rng, block_len):
                        sample.extend(dl)
                    mm = sum(abs(f - o) for f, _, o in sample) / len(sample)
                    mb = sum(abs(b - o) for _, b, o in sample) / len(sample)
                    if mb:
                        vals.append(1 - mm / mb)
                return _ci_from_values(vals)

            out["ci95"] = boot(BLOCK_LEN)
            out["ci95_sensitivity"] = {str(L): boot(L)
                                       for L in BLOCK_SENSITIVITY}
        return out

    out = {"model": cell(pick(0, 1)),
           "persistence": cell(pick(2, 1)),
           "skill_vs_persistence": skill(2)}
    if include_climatology:
        out["climatology"] = cell(pick(3, 1))
        out["skill_vs_climatology"] = skill(3)
    return out, excluded


def holm_adjust(pvals):
    """Holm step-down adjusted p-values, input order preserved."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [None] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * pvals[i])
        adj[i] = min(1.0, running)
    return adj


def paired_rankings(by_source, delta_min=DELTA_MIN_HS_M):
    """v3 clause 5. by_source: {source: {bin: {issue_day:
    [(target_iso, fc, obs), ...]}}}. Family = one lead bin (caller
    scopes truth tier). Below MIN_DAYS common issue days: counts
    only, no difference, interval, or p-value."""
    bins = sorted({b for src in by_source.values() for b in src})
    out = {}
    for b in bins:
        sources = sorted(s for s in by_source if by_source[s].get(b))
        entries = []
        for i, a in enumerate(sources):
            for c in sources[i + 1:]:
                days = sorted(set(by_source[a][b]) & set(by_source[c][b]))
                per_day = []
                n = 0
                for d in days:
                    ta = {t: (f, o) for t, f, o in by_source[a][b][d]}
                    tc = {t: (f, o) for t, f, o in by_source[c][b][d]}
                    common = sorted(set(ta) & set(tc))
                    if not common:
                        continue
                    ea = [abs(ta[t][0] - ta[t][1]) for t in common]
                    ec = [abs(tc[t][0] - tc[t][1]) for t in common]
                    per_day.append((d, ea, ec))
                    n += len(common)
                entry = {"source_a": a, "source_b": c, "n": n,
                         "n_days": len(per_day),
                         "published": len(per_day) >= MIN_DAYS,
                         "mae_difference_a_minus_b": None, "ci95": None,
                         "p_value": None, "p_value_holm": None,
                         "delta_min": delta_min, "statement": None}
                if entry["published"]:
                    def diff(day_subset):
                        na = sum(len(x[1]) for x in day_subset)
                        if not na:
                            return None
                        return (sum(sum(x[1]) for x in day_subset) / na
                                - sum(sum(x[2]) for x in day_subset) / na)
                    point = diff(per_day)
                    rng = random.Random(BOOT_SEED)
                    vals = []
                    for _ in range(BOOT_N):
                        v = diff(_block_resample(per_day, rng, BLOCK_LEN))
                        if v is not None:
                            vals.append(v)
                    entry["mae_difference_a_minus_b"] = round(point, 4)
                    entry["ci95"] = _ci_from_values(vals)
                    if vals:
                        if point >= 0:
                            p = sum(1 for v in vals if v <= 0) / len(vals)
                        else:
                            p = sum(1 for v in vals if v >= 0) / len(vals)
                        entry["p_value"] = round(min(1.0, 2 * p), 4)
                    ci = entry["ci95"]
                    if ci and ci[1] < 0 and abs(point) > delta_min:
                        entry["statement"] = f"{a} ranks above {c}"
                    elif ci and ci[0] > 0 and abs(point) > delta_min:
                        entry["statement"] = f"{c} ranks above {a}"
                    elif ci and (ci[1] < 0 or ci[0] > 0):
                        entry["statement"] = ("distinguishable, below the "
                                              "important-difference floor")
                    else:
                        entry["statement"] = "not distinguishable"
                else:
                    entry["statement"] = ("counts only, below the "
                                          "30-issue-day minimum")
                entries.append(entry)
        tested = [e for e in entries if e["p_value"] is not None]
        if tested:
            for e, adj in zip(tested,
                              holm_adjust([e["p_value"] for e in tested])):
                e["p_value_holm"] = round(adj, 4)
        out[b] = entries
    return out


# ---------------- alpha spending (v3 clause 14) ----------------

def _alpha_spent(t, alpha=ALPHA_FAMILY):
    """Lan-DeMets O'Brien-Fleming spending function, two-sided."""
    if t <= 0:
        return 0.0
    if t >= 1:
        return alpha
    z = NormalDist().inv_cdf(1 - alpha / 2)
    return 2 * (1 - NormalDist().cdf(z / math.sqrt(t)))


def alpha_boundaries(look_days=ALPHA_LOOK_DAYS, alpha=ALPHA_FAMILY):
    """Critical z values by recursive numerical integration of the
    sequential standardized statistic (information fractions are
    look_days / final look)."""
    fracs = [d / look_days[-1] for d in look_days]
    spent = [_alpha_spent(t, alpha) for t in fracs]
    # density grid for Z_k among survivors
    lo, hi, step = -8.0, 8.0, 0.01
    grid = [lo + i * step for i in range(int((hi - lo) / step) + 1)]
    nd = NormalDist()
    dens = [nd.pdf(z) for z in grid]
    bounds = []
    prev_t = None
    for k, t in enumerate(fracs):
        if k > 0:
            rho = math.sqrt(prev_t / t)
            sd = math.sqrt(1 - rho * rho)
            new = [0.0] * len(grid)
            for i, z in enumerate(grid):
                # E over surviving Z_{k-1}: kernel N(rho*x, sd^2)
                s = 0.0
                for j, x in enumerate(grid):
                    if dens[j] == 0.0:
                        continue
                    s += dens[j] * nd.pdf((z - rho * x) / sd) / sd
                new[i] = s * step
            dens = new
        increment = spent[k] - (spent[k - 1] if k else 0.0)
        # solve tail mass = increment by bisection on boundary
        def tail(b):
            return sum(d * step for z, d in zip(grid, dens)
                       if abs(z) >= b)
        blo, bhi = 0.0, 8.0
        for _ in range(60):
            mid = (blo + bhi) / 2
            if tail(mid) > increment:
                blo = mid
            else:
                bhi = mid
        bound = (blo + bhi) / 2
        bounds.append(round(bound, 4))
        dens = [d if abs(z) < bound else 0.0 for z, d in zip(grid, dens)]
        prev_t = t
    return {"family_alpha": alpha, "spending": "Lan-DeMets O'Brien-Fleming",
            "look_issue_days": list(look_days),
            "information_fractions": [round(t, 4) for t in fracs],
            "cumulative_alpha_spent": [round(s, 6) for s in spent],
            "critical_z": bounds,
            "futility_conditional_power_below":
                FUTILITY_CONDITIONAL_POWER,
            "challenger_cap_families_per_quarter":
                CHALLENGER_CAP_PER_QUARTER}


def conditional_power(z_observed, info_fraction, drift_final,
                      critical_z_final):
    """P(|Z_final| > c | Z_t = z, final drift = drift_final)."""
    t = info_fraction
    mean = math.sqrt(t) * z_observed + (1 - t) * drift_final
    sd = math.sqrt(max(1e-12, 1 - t))
    nd = NormalDist()
    return (1 - nd.cdf((critical_z_final - mean) / sd)
            + nd.cdf((-critical_z_final - mean) / sd))


def promotion_gate(registry_entry, look_index, z_statistic,
                   point_estimate, delta_min, guardrails_ok=True,
                   regime_ok=True, scheduled=True):
    """Clause 14 promotion decision. An off-schedule look spends as
    the next scheduled look."""
    bounds = alpha_boundaries()["critical_z"]
    idx = look_index if scheduled else min(look_index + 1, len(bounds) - 1)
    crossed = abs(z_statistic) >= bounds[idx]
    futile = False
    if idx < len(bounds) - 1:
        cp = conditional_power(
            z_statistic, ALPHA_LOOK_DAYS[idx] / ALPHA_LOOK_DAYS[-1],
            drift_final=abs(point_estimate) / delta_min * bounds[-1]
            if delta_min else 0.0,
            critical_z_final=bounds[-1])
        futile = cp < FUTILITY_CONDITIONAL_POWER
    promote = bool(crossed and abs(point_estimate) > delta_min
                   and guardrails_ok and regime_ok and not futile)
    return {"promote": promote, "look_index_spent": idx,
            "critical_z": bounds[idx], "crossed": crossed,
            "futile_stop": futile,
            "registry_version": (registry_entry or {}).get("version")}


# ---------------- archive loading / indices ----------------

def load_days(root):
    days = []
    for path in sorted(glob.glob(os.path.join(root, "data", "archive",
                                              "20*.json"))):
        with open(path, encoding="utf-8") as f:
            days.append(json.load(f))
    return days


def load_climatology(root):
    path = os.path.join(root, "data", "climatology",
                        "mop-hindcast-medians.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    return {label: p["median_by_doy_m"] for label, p in doc["points"].items()}


def buoy_index(days):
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
    return {stn: (sorted(m), m) for stn, m in raw.items()}


def spec_index(days):
    """station -> (times, {time: (direction_deg, swell_period_s)}).
    Archived .spec rows are [time, WVHT, SwH, SwP, WWH, SwD]:
    swell period is index 3 (v3 clause 6 defect correction)."""
    raw = {}
    for d in days:
        nd = d.get("ndbc") or {}
        if nd.get("status") != "ok":
            continue
        for stn, sdoc in (nd.get("stations") or {}).items():
            if "error" in sdoc:
                continue
            for row in sdoc.get("spec_rows") or []:
                # row[1]=WVHT m, row[2]=SwH m, row[3]=SwP s,
                # row[4]=WWH m, row[5]=SwD compass
                swp = row[3] if len(row) > 3 else None
                swd = row[5] if len(row) > 5 else None
                raw.setdefault(stn, {})[parse_z(row[0])] = (
                    COMPASS.get(swd), swp)
    return {stn: (sorted(m), m) for stn, m in raw.items()}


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


def _truth_end(idx, stations=None):
    ends = [times[-1] for stn, (times, _m) in idx.items()
            if times and (stations is None or stn in stations)]
    return max(ends) if ends else None


def _meta(expected, bin_end, truth_end):
    return {"expected": expected, "bin_end": bin_end,
            "truth_end": truth_end}


# ---------------- Rule 1 ----------------

def rule1_openmeteo(days, idx, sidx, clim):
    rows = {}       # station -> bin -> {issue_day: [row]}
    expected = {}   # station -> bin -> {issue_day: {series: count}}
    bin_ends = {}   # bin -> {issue_day: datetime}
    diag = {}       # station -> bin -> [(fc,obs,dir,period,day,target,series)]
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
                series, q = mh["wave_height"], "wave_height"
            else:
                sw = mh.get("swell_wave_height") or []
                ww = mh.get("wind_wave_height") or []
                if len(sw) != len(times) or len(ww) != len(times):
                    continue
                series = [None if (a is None or b is None)
                          else math.hypot(a, b) for a, b in zip(sw, ww)]
                q = "partition_sum_diagnostic"
            if q != "wave_height":
                quantity = q
            sig = (stn, tuple(None if v is None else round(v, 4)
                              for v in series))
            if sig in seen_series:
                continue
            seen_series.add(sig)
            series_id = f"{stn}:{hashlib.sha256(repr(sig).encode()).hexdigest()[:12]}"
            label = SPOT_TO_LABEL.get(name)
            pv = obs_at_or_before(idx, stn, captured)
            persist_ft = pv * M2FT if pv is not None else None
            for i, t in enumerate(times):
                v = series[i]
                if v is None:
                    continue
                local = datetime.strptime(t, "%Y-%m-%dT%H:%M").replace(tzinfo=PT)
                when = local.astimezone(timezone.utc)
                b = lead_bin((when - captured).total_seconds() / 3600)
                if b is None:
                    continue
                hi = int(b.split("-")[1])
                bin_ends.setdefault(b, {})[day_key] = captured + timedelta(hours=hi)
                exp = expected.setdefault(stn, {}).setdefault(b, {}) \
                    .setdefault(day_key, {})
                exp[series_id] = exp.get(series_id, 0) + 1
                obs = nearest_obs(idx, stn, when)
                if obs is None:
                    continue
                clim_ft = None
                if label and clim.get(label):
                    med = clim[label][min(local.timetuple().tm_yday, 365) - 1]
                    if med is not None:
                        clim_ft = med * M2FT
                row = (v * M2FT, obs * M2FT, persist_ft, clim_ft,
                       when.strftime("%Y-%m-%dT%H:%MZ"), series_id)
                rows.setdefault(stn, {}).setdefault(b, {}) \
                    .setdefault(day_key, []).append(row)
                dd, pp = nearest_spec(sidx, stn, when)
                diag.setdefault(stn, {}).setdefault(b, []).append(
                    (row[0], row[1], dd, pp, day_key, row[4], series_id))
    out = {"quantity": quantity, "units": "feet",
           "note": "Truth is deep offshore water; absolute error includes "
                   "representativeness error. Rankings on the same truth "
                   "are the primary use. Climatology skill against "
                   "offshore truth retired in v3 (clause 10).",
           "per_buoy": {}, "pooled": {}}
    exclusions = {}
    pooled, pooled_exp = {}, {}
    for stn, bins in rows.items():
        out["per_buoy"][stn] = {}
        for b, r in sorted(bins.items()):
            meta = _meta(expected.get(stn, {}).get(b, {}),
                         bin_ends.get(b, {}), _truth_end(idx, {stn}))
            cells, excl = score_rows(r, meta, include_climatology=False)
            out["per_buoy"][stn][b] = cells
            if excl:
                exclusions[f"rule1:{stn}:{b}"] = excl
            tgt = pooled.setdefault(b, {})
            for dk, rs in r.items():
                tgt.setdefault(dk, []).extend(rs)
            pexp = pooled_exp.setdefault(b, {})
            for dk, series_counts in expected.get(stn, {}).get(b, {}).items():
                pexp.setdefault(dk, {}).update(series_counts)
    for b, r in sorted(pooled.items()):
        meta = _meta(pooled_exp.get(b, {}), bin_ends.get(b, {}),
                     _truth_end(idx))
        cells, excl = score_rows(r, meta, include_climatology=False)
        out["pooled"][b] = cells
        if excl:
            exclusions[f"rule1:pooled:{b}"] = excl
    # Diagnostics within lead bin (clause 6), frozen terciles (clause 7)
    def sector(deg):
        if deg is None:
            return "unknown"
        for nm, lo, hi in (("S", 170, 220), ("SW", 220, 250),
                           ("W", 250, 285), ("NW", 285, 320)):
            if lo <= deg < hi:
                return nm
        return "other"

    def pband(p):
        if p is None:
            return "unknown"
        return "under 8 s" if p < 8 else "8-12 s" if p <= 12 else "over 12 s"

    def tercile(stn, obs_ft):
        t1, t2 = TERCILES_M[stn]
        obs_m = obs_ft / M2FT
        return "low" if obs_m <= t1 else "mid" if obs_m <= t2 else "high"

    diagnostics = {}
    for key_name, key_fn in (
            ("by_direction_sector", lambda stn, p: sector(p[2])),
            ("by_observed_tercile", lambda stn, p: tercile(stn, p[1])),
            ("by_period_band", lambda stn, p: pband(p[3]))):
        by_bin = {}
        all_bins = sorted({b for stn in diag for b in diag[stn]})
        for b in all_bins:
            groups, group_exp = {}, {}
            for stn in diag:
                for p in diag[stn].get(b, []):
                    g = key_fn(stn, p)
                    row = (p[0], p[1], None, None, p[5], p[6])
                    groups.setdefault(g, {}).setdefault(p[4], []).append(row)
                for dk, sc in expected.get(stn, {}).get(b, {}).items():
                    group_exp.setdefault(dk, {}).update(sc)
            by_bin[b] = {}
            for g, r in sorted(groups.items()):
                # completeness is judged on the parent bin's series
                meta = _meta(group_exp, bin_ends.get(b, {}),
                             _truth_end(idx))
                filtered, _excl = _complete_filter(r, meta)
                by_bin[b][g] = cell(filtered)
        diagnostics[key_name] = by_bin
    out["diagnostics"] = diagnostics
    out["tercile_thresholds_m"] = {k: list(v) for k, v in TERCILES_M.items()}
    return out, skipped, exclusions


# ---------------- Rule 2 ----------------

def _driver_of(cd):
    for a in cd.get("forecast_attrs") or []:
        if a.startswith("MOP_initialization_file="):
            return a.split("=", 1)[1]
    return None


def rule2_cdip(days, clim):
    nowcast = {}
    for d in days:
        cd = d.get("cdip_mop") or {}
        if cd.get("status") != "ok":
            continue
        for label, pdoc in (cd.get("points") or {}).items():
            for row in pdoc.get("nowcast") or []:
                if row[1] is not None:
                    nowcast[(label, row[0])] = row[1]
    truth_end = max((parse_z(ts) for _l, ts in nowcast), default=None)
    rows, expected, bin_ends = {}, {}, {}
    driver_rows, driver_expected = {}, {}
    drivers_seen = {}
    awaiting = 0
    for d in days:
        cd = d.get("cdip_mop") or {}
        if cd.get("status") != "ok" or not cd.get("forecast_issued"):
            continue
        issued = parse_iso(cd["forecast_issued"])
        day_key = issued.astimezone(PT).date().isoformat()
        drv = _driver_of(cd)
        drivers_seen[day_key] = drv
        for label, pdoc in (cd.get("points") or {}).items():
            nc = sorted((parse_z(r[0]), r[1])
                        for r in pdoc.get("nowcast") or [] if r[1] is not None)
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
                hi = int(b.split("-")[1])
                bin_ends.setdefault(b, {})[day_key] = issued + timedelta(hours=hi)
                exp = expected.setdefault(b, {}).setdefault(day_key, {})
                exp[label] = exp.get(label, 0) + 1
                if drv:
                    dexp = driver_expected.setdefault(drv, {}).setdefault(b, {}) \
                        .setdefault(day_key, {})
                    dexp[label] = dexp.get(label, 0) + 1
                obs = nowcast.get((label, ts))
                if obs is None:
                    awaiting += 1
                    continue
                clim_v = None
                if clim.get(label):
                    clim_v = clim[label][min(
                        when.astimezone(PT).timetuple().tm_yday, 365) - 1]
                r = (hs, obs, persist, clim_v, ts, label)
                rows.setdefault(b, {}).setdefault(day_key, []).append(r)
                if drv:
                    driver_rows.setdefault(drv, {}).setdefault(b, {}) \
                        .setdefault(day_key, []).append(r)
    out, exclusions = {}, {}
    for b, r in sorted(rows.items()):
        cells, excl = score_rows(
            r, _meta(expected.get(b, {}), bin_ends.get(b, {}), truth_end),
            include_climatology=True)
        out[b] = cells
        if excl:
            exclusions[f"rule2:{b}"] = excl
    by_driver = {}
    for drv, bins in sorted(driver_rows.items()):
        by_driver[drv] = {}
        for b, r in sorted(bins.items()):
            cells, excl = score_rows(
                r, _meta(driver_expected.get(drv, {}).get(b, {}),
                         bin_ends.get(b, {}), truth_end),
                include_climatology=True)
            by_driver[drv][b] = cells
            if excl:
                exclusions[f"rule2:driver:{drv}:{b}"] = excl
    provenance = {
        "drivers_by_issue_day": drivers_seen,
        "pre_driver_days_excluded_from_driver_cells":
            sorted(d for d, v in drivers_seen.items() if not v),
        "note": "Pooled cell keeps driver provenance; driver cells "
                "exclude pre-driver days (v3 clause 11)."}
    return out, by_driver, awaiting, provenance, exclusions


# ---------------- Rule 3 ----------------

_BOILERPLATE = (
    "ocean and bay waters are closed when",
    "ocean and bay waters are posted with warning signs",
    "ocean or bay water advisories are issued",
    "no ocean, harbor, or bay water",
    "click a closure", "click a posting", "click an advisory",
)


def parse_postings(day_doc):
    """Parsed county posting entries: [{text, posted_on, section}].
    Boilerplate sentences are stripped; entries are split on the
    (posted on ...) / (updated on ...) terminators the county uses."""
    oc = day_doc.get("ochca") or {}
    entries = []
    if oc.get("status") != "ok":
        return entries
    for section, sdoc in (oc.get("sections") or {}).items():
        text = sdoc.get("text") or ""
        # drop boilerplate: everything up to the last boilerplate
        # sentence terminator that precedes real entries
        parts = re.split(r"(?<=[.)])\s+", text)
        kept = [p for p in parts
                if not any(p.lower().startswith(b) for b in _BOILERPLATE)
                and "currently in effect" not in p.lower()]
        blob = " ".join(kept).strip()
        if not blob:
            continue
        for m in re.finditer(
                r"(.+?)\((?:posted|updated) on (\d{1,2})/(\d{1,2})/(\d{4})\)",
                blob):
            entry_text = m.group(1).strip(" .")
            if entry_text:
                entries.append({
                    "text": entry_text, "section": section,
                    "posted_on": date(int(m.group(4)), int(m.group(2)),
                                      int(m.group(3))).isoformat()})
        # any residue without a date terminator is still an entry
        residue = re.sub(r".+?\((?:posted|updated) on [^)]+\)", "", blob).strip(" .")
        if residue:
            entries.append({"text": residue, "section": section,
                            "posted_on": None})
    return entries


def match_posting(entry_text):
    """Frozen matcher: returns (break_name or None, no_break_reason)."""
    hay = _norm(entry_text)
    for key, reason in COUNTY_NO_BREAK.items():
        if key in hay:
            return None, reason
    hits = [name for name, keys in COUNTY_MATCHER.items()
            if any(_norm(k) in hay for k in keys)]
    if not hits:
        return None, "no frozen key matched"
    # longest key wins; ties broken by name for determinism
    def best_key_len(name):
        return max(len(_norm(k)) for k in COUNTY_MATCHER[name]
                   if _norm(k) in hay)
    hits.sort(key=lambda nm: (-best_key_len(nm), nm))
    return hits[0], None


def _flag_state(runoff_state, outlook_level):
    if runoff_state in ("dirty", "raining"):
        return "flagged"
    if outlook_level in ("high", "elevated"):
        return "flagged"
    if outlook_level is not None:
        return "not_flagged"
    if runoff_state in (None, "unknown"):
        return "unknown"
    return "not_flagged"


def rule3_water(days):
    # per archive date: canonical break -> {flag, stratum}
    core_rows, library_rows = {}, {}
    postings_by_date, unmatched = {}, []
    for d in days:
        date_s = d["meta"]["date"]
        entries = parse_postings(d)
        matched_breaks = {}
        for e in entries:
            name, reason = match_posting(e["text"])
            if name:
                matched_breaks.setdefault(name, []).append(e)
            else:
                unmatched.append({"date": date_s, "text": e["text"],
                                  "section": e["section"],
                                  "posted_on": e["posted_on"],
                                  "disposition": "no-break",
                                  "reason": reason})
        postings_by_date[date_s] = matched_breaks
        ours = (d.get("ours") or {}).get("doc") or {}
        core = {}
        for s in ours.get("spots") or []:
            name = CANONICAL_BREAK.get(s["name"], s["name"])
            core[name] = _flag_state((s.get("runoff") or {}).get("state"),
                                     (s.get("outlook") or {}).get("level"))
        core_rows[date_s] = core
        lib = {}
        for b in ((d.get("ours") or {}).get("library_outlooks") or {}) \
                .get("breaks") or []:
            name = CANONICAL_BREAK.get(b["name"], b["name"])
            # exact canonical name supersedes an alias row
            if name in lib and b["name"] != name:
                continue
            lib[name] = _flag_state(None, (b.get("outlook") or {}).get("level"))
        library_rows[date_s] = lib

    dates = [d["meta"]["date"] for d in days]

    def tally(rows_by_date, posting_offset_days=0):
        counts = Counter()
        per_break = {}
        for i, date_s in enumerate(dates):
            j = i + posting_offset_days
            if j >= len(dates):
                continue
            posted = postings_by_date.get(dates[j], {})
            for name, flag in rows_by_date.get(date_s, {}).items():
                is_posted = name in posted
                if flag == "unknown":
                    k = "unknown_posted" if is_posted else "unknown_not_posted"
                elif flag == "flagged":
                    k = "flagged_posted" if is_posted else "flagged_not"
                else:
                    k = "not_posted" if is_posted else "neither"
                counts[k] += 1
                per_break.setdefault(name, Counter())[k] += 1
        keys = ("flagged_posted", "flagged_not", "not_posted", "neither",
                "unknown_posted", "unknown_not_posted")
        return ({k: counts.get(k, 0) for k in keys},
                {nm: {k: c.get(k, 0) for k in keys}
                 for nm, c in sorted(per_break.items())})

    pooled_rows = {}
    for date_s in dates:
        merged = dict(core_rows.get(date_s, {}))
        merged.update(library_rows.get(date_s, {}))  # library supersedes
        pooled_rows[date_s] = merged
    core_counts, _ = tally(core_rows)
    lib_counts, _ = tally(library_rows)
    pooled_counts, per_break = tally(pooled_rows)
    next_day_counts, _ = tally(pooled_rows, posting_offset_days=1)
    # time-to-flag: for each unique matched posting (break, posted_on),
    # days from posted_on to first flagged pooled archive day on/after
    # posted_on; negative means flag preceded the posting date.
    seen_postings = {}
    for date_s in dates:
        for name, entries in postings_by_date[date_s].items():
            for e in entries:
                if e["posted_on"]:
                    seen_postings.setdefault((name, e["posted_on"]), e)
    lags, unflagged = [], 0
    for (name, posted_on) in sorted(seen_postings):
        pdate = date.fromisoformat(posted_on)
        lag = None
        for date_s in dates:
            if pooled_rows.get(date_s, {}).get(name) == "flagged":
                lag = (date.fromisoformat(date_s) - pdate).days
                break
        if lag is None:
            unflagged += 1
        else:
            lags.append(lag)
    return {
        "label": "agreement, not accuracy",
        "caveat": "County postings are a lagging, partial label. "
                  "Agreement is a sanity check, not an accuracy score. "
                  "The real water test is Rule 5.",
        "matcher": "frozen key table, scoring-rules.md v3 clause 8",
        "counts": pooled_counts,
        "strata": {"core": core_counts, "library": lib_counts},
        "next_day_posting_sensitivity": next_day_counts,
        "per_break": per_break,
        "library_outlook_days": sum(1 for v in library_rows.values() if v),
        "unmatched_postings": unmatched,
        "time_to_flag": {
            "matched_postings": len(seen_postings),
            "median_days_first_flag_minus_posted_on":
                statistics.median(lags) if lags else None,
            "postings_never_flagged_in_archive": unflagged},
    }


# ---------------- Rule 4 ----------------

def rule4_verdicts(days, idx):
    agg = {"capped": {}, "uncapped": {}}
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
            level = (s.get("outlook") or {}).get("level")
            capped = ((s.get("runoff") or {}).get("state")
                      in ("dirty", "raining")
                      or level == "high"
                      or (level == "elevated" and s["name"] in OUTLETS))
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

    out = {"capped": render(agg["capped"]),
           "uncapped": render(agg["uncapped"]),
           "cap_definition": "dirty or raining anywhere; outlook high "
                             "anywhere; outlook elevated at outlet "
                             "breaks only (v3 D14)"}
    if not agg["uncapped"]:
        out["note"] = ("No uncapped spot-days yet: the table so far "
                       "describes capped days only.")
    return out


# ---------------- Rule 6 SRF ----------------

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
    den = math.sqrt(sum((a - mx) ** 2 for a in rx)
                    * sum((b - my) ** 2 for b in ry))
    return round(num / den, 3) if den else None


_SRF_RE = re.compile(
    r"Surf Height\.*\s*([0-9]+(?:\.[0-9]+)?)"
    r"(?:\s*to\s*([0-9]+(?:\.[0-9]+)?))?\s*feet"
    r"(?:\s*,?\s*(?:with\s+)?sets to\s*([0-9]+(?:\.[0-9]+)?)\s*feet)?")


def parse_srf_claim(body):
    m = _SRF_RE.search(body or "")
    if not m:
        return None
    lo = float(m.group(1))
    hi = float(m.group(2)) if m.group(2) else lo
    sets = float(m.group(3)) if m.group(3) else None
    return lo, hi, sets


def rule6_srf(days, idx):
    nowcast = {}
    for d in days:
        cd = d.get("cdip_mop") or {}
        if cd.get("status") != "ok":
            continue
        for label, pdoc in (cd.get("points") or {}).items():
            for row in pdoc.get("nowcast") or []:
                if row[1] is not None:
                    nowcast[(label, row[0])] = row[1]
    truth_end = max([_truth_end(idx) or datetime.min.replace(
        tzinfo=timezone.utc)]
        + [parse_z(ts) for _l, ts in nowcast])

    def zone_truth_t3(day):
        means = []
        for label in MOP_POINTS:
            vals = []
            for h in range(7, 18):
                t = datetime.combine(day, dtime(h), tzinfo=PT) \
                    .astimezone(timezone.utc)
                v = nowcast.get((label, t.strftime("%Y-%m-%dT%H:%MZ")))
                if v is not None:
                    vals.append(v)
            if len(vals) >= 6:
                means.append(sum(vals) / len(vals))
        if len(means) < 3:
            return None
        return {"median_m": round(statistics.median(means), 3),
                "min_m": round(min(means), 3),
                "max_m": round(max(means), 3)}

    def zone_truth_t1(day):
        means = []
        for stn in ("46222", "46224"):
            if stn not in idx:
                return None
            times, m = idx[stn]
            vals = [m[t] for t in times
                    if t.astimezone(PT).date() == day
                    and 7 <= t.astimezone(PT).hour < 18]
            if len(vals) < 6:
                return None
            means.append(sum(vals) / len(vals))
        return round(sum(means) / len(means), 3)  # mean of buoy means

    rows_by_period = {1: [], 2: []}
    excluded = Counter()
    later_periods_recorded = 0
    for d in days:
        srf = d.get("nws_srf") or {}
        if srf.get("status") != "ok" or not srf.get("issued"):
            continue
        issued = parse_iso(srf["issued"])
        issued_local = issued.astimezone(PT)
        text = srf.get("section_text") or ""
        blocks = re.split(r"\n\.([A-Z]+)\.\.\.", "\n" + text)
        for i in range(1, len(blocks) - 1, 2):
            period = (i - 1) // 2 + 1
            claim = parse_srf_claim(blocks[i + 1])
            if claim is None:
                continue
            if period > 2:
                later_periods_recorded += 1
                continue
            target = issued_local.date() + timedelta(days=period - 1)
            if issued_local >= datetime.combine(target, dtime(7), tzinfo=PT):
                excluded["daylight_window_begun_before_issue"] += 1
                continue
            window_end = datetime.combine(target, dtime(18), tzinfo=PT) \
                .astimezone(timezone.utc)
            if truth_end <= window_end:
                excluded["daylight_window_not_elapsed_or_truth_short"] += 1
                continue
            lo, hi, sets = claim
            rows_by_period[period].append({
                "issue_day": issued_local.date().isoformat(),
                "target_date": target.isoformat(),
                "claim_ft": {"low": lo, "high": hi, "sets": sets,
                             "mid": (lo + hi) / 2},
                "truth_T3_model": zone_truth_t3(target),
                "truth_T1_m": zone_truth_t1(target)})

    cells = {}
    for period, rows in rows_by_period.items():
        scored = [r for r in rows
                  if r["truth_T3_model"] or r["truth_T1_m"] is not None]
        issue_days = {r["issue_day"] for r in scored}
        published = len(issue_days) >= MIN_DAYS
        cell_out = {
            "n_claims": len(rows),
            "n_issue_days": len({r["issue_day"] for r in rows}),
            "n_target_days": len({r["target_date"] for r in rows}),
            "n_days_with_truth": len(issue_days),
            "published": published,
            "labels": ["human forecast (NWS)",
                       "units differ: surf height vs significant height"],
            "ratio_vs_T3": None, "ratio_vs_T1": None,
            "spearman_vs_T3": None, "spearman_vs_T1": None,
            "change_skill_T3": None,
            # per-day rows suppressed until publishable (D1)
            "per_day": rows if published else []}
        if published:
            def ratio_block(get_t):
                vals = [r["claim_ft"]["mid"] / (get_t(r) * M2FT)
                        for r in scored if get_t(r)]
                if len(vals) < 3:
                    return None
                q = statistics.quantiles(sorted(vals), n=4,
                                         method="inclusive")
                return {"n_days": len(vals),
                        "median": round(statistics.median(vals), 3),
                        "iqr": [round(q[0], 3), round(q[2], 3)]}
            cell_out["ratio_vs_T3"] = ratio_block(
                lambda r: (r["truth_T3_model"] or {}).get("median_m"))
            cell_out["ratio_vs_T1"] = ratio_block(lambda r: r["truth_T1_m"])
            for key, get_t in (
                    ("T3", lambda r: (r["truth_T3_model"] or {}).get("median_m")),
                    ("T1", lambda r: r["truth_T1_m"])):
                xs = [r["claim_ft"]["mid"] for r in scored if get_t(r)]
                ys = [get_t(r) * M2FT for r in scored if get_t(r)]
                cell_out[f"spearman_vs_{key}"] = _spearman(xs, ys)
            by_target = {}
            for r in scored:
                by_target.setdefault(r["target_date"], r)
            pairs = []
            for ds, r in by_target.items():
                prev = (date.fromisoformat(ds) - timedelta(days=1)).isoformat()
                if prev not in by_target:
                    continue
                p = by_target[prev]
                if not (p["truth_T3_model"] and r["truth_T3_model"]):
                    continue
                dfc = r["claim_ft"]["mid"] - p["claim_ft"]["mid"]
                fc_cls = "up" if dfc > 0.5 else "down" if dfc < -0.5 else "flat"
                pt = p["truth_T3_model"]["median_m"]
                ct = r["truth_T3_model"]["median_m"]
                rel = (ct - pt) / pt if pt else 0
                tr_cls = "up" if rel > 0.10 else "down" if rel < -0.10 else "flat"
                pairs.append((fc_cls, tr_cls))
            if pairs:
                match = sum(1 for a, b in pairs if a == b) / len(pairs)
                base = Counter(b for _a, b in pairs).most_common(1)[0][1] \
                    / len(pairs)
                cell_out["change_skill_T3"] = {
                    "n_pairs": len(pairs), "match_share": round(match, 3),
                    "climatological_base_rate": round(base, 3)}
        else:
            cell_out["note"] = (f"Counts only until {MIN_DAYS} issue days "
                                "with truth are archived (Rule 6 minimum).")
        cells[f"period_{period}"] = cell_out
    return {"cells": cells,
            "excluded": dict(excluded),
            "later_periods_recorded_not_scored": later_periods_recorded}


# ---------------- Rule 6 Hs sources ----------------

def _series_hash(series):
    return hashlib.sha256(repr(
        tuple(None if v is None else round(v, 4) for v in series)
    ).encode()).hexdigest()[:16]


def rule6_hs(days, idx, clim):
    # identity / null integrity pass (clause 11)
    daily_status = {}   # source_id -> {date: nonnull_spots}
    identity = []       # (date, spot, best_hash, mfwam_hash)
    labels = {}
    for d in days:
        om = d.get("openmeteo") or {}
        if om.get("status") != "ok":
            continue
        date_s = d["meta"]["date"]
        best_spots = om.get("spots") or {}
        daily_status.setdefault("best_match", {})[date_s] = sum(
            1 for s in best_spots.values()
            if any(v is not None for v in
                   (s.get("marine_hourly") or {}).get("wave_height") or []))
        for mid, per_spot in (om.get("models") or {}).items():
            if "error" in per_spot:
                continue
            labels[mid] = (om.get("model_labels") or {}).get(mid, mid)
            daily_status.setdefault(mid, {})[date_s] = sum(
                1 for s in per_spot.values()
                if any(v is not None for v in
                       (s.get("hourly") or {}).get("wave_height") or []))
        mf = (om.get("models") or {}).get("meteofrance_wave") or {}
        for name, sdoc in best_spots.items():
            best = (sdoc.get("marine_hourly") or {}).get("wave_height")
            other = ((mf.get(name) or {}).get("hourly") or {}).get("wave_height")
            if best is not None and other is not None:
                identity.append((date_s, name, _series_hash(best),
                                 _series_hash(other)))
    best_is_mfwam = bool(identity) and all(a == b for _d, _n, a, b in identity)
    # Collector v6 archives a per-day best-match identity label.
    # If any labeled day resolves to a different model, the merge
    # no longer holds for the whole archive: do not merge.
    for d in days:
        om = d.get("openmeteo") or {}
        ident = om.get("best_match_identity") or {}
        if (ident.get("status") == "resolved"
                and ident.get("resolved_to") != "meteofrance_wave"):
            best_is_mfwam = False

    def eligibility(source_id):
        status = daily_status.get(source_id, {})
        if not status:
            return "not_archived"
        dates = sorted(status)
        ever_null = any(status[d] == 0 for d in dates)
        if all(status[d] == 0 for d in dates):
            return "all_null"
        if ever_null:
            run = 0
            for d in reversed(dates):
                if status[d] >= 4:
                    run += 1
                else:
                    break
            if run < ALL_NULL_RETURN_DAYS:
                return "returning_all_null_gate"
        return "eligible"

    # Default labels so a source not yet present in the archive is
    # still named correctly. ecmwf_wam01 is the historical
    # (pre-v6, all-null) id; collector v6 archives ecmwf_wam025
    # height-only and GFS Wave as ncep_gfswave025 from its first
    # day forward. Historical days keep as-issued labels.
    default_labels = {
        "ecmwf_wam01": "ECMWF WAM 9 km (pre-v6 id, all-null)",
        "ecmwf_wam025": "ECMWF WAM 0.25 deg (height only)",
        "ncep_gfswave025": "GFS Wave 0.25 deg",
        "nwps_46224": "NWPS point spectra 46224",
    }
    source_status = []
    for sid in sorted(set(daily_status) | set(default_labels)):
        source_status.append({
            "source_id": sid,
            "label": labels.get(sid, default_labels.get(sid, sid)),
            "status": eligibility(sid),
            "archive_days_present": len(daily_status.get(sid, {}))})
    if best_is_mfwam:
        source_status.append({
            "source_id": "meteofrance_wave_alias",
            "label": "MFWAM (Meteo-France)",
            "status": "identical_series_merged_into_best_match",
            "archive_days_present": len(daily_status.get(
                "meteofrance_wave", {}))})

    out = {}            # source -> tier -> bin -> {day:[rows]}
    expected = {}       # source -> tier -> bin -> {day:{series:n}}
    bin_ends = {}       # source -> tier -> bin -> {day:dt}
    paired = {}         # source -> bin -> {day:[(target,fc,obs)]} T1 only

    def add_rows(source, tier, stn, label, day_key, rows_iter, issue,
                 series_id):
        slot = out.setdefault(source, {}).setdefault(tier, {})
        exp_slot = expected.setdefault(source, {}).setdefault(tier, {})
        end_slot = bin_ends.setdefault(source, {}).setdefault(tier, {})
        for when, fc_m in rows_iter:
            b = lead_bin((when - issue).total_seconds() / 3600)
            if b is None or fc_m is None:
                continue
            hi = int(b.split("-")[1])
            end_slot.setdefault(b, {})[day_key] = issue + timedelta(hours=hi)
            exp = exp_slot.setdefault(b, {}).setdefault(day_key, {})
            exp[series_id] = exp.get(series_id, 0) + 1
            obs = nearest_obs(idx, stn, when)
            if obs is None:
                continue
            pv = obs_at_or_before(idx, stn, issue)
            clim_v = None
            if label and clim.get(label):
                clim_v = clim[label][min(
                    when.astimezone(PT).timetuple().tm_yday, 365) - 1]
            ts = when.strftime("%Y-%m-%dT%H:%MZ")
            slot.setdefault(b, {}).setdefault(day_key, []).append(
                (fc_m, obs, pv, clim_v, ts, series_id))
            if tier == "T1":
                paired.setdefault(source, {}).setdefault(b, {}) \
                    .setdefault(day_key, []).append((ts, fc_m, obs))

    best_label = ("Open-Meteo best match (resolved to MFWAM "
                  "(Meteo-France); model output)" if best_is_mfwam
                  else "Open-Meteo best match (model output)")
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
                sig = (stn, _series_hash(series))
                if sig in seen:
                    continue
                seen.add(sig)
                rows_iter = []
                for t, v in zip(mh.get("time") or [], series):
                    local = datetime.strptime(t, "%Y-%m-%dT%H:%M") \
                        .replace(tzinfo=PT)
                    rows_iter.append((local.astimezone(timezone.utc), v))
                add_rows(best_label, "T1", stn, SPOT_TO_LABEL.get(name),
                         day_key, rows_iter, captured,
                         f"{stn}:{sig[1]}")
            for mid, per_spot in (om.get("models") or {}).items():
                if "error" in per_spot:
                    continue
                if mid == "meteofrance_wave" and best_is_mfwam:
                    continue  # identical series: one source (clause 11)
                if eligibility(mid) != "eligible":
                    continue  # all-null / returning: no ranked cell
                label_name = labels.get(
                    mid, default_labels.get(mid, mid))
                seen = set()
                for name, sdoc in per_spot.items():
                    stn = station_for.get(name)
                    mh = sdoc.get("hourly") or {}
                    series = mh.get("wave_height")
                    if not stn or not series:
                        continue
                    sig = (stn, _series_hash(series))
                    if sig in seen:
                        continue
                    seen.add(sig)
                    rows_iter = []
                    for t, v in zip(mh.get("time") or [], series):
                        local = datetime.strptime(t, "%Y-%m-%dT%H:%M") \
                            .replace(tzinfo=PT)
                        rows_iter.append((local.astimezone(timezone.utc), v))
                    add_rows(f"Open-Meteo {label_name} (model output)",
                             "T1", stn, SPOT_TO_LABEL.get(name), day_key,
                             rows_iter, captured, f"{stn}:{sig[1]}")
        cd = d.get("cdip_mop") or {}
        if cd.get("status") == "ok" and cd.get("forecast_issued"):
            issued = parse_iso(cd["forecast_issued"])
            issue_day = issued.astimezone(PT).date().isoformat()
            for label, pdoc in (cd.get("points") or {}).items():
                rows_iter = [(parse_z(r[0]), r[1])
                             for r in pdoc.get("forecast") or []]
                add_rows("CDIP MOP forecast (model output)", "T1",
                         LABEL_STATION[label], label, issue_day,
                         rows_iter, issued, label)
                if label == "OC043":
                    add_rows("CDIP MOP forecast (model output)", "T2",
                             "46285", label, issue_day, rows_iter,
                             issued, label)
    result, exclusions = {}, {}
    for src, tiers in out.items():
        result[src] = {}
        for tier, bins in tiers.items():
            result[src][tier] = {}
            for b, r in sorted(bins.items()):
                meta = _meta(expected[src][tier].get(b, {}),
                             bin_ends[src][tier].get(b, {}),
                             _truth_end(idx))
                # climatology only where truth is at the MOP point
                cells, excl = score_rows(
                    r, meta, include_climatology=(tier == "T2"))
                result[src][tier][b] = cells
                if excl:
                    exclusions[f"rule6:{src}:{tier}:{b}"] = excl
    rankings = {"T1": paired_rankings(paired)}
    return result, rankings, source_status, exclusions


# ---------------- Rule 7 ----------------

def _sun_hours(day, lat=33.62, lon=-117.93):
    """NOAA solar approximation, ported from docs/surf.js sunTimes.
    Returns (sunrise_hour, sunset_hour) local fractional hours."""
    doy = day.timetuple().tm_yday
    lng_hour = lon / 15

    def calc(is_rise):
        t = doy + (((6 if is_rise else 18) - lng_hour) / 24)
        m = (0.9856 * t) - 3.289
        rad = math.pi / 180
        lng = m + 1.916 * math.sin(m * rad) + 0.020 * math.sin(2 * m * rad) + 282.634
        lng %= 360
        ra = math.atan(0.91764 * math.tan(lng * rad)) / rad % 360
        ra += math.floor(lng / 90) * 90 - math.floor(ra / 90) * 90
        ra /= 15
        sin_dec = 0.39782 * math.sin(lng * rad)
        cos_h = ((math.cos(90.833 * rad) - sin_dec * math.sin(lat * rad))
                 / (math.cos(math.asin(sin_dec)) * math.cos(lat * rad)))
        if cos_h > 1 or cos_h < -1:
            return None
        h = math.acos(cos_h) / rad
        if is_rise:
            h = 360 - h
        h /= 15
        local_t = h + ra - 0.06571 * t - 6.622
        # UTC hour -> Pacific (standard-time offset; DST shifts both
        # events equally and hour-granularity matching tolerates it
        # only approximately, so use the zone offset for the date)
        noon = datetime.combine(day, dtime(12), tzinfo=PT)
        offset_h = noon.utcoffset().total_seconds() / 3600
        return (local_t - lng_hour + offset_h) % 24

    return calc(True), calc(False)


def _flagged_devices(records):
    """Check-in weighting rules (2026-12-04): zero-variance and
    off-instrument device flags. Flags never leave this function."""
    by_device = {}
    for r in records:
        by_device.setdefault(r.get("device"), []).append(r)
    flagged = set()
    for device, recs in by_device.items():
        if device is None or len(recs) < 5:
            continue
        dates = {r.get("date") for r in recs}
        if len(recs) >= 8 and len(dates) >= 4:
            ratings = {r.get("rating") for r in recs}
            sizes = [r["size_band"] for r in recs
                     if r.get("size_band") is not None]
            waters = {tuple(sorted(r["water"])) if r.get("water") else None
                      for r in recs}
            if (len(ratings) == 1 and len(sizes) >= 3
                    and len(set(sizes)) == 1 and len(waters) == 1):
                flagged.add(device)
                continue
        graded = []
        for r in recs:
            if r.get("size_band") is None or not r.get("instruments"):
                continue
            ft = r["instruments"].get("mop_ft")
            if ft is None:
                ft = r["instruments"].get("buoy_ft")
            if ft is None:
                continue
            band = next(i for i, (lo, hi) in enumerate(BANDS_FT)
                        if lo <= ft < hi)
            graded.append(abs(band - r["size_band"]) >= 2)
        if len(graded) >= 5 and sum(graded) / len(graded) >= 0.6:
            flagged.add(device)
    return flagged


def rule7_face(root):
    """Rule 7 from the hash-committed private archive. Sub-floor:
    'not enough reports yet' with no count anywhere (clauses 1, 13)."""
    base = {"label": "model estimate of face height (CDIP MOP model "
                     "input, uncalibrated)",
            "truth_label": "vs reported size (check-ins)",
            "archive": "scored from hash-committed private archive; "
                       "metrics at cluster level",
            "genesis": "2026-12-17", "published": False}
    private_dir = os.environ.get(
        "SOCAL_FACE_ARCHIVE_DIR",
        os.path.expanduser("~/workspace/socal-coast-private/face-archive"))
    commitments = os.path.join(root, "data", "face-archive",
                               "commitments.jsonl")
    # verify chain + digests without importing live code paths that
    # could change under the scorer
    verified = False
    if os.path.exists(commitments) and os.path.isdir(private_dir):
        try:
            prev = None
            verified = True
            with open(commitments, "rb") as f:
                lines = [ln for ln in f.read().split(b"\n") if ln.strip()]
            for ln in lines:
                row = json.loads(ln)
                if row.get("prev_commitment_sha256") != prev:
                    verified = False
                    break
                path = os.path.join(private_dir, f"{row['date']}.jsonl")
                if not os.path.exists(path):
                    verified = False
                    break
                with open(path, "rb") as pf:
                    if hashlib.sha256(pf.read()).hexdigest() != \
                            row.get("archive_sha256"):
                        verified = False
                        break
                prev = hashlib.sha256(ln).hexdigest()
        except Exception:
            verified = False
    base["archive_verified"] = verified
    checkin_path = os.path.join(root, "data", "checkins", "checkins.jsonl")
    records = []
    if os.path.exists(checkin_path):
        with open(checkin_path, encoding="utf-8") as f:
            for ln in f:
                if ln.strip():
                    try:
                        records.append(json.loads(ln))
                    except json.JSONDecodeError:
                        pass
    if not verified or not records:
        base["status"] = "not enough reports yet"
        return base
    # load forecast rows keyed (break, target date, target hour)
    forecasts = {}
    for fn in sorted(os.listdir(private_dir)):
        if not fn.endswith(".jsonl"):
            continue
        with open(os.path.join(private_dir, fn), encoding="utf-8") as f:
            header = json.loads(f.readline())
            if header.get("status") == "hole":
                continue
            for ln in f:
                if not ln.strip():
                    continue
                r = json.loads(ln)
                if r.get("status") != "ok":
                    continue
                key = (r["break"], r["target_date_local"],
                       r["target_hour_local"])
                forecasts.setdefault(key, []).append((header, r))
    flagged = _flagged_devices(records)
    # one record per break/day/device, latest save wins
    dedup = {}
    for r in records:
        if r.get("size_band") is None or r.get("device") in flagged:
            continue
        key = (r.get("spot"), r.get("date"), r.get("device"))
        if key not in dedup or (r.get("ts") or "") > (dedup[key].get("ts") or ""):
            dedup[key] = r
    matched = []  # dicts with source/cluster/bin/issue_day/device/...
    for r in dedup.values():
        spot, date_s, hour = r.get("spot"), r.get("date"), r.get("hour")
        if not spot or not date_s or hour is None:
            continue
        try:
            day = date.fromisoformat(date_s)
        except ValueError:
            continue
        sunrise, sunset = _sun_hours(day)
        if sunrise is None or not (sunrise <= hour < sunset):
            continue
        target = datetime.combine(day, dtime(int(hour)), tzinfo=PT)
        if r.get("ts"):
            try:
                saved = parse_iso(r["ts"])
            except ValueError:
                saved = None
            if saved and saved > target.astimezone(timezone.utc) \
                    + timedelta(hours=24):
                continue
        for header, fr in forecasts.get((spot, date_s, hour), []):
            lead = fr.get("lead_h")
            if lead is None or lead < 0 or lead > 72:
                continue
            b = lead_bin(min(lead, 71.999)) if lead < 72 else "48-72"
            if lead == 72:
                b = "48-72"
            blo, bhi = BANDS_FT[r["size_band"]]
            overlap = fr["F_lo"] < bhi and blo < fr["F_hi"]
            if overlap:
                dist = 0
                signed = 0
            else:
                spanned = [i for i, (lo, hi) in enumerate(BANDS_FT)
                           if fr["F_lo"] < hi and lo < fr["F_hi"]]
                dist = min(abs(i - r["size_band"]) for i in spanned)
                signed = dist if min(spanned) > r["size_band"] else -dist
            matched.append({
                "source": header.get("engine_version"),
                "cluster": fr.get("cluster"), "bin": b,
                "issue_day": parse_iso(header["issue_time_utc"])
                .astimezone(PT).date().isoformat(),
                "device": r.get("device"), "date": date_s,
                "spot": spot, "band": r["size_band"],
                "mid": (fr["F_lo"] + fr["F_hi"]) / 2,
                "hit": overlap, "distance": dist, "signed": signed,
                "width": fr["F_hi"] - fr["F_lo"]})
    if not matched:
        base["status"] = "not enough reports yet"
        return base
    # persistence baseline: previous check-in day band at same break
    by_spot_day = {}
    for r in dedup.values():
        if r.get("size_band") is not None:
            by_spot_day.setdefault(r.get("spot"), {})[r.get("date")] = \
                r["size_band"]
    cells = {}
    groups = {}
    for m in matched:
        groups.setdefault((m["source"], m["cluster"], m["bin"]), []).append(m)
    any_published = False
    for (source, cluster, b), ms in sorted(groups.items()):
        issue_days = {m["issue_day"] for m in ms}
        devices = {m["device"] for m in ms}
        published = (len(ms) >= 30 and len(issue_days) >= 10
                     and len(devices) >= 5)
        cell_out = {"published": published}
        if not published:
            cell_out["status"] = "not enough reports yet"
        else:
            any_published = True
            cell_out.update({
                "n_records": len(ms), "n_issue_days": len(issue_days),
                "band_hit_rate": round(
                    sum(m["hit"] for m in ms) / len(ms), 3),
                "mean_band_distance": round(
                    sum(m["distance"] for m in ms) / len(ms), 3),
                "signed_mean_band_distance": round(
                    sum(m["signed"] for m in ms) / len(ms), 3),
                "spearman_midpoint_vs_band": _spearman(
                    [m["mid"] for m in ms], [m["band"] for m in ms]),
                "mean_interval_width_ft": round(
                    sum(m["width"] for m in ms) / len(ms), 3)})
            # moving-block interval for hit rate over issue days
            by_day = {}
            for m in ms:
                by_day.setdefault(m["issue_day"], []).append(m)
            day_lists = [by_day[d] for d in sorted(by_day)]
            rng = random.Random(BOOT_SEED)
            vals = []
            for _ in range(BOOT_N):
                sample = []
                for dl in _block_resample(day_lists, rng, BLOCK_LEN):
                    sample.extend(dl)
                vals.append(sum(x["hit"] for x in sample) / len(sample))
            cell_out["band_hit_rate_ci95"] = _ci_from_values(vals)
            # baselines: constant median band, persistence band
            median_band = statistics.median([m["band"] for m in ms])
            mb_lo, mb_hi = BANDS_FT[int(median_band)]
            cell_out["constant_baseline_hit_rate"] = round(
                sum(1 for m in ms
                    if m["mid"] - m["width"] / 2 < mb_hi
                    and mb_lo < m["mid"] + m["width"] / 2) / len(ms), 3)
            pers_hits, pers_n = 0, 0
            for m in ms:
                prev_days = [d for d in by_spot_day.get(m["spot"], {})
                             if d < m["date"]]
                if not prev_days:
                    continue
                pb = by_spot_day[m["spot"]][max(prev_days)]
                plo, phi = BANDS_FT[pb]
                pers_n += 1
                if m["mid"] - m["width"] / 2 < phi and \
                        plo < m["mid"] + m["width"] / 2:
                    pers_hits += 1
            cell_out["persistence_baseline_hit_rate"] = (
                round(pers_hits / pers_n, 3) if pers_n else None)
        cells.setdefault(source, {}).setdefault(cluster, {})[b] = cell_out
    base["cells"] = cells
    base["published"] = any_published
    if not any_published:
        base["status"] = "not enough reports yet"
    return base


# ---------------- main ----------------

def fmt_cell(c):
    if not c or c.get("n", 0) == 0:
        return "no scored hours yet"
    if not c["published"]:
        return (f"n={c['n']} over {c['n_days']} issue days "
                "(counts only, below the 30-issue-day minimum)")
    return (f"n={c['n']} over {c['n_days']} issue days, MAE {c['mae']}, "
            f"bias {c['bias']:+}, RMSE {c['rmse']}")


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    days = load_days(root)
    idx = buoy_index(days)
    sidx = spec_index(days)
    clim = load_climatology(root)
    r1, om_skipped, excl1 = rule1_openmeteo(days, idx, sidx, clim)
    r2, r2_by_driver, cdip_awaiting, r2_prov, excl2 = rule2_cdip(days, clim)
    r3 = rule3_water(days)
    r4 = rule4_verdicts(days, idx)
    r6hs, rankings, source_status, excl6 = rule6_hs(days, idx, clim)
    r6srf = rule6_srf(days, idx)
    r7 = rule7_face(root)
    registry_path = os.path.join(root, "data", "candidate_registry.json")
    registry = {"candidates": []}
    if os.path.exists(registry_path):
        with open(registry_path, encoding="utf-8") as f:
            registry = json.load(f)
    dates = [d["meta"]["date"] for d in days]
    exclusions = {}
    for src in (excl1, excl2, excl6):
        exclusions.update(src)
    scores = {
        "rules_version": RULES_VERSION,
        "generated_at": datetime.now(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bootstrap": {"seed": BOOT_SEED, "resamples": BOOT_N,
                      "block_length_issue_days": BLOCK_LEN,
                      "sensitivity_block_lengths": list(BLOCK_SENSITIVITY)},
        "archive_days": dates,
        "restatement": {
            "version": "v3 (2026-12-17)",
            "no_publishable_figure_retracted": True,
            "withdrawn_v1_figure_stays_withdrawn": True,
            "exposure": "Below-minimum metric values were present in "
                        "v2 scores.json marked published:false; v3 "
                        "suppresses them (counts only). See "
                        "research/scoring-rules.md v3 restatement.",
            "climatology_available": bool(clim),
        },
        "rule1_openmeteo_vs_buoy_ft": r1,
        "rule2_cdip_model_truth_m": r2,
        "rule2_by_driver_m": r2_by_driver,
        "rule2_driver_provenance": r2_prov,
        "rule2_note": ("Model-as-truth. Non-independence: the MOP "
                       "nowcast's inputs include CDIP 092 (NDBC 46222), "
                       "the same buoy Rule 1 uses as truth."),
        "rule3_water_agreement": r3,
        "rule4_verdict_calibration": r4,
        "rule6_hs_claim_sources_m": r6hs,
        "rule6_paired_rankings": rankings,
        "rule6_source_status": source_status,
        "rule6_srf_zone": r6srf,
        "rule7_face_vs_reported_size": r7,
        "champion_challenger": {
            "alpha_spending": alpha_boundaries(),
            "delta_min": {"hs_mae_m": DELTA_MIN_HS_M,
                          "face_hit_points": DELTA_MIN_FACE_HIT_POINTS,
                          "face_interval_score_gain":
                              DELTA_MIN_FACE_INTERVAL_GAIN,
                          "rule5_brier_skill":
                              DELTA_MIN_RULE5_BRIER_SKILL},
            "registry_candidates": len(registry.get("candidates") or []),
        },
        "coverage": {
            "openmeteo_days_skipped": om_skipped,
            "cdip_forecast_hours_awaiting_nowcast": cdip_awaiting,
            "complete_bin_exclusions": exclusions,
        },
    }
    out_path = os.path.join(root, "data", "archive", "scores.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(scores, f, indent=1)

    print(f"# Scoreboard draft, {dates[0]} to {dates[-1]} "
          f"({len(dates)} archive days)")
    print(f"Rules: research/scoring-rules.md {RULES_VERSION}. "
          "Numbers computed only from the committed archive.")
    print("Counts only until a cell reaches 30 issue days; "
          "below-minimum metrics are absent, not flagged.\n")
    print("## Wave height: Open-Meteo forecast vs the buoys (feet, pooled)")
    for b, v in r1["pooled"].items():
        sk = v["skill_vs_persistence"]
        line = f"- Lead {b}h: {fmt_cell(v['model'])}"
        if sk["value"] is not None and sk["published"]:
            line += f"; skill vs persistence {sk['value']:+}"
        print(line)
    if om_skipped:
        print(f"- ({om_skipped} archive day(s) had no Open-Meteo section "
              "and contributed nothing.)")
    print("\n## Nearshore height: CDIP forecast vs CDIP nowcast "
          "(meters, model-as-truth)")
    for b, v in r2.items():
        print(f"- Lead {b}h: {fmt_cell(v['model'])}")
    print(f"- ({cdip_awaiting} forecast hours are still waiting for "
          "their nowcast day to be archived.)")
    print("- Non-independence: the nowcast's inputs include the same "
          "buoy Rule 1 uses as truth.")
    c = r3["counts"]
    print("\n## Water: our morning flag vs the county posting "
          "(agreement, not accuracy)")
    print(f"- Flagged and posted: {c['flagged_posted']}. Flagged, not "
          f"posted: {c['flagged_not']}. Not flagged, posted: "
          f"{c['not_posted']}. Neither: {c['neither']}. Unknown: "
          f"{c['unknown_posted'] + c['unknown_not_posted']}.")
    print(f"- Library-break outlooks are archived on "
          f"{r3['library_outlook_days']} day(s) so far.")
    print("\n## Verdict calibration (morning verdict vs that day's "
          "buoy, feet)")
    for state in ("capped", "uncapped"):
        for v, a in r4[state].items():
            print(f"- [{state}] {v}: {a['days']} spot-days, mean daily "
                  f"mean {a['mean_daily_mean_ft']} ft, mean daily max "
                  f"{a['mean_daily_max_ft']} ft.")
    if "note" in r4:
        print(f"- {r4['note']}")
    print("\n## Published forecasts (Rule 6)")
    for src, tiers in r6hs.items():
        for tier, bins in tiers.items():
            for b, v in bins.items():
                print(f"- {src} vs {tier}, lead {b}h: {fmt_cell(v['model'])}")
    for st in source_status:
        if st["status"] != "eligible":
            print(f"- Source {st['label']}: {st['status']}.")
    for period, cell_out in r6srf["cells"].items():
        print(f"- NWS SRF {period} (human forecast, zone level): "
              f"{cell_out['n_claims']} claims, "
              f"{cell_out['n_days_with_truth']} issue days with truth. "
              "Units differ: surf height vs significant height. "
              + (cell_out.get("note") or ""))
    print(f"\nRule 7 face vs reported size: "
          f"{r7.get('status', 'published cells present')}.")
    print("\nMachine-readable scores: data/archive/scores.json")


if __name__ == "__main__":
    main()
