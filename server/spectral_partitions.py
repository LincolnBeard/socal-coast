#!/usr/bin/env python3
"""Derived spectral partitions for the verification archive.

Batch A items 7 and 8 (swarm review 1 items 11 and 12, Kevin
approved 2026-12-18):

- CDIP MOP: derived partitions from the band spectrum
  (waveEnergyDensity + waveA1Value/waveB1Value first moments +
  waveModelBinInputCoverage), for the nowcast settled day, the WW3
  forecast, and the ECMWF forecast (ecmwf_fc), plus a hindcast
  backfill CLI. Band edges are archived from the product's own
  waveFrequencyBounds metadata, never recomputed.
- NWPS: derived partitions from the SWAN point spectra (spc2d) at
  the two truth buoys. Raw spectra are not archived; the raw file's
  SHA-256 is, so a derived row can be tied to the exact file it came
  from while NOMADS still holds it (about five days).

Partition method: 1-D peak-valley segmentation of E(f), the same
valley rule as server/engine/partition.py (split only where the
valley energy is under half the lesser peak), but with two archive
differences: no partition is dropped (the engine drops Hs < 0.1 m
and off-shore-normal partitions for display; an archive that drops
energy cannot quadrature-sum back to the spectrum), and every row
carries its band range and input coverage so the partial-sea
question in swarm item 5 stays answerable from the archive alone.

Derived rows are compact arrays; PARTITION_LEGEND names the columns.
No fitted parameters anywhere in this module: every number is a
deterministic function of the public spectrum it was derived from.

Hindcast backfill (standalone, never run by the daily collector):

  python3 server/spectral_partitions.py hindcast-backfill \
      --start 2025-03-01 --end 2025-03-31 --out /tmp/backfill
      [--points OC427,OC447,OC515,OC337,OC043]

Writes <out>/cdip_hindcast_partitions/<label>/<YYYY-MM>.json per
point-month. The hindcast product is hourly 2000-01-01 to
2025-03-31 (20 bands); a full backfill is 5 points x 303 months of
small derived files, fetched in month chunks so no single request
is large. Run it in bounded batches; it is not cron work.
"""

import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

UA = {"User-Agent": "socal-coast-archive/1.0 (daily verification snapshot)"}
MOP_DODS = ("https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/"
            "MOP_alongshore/")
VALLEY_RATIO = 0.5
WIND_MAX_TP = 8.0
PRIMARY_MIN_TP = 12.5

# Compact derived-partition row columns, in order. The legend is
# archived beside the rows in every section that carries them.
PARTITION_LEGEND = [
    "role",            # primary_swell / secondary_swell / wind_sea / other
    "hs_m",            # 4*sqrt(m0) over the partition's bands
    "tp_s",            # period at the partition's peak-energy band
    "dp_deg",          # energy-weighted mean direction, coming-from
    "spread_deg",      # directional spread (first-moment / 2-D resultant)
    "band_lo",         # first band index in the product band table
    "band_hi",         # last band index, inclusive
    "coverage_mean",   # energy-weighted waveModelBinInputCoverage (CDIP)
                       # or null where the product has no coverage field
]

CDIP_ROW_LEGEND = [
    "t", "wave_hs_m", "wave_tp_s", "wave_dp_deg", "wave_dm_deg",
    "flag_primary", "flag_secondary", "input_source",
    "hs_integral_m", "rel_err_vs_wave_hs", "partitions",
]
NWPS_ROW_LEGEND = ["t", "hs_integral_m", "hs_quadrature_m",
                   "partitions"]

ROLE_CODES = {"primary_swell": "primary_swell",
              "secondary_swell": "secondary_swell",
              "wind_sea": "wind_sea",
              "other_swell": "other_swell",
              "other_sea": "other_sea"}


def _clean(v):
    if v is None or isinstance(v, str):
        return None
    if v != v or v <= -999.0:  # NaN or CDIP fill (-999.99)
        return None
    return float(v)


