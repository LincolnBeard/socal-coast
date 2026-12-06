"""CDIP MOP v1.1 alongshore ingest over OPeNDAP ASCII (stdlib only).

Verified 2026-12-06 (research/engine-upgrade-results.md, Phase 1):
- socal_alongshore_{nowcast,ecmwf_fc,forecast}.nc hold 5,529 sites.
  The nowcast holds the trailing 12 hourly steps on 20 bands
  (0.04-0.40 Hz); both forecasts hold 80 3-hourly steps on 28 bands
  (0.04-0.25 Hz). Bulk vars are [time][site], spectral vars are
  [time][freq][site].
- Per-site {label}_nowcast.nc runs hourly from 2025-04-01 and
  {label}_hindcast.nc from 2000-01-01 to 2025-03-31; spectral vars
  are Grids [time][freq].
- waveFlagPrimary flag_values 1,2,3,4,9 = good, not_evaluated,
  questionable, bad, missing (read from the file's DAS).
- Fill value -999.99 on float vars.

MOP is a model. Values from here are model-as-truth at the 10 m
contour, not surf observations.
"""
import bisect
from datetime import datetime, timezone

from .net import FOREVER, fetch, parse_ascii

DODS = "https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/"
HINDCAST_END = datetime(2025, 4, 1, tzinfo=timezone.utc)  # first nowcast hour
FLAG_GOOD = 1
FILL = -999.0  # anything at or below this is a fill
BULK = ["waveHs", "waveTp", "waveDp", "waveTa", "waveFlagPrimary", "waveFlagSecondary"]
SPEC = ["waveEnergyDensity", "waveMeanDirection", "waveA1Value", "waveB1Value",
        "waveA2Value", "waveB2Value"]


def _clean(v):
    if isinstance(v, float) and (v != v or v <= FILL):
        return None
    return v


def _ts(sec):
    return datetime.fromtimestamp(int(sec), tz=timezone.utc)


def aggregate_meta(product="nowcast"):
    """Static site metadata from an aggregate file: list of dicts."""
    url = (DODS + f"socal_alongshore_{product}.nc.ascii?metaSiteLabel,metaLatitude,"
           "metaLongitude,metaWaterDepth,metaShoreNormal")
    d = parse_ascii(fetch(url, ttl=30 * 86400))
    return [{"idx": i, "label": lab, "lat": d["metaLatitude"][i],
             "lon": d["metaLongitude"][i], "depth_m": d["metaWaterDepth"][i],
             "shore_normal": _clean(d["metaShoreNormal"][i])}
            for i, lab in enumerate(d["metaSiteLabel"])]


def _records(times, d, nt, get_bulk, get_spec, nf):
    out = []
    for t in range(nt):
        rec = {"t": _ts(times[t])}
        for v in BULK:
            if v in d:
                rec[v] = _clean(get_bulk(d[v], t))
        src = d.get("waveModelInputSource")
        if src is not None:
            rec["input_source"] = get_bulk(src, t)
        for v in SPEC:
            if v in d:
                rec[v] = [_clean(get_spec(d[v], t, f)) for f in range(nf)]
        out.append(rec)
    return out


def aggregate_series(product, site_idx, ttl=1800):
    """All time steps of one site from an aggregate file, with spectra.
    Returns {"freq", "bw", "meta", "records", "date_created"}."""
    i = int(site_idx)
    sl = f"[{i}:1:{i}]"
    tv = ",".join([f"{v}[0:1:{_nt(product) - 1}]{sl}" for v in BULK + ["waveModelInputSource"]]
                  + [f"{v}[0:1:{_nt(product) - 1}][0:1:{_nf(product) - 1}]{sl}" for v in SPEC])
    url = (DODS + f"socal_alongshore_{product}.nc.ascii?waveTime,waveFrequency,waveBandwidth,"
           f"metaSiteLabel{sl},metaShoreNormal{sl},metaWaterDepth{sl},metaLatitude{sl},"
           f"metaLongitude{sl},{tv}")
    d = parse_ascii(fetch(url, ttl=ttl))
    nt, nf = len(d["waveTime"]), len(d["waveFrequency"])
    recs = _records(d["waveTime"], d, nt, lambda a, t: a[t][0],
                    lambda a, t, f: a[t][f][0], nf)
    meta = {"label": d["metaSiteLabel"][0], "shore_normal": _clean(d["metaShoreNormal"][0]),
            "depth_m": d["metaWaterDepth"][0], "lat": d["metaLatitude"][0],
            "lon": d["metaLongitude"][0], "file": f"socal_alongshore_{product}.nc"}
    return {"freq": d["waveFrequency"], "bw": d["waveBandwidth"], "meta": meta,
            "records": recs}


