"""Module 1.2: 1-D peak-valley partitioning of a MOP band spectrum.

MOP gives 20 (nowcast/hindcast) or 28 (forecast) frequency bands with
four directional moments per band, not a 2-D spectrum, so partitions
are split along frequency only.

Direction convention, VERIFIED 2026-12-06 against the files: CDIP's
band waveMeanDirection equals atan2(b1, a1) in degrees, mod 360, as a
coming-from compass direction (OC427 nowcast 2026-12-04T15Z band 4:
a1 -0.855, b1 -0.518 -> 211.2 deg; file 211.23). No rotation needed.

QC gate: the Hs reconstructed from the bands must land within 5% of the
file's waveHs, or the record is rejected (PartitionQCError).
"""
import math

QC_TOL = 0.05
VALLEY_RATIO = 0.5       # split only where E_valley < 0.5 * min(peaks)
MIN_HS_M = 0.1
MAX_REL_DEG = 85.0
PRIMARY_MIN_TP = 12.5
WIND_MAX_TP = 8.0
# ptm5-style fixed cuts, used only as the fallback (see partition()).
FIXED_CUTS_HZ = (0.08, 0.125)


class PartitionQCError(ValueError):
    pass


def hs_from_bands(E, bw, idx=None):
    idx = range(len(E)) if idx is None else idx
    m0 = sum((E[i] or 0.0) * bw[i] for i in idx)
    return 4.0 * math.sqrt(max(m0, 0.0))


def qc_check(E, bw, wave_hs, tol=QC_TOL):
    """Return (ok, reconstructed_hs, relative_error)."""
    hs = hs_from_bands(E, bw)
    if not wave_hs or wave_hs <= 0:
        return False, hs, None
    rel = abs(hs - wave_hs) / wave_hs
    return rel < tol, hs, rel


def angdiff(a, b):
    """Signed a - b in degrees, wrapped to (-180, 180]."""
    d = (a - b + 180.0) % 360.0 - 180.0
    return 180.0 if d == -180.0 else d


def _peaks(E):
    n = len(E)
    pk = []
    for i in range(n):
        left = E[i - 1] if i > 0 else -1.0
        right = E[i + 1] if i < n - 1 else -1.0
        if E[i] > 0 and E[i] >= left and E[i] > right:
            pk.append(i)
    return pk


def segments(E):
    """Split band indices at valleys deep enough to separate two peaks.
    Returns a list of index lists covering every band exactly once."""
    E = [e or 0.0 for e in E]
    n = len(E)
    pk = _peaks(E)
    if not pk:
        return [list(range(n))]
    changed = True
    while changed and len(pk) > 1:
        changed = False
        for j in range(len(pk) - 1):
            a, b = pk[j], pk[j + 1]
            v = min(E[a:b + 1])
            if not v < VALLEY_RATIO * min(E[a], E[b]):
                pk.pop(j if E[a] < E[b] else j + 1)  # merge: drop the lesser peak
                changed = True
                break
    cuts = []
    for j in range(len(pk) - 1):
        a, b = pk[j], pk[j + 1]
        v = min(range(a, b + 1), key=lambda i: E[i])
        # the valley band goes with the larger neighbouring peak
        cuts.append(v + 1 if E[a] >= E[b] else v)
    bounds = [0] + cuts + [n]
    return [list(range(bounds[k], bounds[k + 1])) for k in range(len(bounds) - 1)
            if bounds[k + 1] > bounds[k]]


def fixed_segments(freq):
    lo, hi = FIXED_CUTS_HZ
    segs = [[i for i, f in enumerate(freq) if f < lo],
            [i for i, f in enumerate(freq) if lo <= f < hi],
            [i for i, f in enumerate(freq) if f >= hi]]
    return [s for s in segs if s]