def segments(energy):
    """Peak-valley split of band indices; covers every band once."""
    E = [e or 0.0 for e in energy]
    n = len(E)
    if n == 0:
        return []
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
            if not min(E[a:b + 1]) < VALLEY_RATIO * min(E[a], E[b]):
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


def _label(parts):
    """Role labels, engine rules: wind sea is Tp < 8 s; primary swell
    is the largest swell partition with Tp >= 12.5 s, else the
    largest swell partition. Labels only; nothing is dropped."""
    by_e = sorted(parts, key=lambda p: -p["m0"])
    sea = [p for p in by_e if p["tp_s"] < WIND_MAX_TP]
    swell = [p for p in by_e if p["tp_s"] >= WIND_MAX_TP]
    for k, p in enumerate(sea):
        p["role"] = "wind_sea" if k == 0 else "other_sea"
    long_ = [p for p in swell if p["tp_s"] >= PRIMARY_MIN_TP]
    primary = long_[0] if long_ else (swell[0] if swell else None)
    rest = [p for p in swell if p is not primary]
    if primary:
        primary["role"] = "primary_swell"
    for k, p in enumerate(rest):
        p["role"] = "secondary_swell" if k == 0 else "other_swell"
    return by_e


def _round(v, n):
    return None if v is None else round(v, n)


def _row(p):
    return [p["role"], _round(p["hs_m"], 4), _round(p["tp_s"], 2),
            _round(p["dp_deg"], 1), _round(p["spread_deg"], 1),
            p["bands"][0], p["bands"][1],
            _round(p.get("coverage_mean"), 4)]


def partition_cdip_spectrum(freq, bandwidth, energy, a1, b1,
                            coverage=None, wave_hs=None):
    """Derived partitions for one CDIP MOP band spectrum.

    Returns {hs_integral_m, hs_quadrature_m, rel_err_vs_wave_hs,
    partitions: [rows]}. Quadrature over the archived rows must
    reproduce the spectrum integral (all bands are kept); the
    integral itself is checked against the product waveHs by the
    caller (pass bar: within 2%)."""
    E = [_clean(e) or 0.0 for e in energy]
    bw = [float(b) for b in bandwidth]
    a1 = [_clean(v) for v in a1]
    b1 = [_clean(v) for v in b1]
    cov = ([_clean(v) for v in coverage] if coverage is not None
           else [None] * len(E))
    parts = []
    for idx in segments(E):
        w = [E[i] * bw[i] for i in idx]
        m0 = sum(w)
        ipk = max(idx, key=lambda i: E[i])
        dv = [(a1[i], b1[i], wi) for i, wi in zip(idx, w)
              if a1[i] is not None and b1[i] is not None]
        mdir = sum(x[2] for x in dv)
        if mdir > 0:
            a1b = sum(x[0] * x[2] for x in dv) / mdir
            b1b = sum(x[1] * x[2] for x in dv) / mdir
            r = min(1.0, math.hypot(a1b, b1b))
            # CDIP convention, verified in engine/partition.py:
            # atan2(b1, a1) is the coming-from compass direction.
            dp = math.degrees(math.atan2(b1b, a1b)) % 360.0
            spread = math.degrees(math.sqrt(max(0.0, 2.0 * (1.0 - r))))
        else:
            dp = spread = None
        cw = [(cov[i], wi) for i, wi in zip(idx, w)
              if cov[i] is not None]
        coverage_mean = (sum(c * wi for c, wi in cw) / sum(wi for _, wi in cw)
                         if cw and sum(wi for _, wi in cw) > 0 else None)
        parts.append({
            "bands": [idx[0], idx[-1]], "m0": m0,
            "hs_m": 4.0 * math.sqrt(max(m0, 0.0)),
            "tp_s": 1.0 / freq[ipk], "dp_deg": dp,
            "spread_deg": spread, "coverage_mean": coverage_mean,
        })
    hs_integral = 4.0 * math.sqrt(max(sum(e * b for e, b in zip(E, bw)), 0.0))
    hs_quad = math.sqrt(sum(p["hs_m"] ** 2 for p in parts))
    rel = (abs(hs_integral - wave_hs) / wave_hs
           if wave_hs and wave_hs > 0 else None)
    return {"hs_integral_m": _round(hs_integral, 4),
            "hs_quadrature_m": _round(hs_quad, 4),
            "rel_err_vs_wave_hs": _round(rel, 6),
            "partitions": [_row(p) for p in _label(parts)]}