_DIMS = {"nowcast": (12, 20), "ecmwf_fc": (80, 28), "forecast": (80, 28)}


def _nt(product):
    return _DIMS[product][0]


def _nf(product):
    return _DIMS[product][1]


def file_attrs(name):
    """date_created and history from a file's DAS (issue time of a run)."""
    das = fetch(DODS + name + ".das", ttl=600)
    out = {}
    for key in ("date_created", "history", "time_coverage_start", "time_coverage_end"):
        for line in das.splitlines():
            s = line.strip()
            if s.startswith(f"String {key} "):
                out[key] = s.split(" ", 2)[2].strip().strip(";").strip('"')
    return out


def site_times(label, product):
    ttl = FOREVER if product == "hindcast" else 3600
    d = parse_ascii(fetch(DODS + f"{label}_{product}.nc.ascii?waveTime", ttl=ttl))
    return [int(x) for x in d["waveTime"]]


def site_series(label, product, t0, t1):
    """Per-site file slice for t0 <= t <= t1 (aware datetimes), with spectra."""
    times = site_times(label, product)
    a = bisect.bisect_left(times, int(t0.timestamp()))
    b = bisect.bisect_right(times, int(t1.timestamp())) - 1
    if b < a:
        return None
    sl = f"[{a}:1:{b}]"
    vs = ",".join([f"{v}{sl}" for v in BULK + ["waveModelInputSource"]]
                  + [f"{v}{sl}[0:1:19]" for v in SPEC])
    url = (DODS + f"{label}_{product}.nc.ascii?waveFrequency,waveBandwidth,metaShoreNormal,"
           f"metaWaterDepth,metaLatitude,metaLongitude,{vs}")
    ttl = FOREVER if (product == "hindcast" or
                      (datetime.now(timezone.utc) - t1).total_seconds() > 12 * 3600) else 1800
    d = parse_ascii(fetch(url, ttl=ttl))
    nf = len(d["waveFrequency"])
    recs = _records(times[a:b + 1], d, b - a + 1, lambda arr, t: arr[t],
                    lambda arr, t, f: arr[t][f], nf)

    def scalar(x):
        return x[0] if isinstance(x, list) else x
    meta = {"label": label, "shore_normal": _clean(scalar(d["metaShoreNormal"])),
            "depth_m": scalar(d["metaWaterDepth"]), "lat": scalar(d["metaLatitude"]),
            "lon": scalar(d["metaLongitude"]), "file": f"{label}_{product}.nc"}
    return {"freq": d["waveFrequency"], "bw": d["waveBandwidth"], "meta": meta,
            "records": recs}


def stitched(label, t0, t1):
    """Hourly spectra t0..t1 from the per-site hindcast (before
    2025-04-01T00Z) and per-site nowcast (from then on). Each record
    carries its source file. The two files share the 20-band layout."""
    parts = []
    if t0 < HINDCAST_END:
        parts.append(site_series(label, "hindcast", t0, min(t1, HINDCAST_END)))
    if t1 >= HINDCAST_END:
        parts.append(site_series(label, "nowcast", max(t0, HINDCAST_END), t1))
    parts = [p for p in parts if p]
    if not parts:
        return None
    out = {"freq": parts[0]["freq"], "bw": parts[0]["bw"], "meta": parts[0]["meta"],
           "records": []}
    seen = set()
    for p in parts:
        for r in p["records"]:
            if r["t"] in seen:
                continue
            seen.add(r["t"])
            r["source_file"] = p["meta"]["file"]
            out["records"].append(r)
    out["records"].sort(key=lambda r: r["t"])
    return out