def describe(freq, bw, E, a1, b1, idx):
    w = [(E[i] or 0.0) * bw[i] for i in idx]
    m0 = sum(w)
    ipk = max(idx, key=lambda i: E[i] or 0.0)
    # Bands whose moments are fill (CDIP leaves a1/b1 empty where a band
    # carries almost no energy) are left out of the direction average.
    dv = [(a1[i], b1[i], wi) for i, wi in zip(idx, w)
          if a1[i] is not None and b1[i] is not None]
    mdir = sum(x[2] for x in dv)
    if mdir > 0:
        a1b = sum(x[0] * x[2] for x in dv) / mdir
        b1b = sum(x[1] * x[2] for x in dv) / mdir
        r = min(1.0, math.hypot(a1b, b1b))
        dp = math.degrees(math.atan2(b1b, a1b)) % 360.0
        spread = math.degrees(math.sqrt(max(0.0, 2.0 * (1.0 - r))))
    else:
        dp = spread = None
    return {"bands": [idx[0], idx[-1]], "hs_m": 4.0 * math.sqrt(max(m0, 0.0)),
            "m0": m0, "tp_s": 1.0 / freq[ipk], "fp_hz": freq[ipk],
            "dp_deg": dp, "spread_deg": spread}


def label(parts):
    """Assign roles. wind_swell: Tp < 8 s. primary_swell: the largest
    remaining partition with Tp >= 12.5 s, else the largest remaining.
    secondary_swell: the next largest. Extras: other_swell / other_sea."""
    by_e = sorted(parts, key=lambda p: -p["m0"])
    sea = [p for p in by_e if p["tp_s"] < WIND_MAX_TP]
    swell = [p for p in by_e if p["tp_s"] >= WIND_MAX_TP]
    for k, p in enumerate(sea):
        p["role"] = "wind_swell" if k == 0 else "other_sea"
    long_ = [p for p in swell if p["tp_s"] >= PRIMARY_MIN_TP]
    primary = long_[0] if long_ else (swell[0] if swell else None)
    rest = [p for p in swell if p is not primary]
    if primary:
        primary["role"] = "primary_swell"
    for k, p in enumerate(rest):
        p["role"] = "secondary_swell" if k == 0 else "other_swell"
    return by_e


def partition(freq, bw, E, a1, b1, wave_hs, shore_normal, enforce_qc=True):
    """Partition one hourly spectrum.

    Returns {"qc": {...}, "method", "partitions": [...], "dropped": [...]}.
    Partitions keep m0 so energy can be combined downstream. Dropping
    (Hs_p < 0.1 m, or more than 85 deg off the shore normal) happens
    after QC, so QC always tests the whole spectrum."""
    E = [e if e is not None else 0.0 for e in E]
    ok, hs_rec, rel = qc_check(E, bw, wave_hs)
    qc = {"ok": ok, "hs_reconstructed_m": hs_rec, "wave_hs_m": wave_hs, "rel_err": rel}
    if enforce_qc and not ok:
        raise PartitionQCError(f"reconstructed Hs {hs_rec:.3f} m vs waveHs {wave_hs} "
                               f"(rel err {rel})")
    method = "peak_valley"
    segs = segments(E)
    parts = [describe(freq, bw, E, a1, b1, s) for s in segs]
    kept, dropped = [], []
    for p in parts:
        rel_deg = None if (p["dp_deg"] is None or shore_normal is None) else \
            angdiff(p["dp_deg"], shore_normal)
        p["rel_deg"] = rel_deg
        if p["hs_m"] < MIN_HS_M:
            p["drop_reason"] = "hs_below_0.1m"
        elif rel_deg is not None and abs(rel_deg) > MAX_REL_DEG:
            p["drop_reason"] = "outside_85deg_of_shore_normal"
        (dropped if "drop_reason" in p else kept).append(p)
    if not kept and wave_hs and wave_hs >= MIN_HS_M:
        # Fallback: every peak-valley partition was individually too
        # small (energy spread across many weak peaks). Use fixed cuts.
        method = "fixed_bands"
        parts = [describe(freq, bw, E, a1, b1, s) for s in fixed_segments(freq)]
        kept, dropped = [], []
        for p in parts:
            p["rel_deg"] = None if (p["dp_deg"] is None or shore_normal is None) else \
                angdiff(p["dp_deg"], shore_normal)
            if p["hs_m"] < MIN_HS_M:
                p["drop_reason"] = "hs_below_0.1m"
            elif p["rel_deg"] is not None and abs(p["rel_deg"]) > MAX_REL_DEG:
                p["drop_reason"] = "outside_85deg_of_shore_normal"
            (dropped if "drop_reason" in p else kept).append(p)
    return {"qc": qc, "method": method, "partitions": label(kept), "dropped": dropped}