def partition_nwps_spectrum(freq, dirs_deg, vadens):
    """Derived partitions for one NWPS SWAN 2-D spectrum.

    vadens[i][j] is variance density in m2/Hz/deg at freq[i],
    dirs_deg[j] (nautical coming-from). Frequency bandwidths come
    from geometric band edges between the product's frequency
    centres (the SWAN file carries centres only); the edges used
    are returned so the integration is reproducible from the
    archive. Direction step is the product's uniform 10 degrees."""
    edges = [freq[0] / math.sqrt(freq[1] / freq[0])]
    edges += [math.sqrt(a * b) for a, b in zip(freq, freq[1:])]
    edges.append(freq[-1] * math.sqrt(freq[-1] / freq[-2]))
    bw = [edges[i + 1] - edges[i] for i in range(len(freq))]
    dtheta = abs(dirs_deg[1] - dirs_deg[0]) if len(dirs_deg) > 1 else 360.0
    # 1-D energy density per band for segmentation.
    e1d = [sum(max(v, 0.0) for v in row) * dtheta for row in vadens]
    parts = []
    for idx in segments(e1d):
        m0 = 0.0
        sx = sy = 0.0
        for i in idx:
            for j, d in enumerate(dirs_deg):
                w = max(vadens[i][j], 0.0) * bw[i] * dtheta
                m0 += w
                sx += w * math.sin(math.radians(d))
                sy += w * math.cos(math.radians(d))
        ipk = max(idx, key=lambda i: e1d[i])
        if m0 > 0:
            dp = math.degrees(math.atan2(sx, sy)) % 360.0
            r = min(1.0, math.hypot(sx, sy) / m0)
            spread = math.degrees(math.sqrt(max(0.0, 2.0 * (1.0 - r))))
        else:
            dp = spread = None
        parts.append({
            "bands": [idx[0], idx[-1]], "m0": m0,
            "hs_m": 4.0 * math.sqrt(max(m0, 0.0)),
            "tp_s": 1.0 / freq[ipk], "dp_deg": dp,
            "spread_deg": spread, "coverage_mean": None,
        })
    hs_integral = 4.0 * math.sqrt(max(
        sum(e1d[i] * bw[i] for i in range(len(freq))), 0.0))
    hs_quad = math.sqrt(sum(p["hs_m"] ** 2 for p in parts))
    return {"hs_integral_m": _round(hs_integral, 4),
            "hs_quadrature_m": _round(hs_quad, 4),
            "rel_err_quadrature_vs_integral": _round(
                abs(hs_quad - hs_integral) / hs_integral
                if hs_integral > 0 else None, 6),
            "freq_edges_hz": [_round(e, 6) for e in edges],
            "partitions": [_row(p) for p in _label(parts)]}


# ---------------- OPeNDAP ASCII (CDIP) ----------------

