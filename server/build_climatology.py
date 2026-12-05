#!/usr/bin/env python3
"""One-time builder for the MOP hindcast climatology baseline.

Rules v2 (research/scoring-rules.md, 2026-12-05) score forecasts
against a climatology baseline: the CDIP MOP hindcast (2000-2025)
median Hs at each core spot's MOP point over a plus/minus 15
day-of-year window. This script pulls the hindcast per point in
yearly NCSS chunks, pools each day-of-year with its window, and
writes data/climatology/mop-hindcast-medians.json (medians only; the
hindcast itself stays at CDIP). Re-run only to extend the record;
the output records its build date and sample counts.

Run: python3 server/build_climatology.py
"""

import csv
import io
import json
import os
import statistics
import sys
import time
import urllib.request
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collect_archive import MOP_POINTS  # noqa: E402

UA = {"User-Agent": "socal-coast-archive/1.0 (climatology build)"}
BASE = "https://thredds.cdip.ucsd.edu/thredds/ncss/point/cdip/model/MOP_alongshore/"


def get(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_year(label, year):
    url = (BASE + f"{label}_hindcast.nc?var=waveHs"
           f"&time_start={year}-01-01T00:00:00Z"
           f"&time_end={year}-12-31T23:00:00Z&accept=csv")
    last = None
    for wait in (0, 20, 60):
        if wait:
            time.sleep(wait)
        try:
            return get(url)
        except Exception as e:
            last = e
    raise last


def main():
    by_label = {}
    for label in MOP_POINTS:
        by_doy = {}
        total = 0
        for year in range(2000, 2026):
            text = fetch_year(label, year)
            rows = list(csv.reader(io.StringIO(text)))
            if len(rows) < 2:
                continue
            keys = [h.split("[")[0].strip() for h in rows[0]]
            ti, hi = keys.index("time"), keys.index("waveHs")
            for r in rows[1:]:
                try:
                    hs = float(r[hi])
                except (ValueError, IndexError):
                    continue
                if hs != hs:  # NaN
                    continue
                d = date.fromisoformat(r[ti][:10])
                doy = min(d.timetuple().tm_yday, 365)
                by_doy.setdefault(doy, []).append(hs)
                total += 1
            time.sleep(0.3)
        medians = []
        for doy in range(1, 366):
            pool = []
            for k in range(doy - 15, doy + 16):
                pool.extend(by_doy.get((k - 1) % 365 + 1, []))
            medians.append(round(statistics.median(pool), 3) if pool else None)
        by_label[label] = {"median_by_doy_m": medians, "samples": total}
        print(f"{label}: {total} hourly samples, median range "
              f"{min(m for m in medians if m is not None)}.."
              f"{max(m for m in medians if m is not None)} m", flush=True)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    outdir = os.path.join(root, "data", "climatology")
    os.makedirs(outdir, exist_ok=True)
    doc = {
        "source": "CDIP MOP v1.1 hindcast (2000-2025), THREDDS NCSS",
        "attribution": "Data courtesy of CDIP, Scripps Institution of Oceanography (https://cdip.ucsd.edu/)",
        "definition": "Per MOP point: median of hindcast Hs over a plus/minus 15 day-of-year window, all years pooled. Index 0 = Jan 1.",
        "built": date.today().isoformat(),
        "points": by_label,
    }
    path = os.path.join(outdir, "mop-hindcast-medians.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    print(f"{path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