def parse_opendap_ascii(text):
    """Minimal OPeNDAP .ascii parser for the variables used here.
    Grid variables arrive as <var>.<var>[t][f] plus map arrays."""
    body = text.split("-" * 45, 1)[-1]
    out = {}
    for block in re.split(r"\n\s*\n", body):
        lines = [ln for ln in block.strip().splitlines() if ln.strip()]
        if not lines:
            continue
        m = re.match(r"^([A-Za-z_][\w.]*)((?:\[\d+\])+)$", lines[0].strip())
        if not m:
            # scalar block: name, value lines
            for ln in lines:
                sm = re.match(r"^([A-Za-z_][\w.]*),\s*(.+)$", ln.strip())
                if sm:
                    out[sm.group(1)] = _opendap_value(sm.group(2))
            continue
        dims = [int(d) for d in re.findall(r"\d+", m.group(2))]
        flat = []
        for ln in lines[1:]:
            ln = re.sub(r"^(?:\[\d+\])+,?\s*", "", ln.strip())
            for row in csv.reader(io.StringIO(ln), skipinitialspace=True):
                flat.extend(_opendap_value(t) for t in row if t != "")
        out[m.group(1)] = _reshape(flat, dims)
    return out


def _opendap_value(tok):
    tok = tok.strip()
    if tok.startswith('"'):
        return tok.strip('"').rstrip("_")
    try:
        return float(tok)
    except ValueError:
        return tok.rstrip("_")


def _reshape(flat, dims):
    if len(dims) <= 1:
        return flat
    step = len(flat) // dims[0]
    return [_reshape(flat[i * step:(i + 1) * step], dims[1:])
            for i in range(dims[0])]


def _get(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# Product time origins (hourly products): index = hours since origin.
CDIP_ORIGINS = {
    "nowcast": datetime(2025, 4, 1, tzinfo=timezone.utc),
    "hindcast": datetime(2000, 1, 1, tzinfo=timezone.utc),
}
CDIP_BANDS = {"nowcast": 20, "hindcast": 20,
              "forecast": 28, "ecmwf_fc": 28}


def cdip_time_index(product, when):
    origin = CDIP_ORIGINS[product]
    return int((when - origin).total_seconds() // 3600)


def fetch_cdip_spectral(label, product, lo=None, hi=None, get=None):
    """One OPeNDAP slice: bulk + band spectrum + moments + coverage.

    forecast/ecmwf_fc default to the whole 80-step window; hourly
    products take explicit [lo, hi] time indices. Returns a dict
    with per-time derived partition rows and the product band
    metadata. The raw spectral arrays are hashed, not returned."""
    get = get or _get
    nf = CDIP_BANDS[product]
    if lo is None:
        lo, hi = 0, 79
    sl = f"[{lo}:1:{hi}]"
    q = ",".join([
        f"waveTime{sl}", f"waveHs{sl}", f"waveTp{sl}", f"waveDp{sl}",
        f"waveDm{sl}", f"waveFlagPrimary{sl}", f"waveFlagSecondary{sl}",
        f"waveModelInputSource{sl}",
        "waveFrequency", "waveBandwidth", "waveFrequencyBounds",
        f"waveEnergyDensity{sl}[0:1:{nf - 1}]",
        f"waveA1Value{sl}[0:1:{nf - 1}]",
        f"waveB1Value{sl}[0:1:{nf - 1}]",
        f"waveModelBinInputCoverage{sl}[0:1:{nf - 1}]",
    ])
    raw = get(MOP_DODS + f"{label}_{product}.nc.ascii?{q}")
    if isinstance(raw, bytes):
        raw_text = raw.decode("utf-8", "replace")
        raw_sha = hashlib.sha256(raw).hexdigest()
    else:
        raw_text = raw
        raw_sha = hashlib.sha256(raw.encode()).hexdigest()
    d = parse_opendap_ascii(raw_text)
    freq = d["waveFrequency"]
    bw = d["waveBandwidth"]
    bounds = d["waveFrequencyBounds"]
    energy = d["waveEnergyDensity.waveEnergyDensity"]
    a1 = d["waveA1Value.waveA1Value"]
    b1 = d["waveB1Value.waveB1Value"]
    cov = d["waveModelBinInputCoverage.waveModelBinInputCoverage"]
    rows = []
    max_rel = None
    for k, tsec in enumerate(d["waveTime"]):
        when = datetime.fromtimestamp(int(tsec), timezone.utc)
        bulk_hs = _clean(d["waveHs"][k])
        part = partition_cdip_spectrum(freq, bw, energy[k], a1[k],
                                       b1[k], cov[k], bulk_hs)
        if part["rel_err_vs_wave_hs"] is not None:
            max_rel = max(max_rel or 0.0, part["rel_err_vs_wave_hs"])
        rows.append([
            when.strftime("%Y-%m-%dT%H:%MZ"),
            _round(bulk_hs, 4),
            _round(_clean(d["waveTp"][k]), 2),
            _round(_clean(d["waveDp"][k]), 1),
            _round(_clean(d["waveDm"][k]), 1),
            int(d["waveFlagPrimary"][k]),
            int(d["waveFlagSecondary"][k]),
            d["waveModelInputSource"][k],
            part["hs_integral_m"],
            part["rel_err_vs_wave_hs"],
            part["partitions"],
        ])
    return {
        "product": product,
        "band_metadata": {
            "wave_frequency_hz": [_round(f, 6) for f in freq],
            "wave_bandwidth_hz": [_round(b, 6) for b in bw],
            # Band edges exactly as the product states them.
            "wave_frequency_bounds_hz": [
                [_round(lo_, 6), _round(hi_, 6)] for lo_, hi_ in bounds],
            "source": "waveFrequency / waveBandwidth / "
                      "waveFrequencyBounds product variables",
        },
        "partition_legend": PARTITION_LEGEND,
        "row_legend": CDIP_ROW_LEGEND,
        "raw_spectral_sha256": raw_sha,
        "max_rel_err_vs_wave_hs": max_rel,
        "rows": rows,
    }


def fetch_cdip_das_attrs(label, product, get=None):
    """Global attributes of one MOP product file (driver identity)."""
    get = get or _get
    raw = get(MOP_DODS + f"{label}_{product}.nc.das", timeout=45) \
        if get is _get else get(MOP_DODS + f"{label}_{product}.nc.das")
    text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    attrs = {}
    gm = re.search(r"NC_GLOBAL\s*\{([\s\S]*?)\n\s*\}", text)
    if gm:
        for name, val in re.findall(r'String\s+(\w+)\s+"([^"]{1,600})";',
                                    gm.group(1)):
            attrs[name] = val
    keep = ("history", "date_created", "date_modified", "date_issued",
            "id", "uuid", "MOP_initialization_file",
            "time_coverage_start", "time_coverage_end",
            "time_coverage_resolution", "title", "license")
    return {k: attrs[k] for k in keep if k in attrs}


# ---------------- NWPS SWAN point spectra ----------------

NWPS_BASE = "https://nomads.ncep.noaa.gov/pub/data/nccf/com/nwps/prod/"
# WFO, station, cycles (UTC hours). Verified on NOMADS 2026-12-18:
# SGX runs 00/12Z, LOX runs 00/06/12/18Z; spc2d files post about
# 7.7 h after cycle time, so a cycle is eligible 8 h after its hour.
NWPS_POINTS = {
    "46224": {"wfo": "sgx", "cycles": (0, 12)},
    "46222": {"wfo": "lox", "cycles": (0, 6, 12, 18)},
}
NWPS_POSTING_LAG_H = 8


def nwps_cycle_candidates(station, now, max_age_h=36):
    """Eligible cycles newest-first: (cycle_datetime, url)."""
    meta = NWPS_POINTS[station]
    out = []
    day = now.astimezone(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0)
    for back in range(0, 3):
        d = day - timedelta(days=back)
        for cyc in sorted(meta["cycles"], reverse=True):
            when = d + timedelta(hours=cyc)
            age_h = (now - when).total_seconds() / 3600
            if NWPS_POSTING_LAG_H <= age_h <= max_age_h:
                url = (NWPS_BASE + f"wr.{when:%Y%m%d}/{meta['wfo']}/"
                       f"{cyc:02d}/CG1/nwps.t{cyc:02d}z."
                       f"spc2d_{station}_cg1.{meta['wfo']}.txt")
                out.append((when, url))
    return sorted(out, reverse=True)


def parse_swan_spectra(text):
    """Parse a SWAN standard spectral file (NWPS spc2d).

    Returns {lon, lat, freq, dirs, times: [(iso, vadens rows)]}.
    VaDens values are integers times the per-time FACTOR, in
    m2/Hz/deg. Exception value -99 marks missing cells."""
    lines = text.splitlines()
    freq, dirs, times = [], [], []
    lon = lat = None
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        if ln.startswith("LONLAT"):
            n = int(lines[i + 1].split()[0])
            if n != 1:
                raise ValueError(f"expected 1 location, file has {n}")
            parts = lines[i + 2].split()
            lon, lat = float(parts[0]), float(parts[1])
            if lon > 180:
                lon -= 360
            i += 3
            continue
        if ln.startswith("AFREQ"):
            n = int(lines[i + 1].split()[0])
            freq = [float(lines[i + 2 + k].split()[0]) for k in range(n)]
            i += 2 + n
            continue
        if ln.startswith("NDIR"):
            n = int(lines[i + 1].split()[0])
            dirs = [float(lines[i + 2 + k].split()[0]) for k in range(n)]
            i += 2 + n
            continue
        m = re.match(r"^(\d{8})\.(\d{6})", ln)
        if m:
            when = datetime.strptime(m.group(1) + m.group(2),
                                     "%Y%m%d%H%M%S").replace(
                                         tzinfo=timezone.utc)
            if lines[i + 1].strip() != "FACTOR":
                raise ValueError(f"expected FACTOR after {ln}")
            factor = float(lines[i + 2].split()[0])
            rows = []
            for k in range(len(freq)):
                vals = [float(x) for x in lines[i + 3 + k].split()]
                if len(vals) != len(dirs):
                    raise ValueError(
                        f"spectrum row has {len(vals)} dirs, "
                        f"expected {len(dirs)}")
                rows.append([0.0 if v <= -90 else v * factor
                             for v in vals])
            times.append((when.strftime("%Y-%m-%dT%H:%MZ"), rows))
            i += 3 + len(freq)
            continue
        i += 1
    if not freq or not dirs or not times:
        raise ValueError("SWAN file missing freq/dirs/times")
    return {"lon": lon, "lat": lat, "freq": freq, "dirs": dirs,
            "times": times}


def fetch_nwps_station(station, now=None, get=None):
    """Latest eligible NWPS cycle for one buoy, derived partitions
    only. Falls back to older eligible cycles, labeled, when the
    newest has not posted; the cycle actually archived is recorded
    either way. Raw spectra are hashed, never archived."""
    now = now or datetime.now(timezone.utc)
    get = get or _get
    errors = []
    for cycle, url in nwps_cycle_candidates(station, now):
        try:
            raw = get(url)
        except Exception as e:
            errors.append(f"{cycle:%Y-%m-%dT%HZ}: "
                          f"{type(e).__name__}: {e}")
            continue
        if isinstance(raw, str):
            raw = raw.encode()
        spec = parse_swan_spectra(raw.decode("utf-8", "replace"))
        rows = []
        max_rel = None
        freq_edges = None
        for t, vadens in spec["times"]:
            part = partition_nwps_spectrum(spec["freq"], spec["dirs"],
                                           vadens)
            freq_edges = part["freq_edges_hz"]
            rel = part["rel_err_quadrature_vs_integral"]
            if rel is not None:
                max_rel = max(max_rel or 0.0, rel)
            rows.append([t, part["hs_integral_m"],
                         part["hs_quadrature_m"],
                         part["partitions"]])
        return {
            "station": station,
            "wfo": NWPS_POINTS[station]["wfo"].upper(),
            "cycle": cycle.strftime("%Y-%m-%dT%H:%MZ"),
            "cycle_age_h_at_capture": _round(
                (now - cycle).total_seconds() / 3600, 2),
            "url": url,
            "raw_bytes": len(raw),
            "raw_sha256": hashlib.sha256(raw).hexdigest(),
            "location": {"lat": spec["lat"], "lon": spec["lon"]},
            "band_metadata": {
                "freq_centres_hz": spec["freq"],
                "freq_edges_hz_geometric": freq_edges,
                "dirs_deg_nautical_coming_from": spec["dirs"],
                "source": "SWAN AFREQ/NDIR headers; edges are "
                          "geometric midpoints (file carries centres "
                          "only)",
            },
            "partition_legend": PARTITION_LEGEND,
            "row_legend": NWPS_ROW_LEGEND,
            "max_rel_err_quadrature_vs_integral": max_rel,
            "fallback_errors": errors,
            "rows": rows,
        }
    raise RuntimeError(
        f"no eligible NWPS cycle for {station}: " + "; ".join(errors))


# ---------------- hindcast backfill CLI ----------------

def hindcast_backfill(points, start, end, outdir, get=None,
                      sleep_s=0.25):
    """Derived hindcast partitions, one JSON per point-month.

    Plan: month chunks (about 744 hourly spectra, one OPeNDAP
    request per point-month), derived rows only, band metadata and
    raw-slice hash in every file, resumable by skipping files that
    already exist. Full range 2000-01 to 2025-03 is 303 months per
    point; run bounded batches and check max_rel_err_vs_wave_hs
    (pass bar 2%) per file as it lands."""
    get = get or _get
    written = []
    cur = start.replace(day=1)
    while cur <= end:
        nxt = (cur.replace(year=cur.year + 1, month=1)
               if cur.month == 12 else cur.replace(month=cur.month + 1))
        lo = cdip_time_index("hindcast", cur)
        hi = cdip_time_index("hindcast", nxt) - 1
        for label in points:
            path = os.path.join(
                outdir, "cdip_hindcast_partitions", label,
                f"{cur:%Y-%m}.json")
            if os.path.exists(path):
                continue
            doc = fetch_cdip_spectral(label, "hindcast", lo, hi, get=get)
            doc = {"label": label, "month": f"{cur:%Y-%m}",
                   "source": "CDIP MOP hindcast, derived partitions; "
                             "data courtesy of CDIP, Scripps "
                             "Institution of Oceanography "
                             "(https://cdip.ucsd.edu/)",
                   **doc}
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(doc, f, indent=1)
            written.append({
                "path": path, "rows": len(doc["rows"]),
                "max_rel_err_vs_wave_hs":
                    doc["max_rel_err_vs_wave_hs"]})
            if sleep_s:
                time.sleep(sleep_s)
        cur = nxt
    return written


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    hb = sub.add_parser("hindcast-backfill")
    hb.add_argument("--start", required=True, help="YYYY-MM-DD")
    hb.add_argument("--end", required=True, help="YYYY-MM-DD")
    hb.add_argument("--out", required=True)
    hb.add_argument("--points", default="OC427,OC447,OC515,OC337,OC043")
    args = ap.parse_args(argv)
    if args.cmd == "hindcast-backfill":
        start = datetime.strptime(args.start, "%Y-%m-%d").replace(
            tzinfo=timezone.utc)
        end = datetime.strptime(args.end, "%Y-%m-%d").replace(
            tzinfo=timezone.utc)
        written = hindcast_backfill(
            [p.strip() for p in args.points.split(",") if p.strip()],
            start, end, args.out)
        for w in written:
            print(f"{w['path']} rows={w['rows']} "
                  f"max_rel_err_vs_wave_hs={w['max_rel_err_vs_wave_hs']}")
        print(f"{len(written)} point-month file(s) written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
