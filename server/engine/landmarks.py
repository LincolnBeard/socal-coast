"""Phase 1.3: cross-check coast.py MOP_SPOTS against the aggregate
file's meta arrays. Read-only: prints a report, changes no mapping.

Three matches per break (spot coordinates parsed from docs/surf.js):
  nearest    nearest 10 m prediction site, straight line.
  transect   the site whose shore-normal line passes closest to the
             break, among sites the break lies landward of (0-3 km
             cross-shore). This is "nearest site whose metaShoreNormal
             agrees with the break": the transect that actually runs
             through it.
  backbeach  nearest backbeach point in CDIP's transect definition file
             (the method research/cdip-mop-access.md used to build
             MOP_SPOTS).
Run: cd server && python3 -m engine.landmarks [--json]
"""
import ast
import json
import math
import os
import re
import sys

from .mop import aggregate_meta
from .net import FOREVER, fetch

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TRANSECTS = "https://cdip.ucsd.edu/MOP_v1.1/CA_v1.1_transect_definitions.txt"
MAX_CROSS_M = 3000.0


def spots_from_surfjs(path=None):
    path = path or os.path.join(REPO, "docs", "surf.js")
    src = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r'\{\s*name:\s*"([^"]+)"[^}]*?lat:\s*(-?[\d.]+),\s*lon:\s*(-?[\d.]+)', src):
        out.setdefault(m.group(1), (float(m.group(2)), float(m.group(3))))
    return out


def mop_spots_from_coast(path=None):
    path = path or os.path.join(REPO, "server", "coast.py")
    tree = ast.parse(open(path, encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", None) == "MOP_SPOTS" for t in node.targets):
            return [tuple(x) for x in ast.literal_eval(node.value)]
    raise RuntimeError("MOP_SPOTS not found")


def local_xy(lat0, lon0, lat, lon):
    kx = 111320.0 * math.cos(math.radians(lat0))
    return (lon - lon0) * kx, (lat - lat0) * 110540.0


def transect_match(lat, lon, sites):
    best = None
    for s in sites:
        sn = s["shore_normal"]
        if sn is None or sn > 360 or sn < 0:
            continue
        x, y = local_xy(s["lat"], s["lon"], lat, lon)   # site -> break
        nx, ny = math.sin(math.radians(sn)), math.cos(math.radians(sn))  # seaward
        cross = -(x * nx + y * ny)                      # landward distance
        if not 0.0 < cross <= MAX_CROSS_M:
            continue
        along = abs(x * ny - y * nx)
        if best is None or along < best[0]:
            best = (along, cross, s)
    return best


def nearest(lat, lon, pts, la="lat", lo="lon"):
    def d(p):
        x, y = local_xy(lat, lon, p[la], p[lo])
        return math.hypot(x, y)
    p = min(pts, key=d)
    return p, d(p)


def backbeach_points():
    text = fetch(TRANSECTS, ttl=FOREVER)
    pts = []
    for line in text.splitlines():
        p = line.split()
        if len(p) < 9:
            continue
        try:
            pts.append({"label": p[1], "bb_lon": float(p[2]), "bb_lat": float(p[3]),
                        "type": int(float(p[8]))})
        except ValueError:
            continue
    return pts


def _num(label):
    m = re.match(r"([A-Z]+)(\d+)", label)
    return (m.group(1), int(m.group(2))) if m else (label, 0)


def run():
    sites = aggregate_meta("nowcast")
    by_label = {s["label"]: s for s in sites}
    bb = [p for p in backbeach_points() if p["label"][:2] in ("OC", "D0", "D1")]
    coords = spots_from_surfjs()
    rows = []
    for disp, label, proxy in mop_spots_from_coast():
        ll = coords.get(disp)
        row = {"spot": disp, "mop_spots": label, "harbor_proxy": proxy,
               "in_aggregate": label in by_label}
        if not ll:
            row["note"] = "no coordinates in surf.js"
            rows.append(row)
            continue
        lat, lon = ll
        n, nd = nearest(lat, lon, sites)
        t = transect_match(lat, lon, sites)
        b, bd = nearest(lat, lon, bb, "bb_lat", "bb_lon")
        row.update({"lat": lat, "lon": lon,
                    "nearest": n["label"], "nearest_m": round(nd),
                    "transect": t[2]["label"] if t else None,
                    "transect_along_m": round(t[0]) if t else None,
                    "transect_cross_m": round(t[1]) if t else None,
                    "backbeach": b["label"], "backbeach_m": round(bd),
                    "shore_type": b["type"],
                    "mop_spots_normal": by_label.get(label, {}).get("shore_normal")})
        pre, num = _num(label)
        tp, tn = _num(row["transect"] or "")
        row["transect_offset"] = (tn - num) if tp == pre else None
        row["agrees_backbeach"] = row["backbeach"] == label
        row["agrees_transect"] = row["transect"] == label
        rows.append(row)
    return rows


if __name__ == "__main__":
    rows = run()
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=1))
    else:
        print(f"{'spot':26} {'MOP_SPOTS':9} {'backbeach':9} {'transect':9} {'off':>4} "
              f"{'along_m':>7} {'nearest':8} {'type':>4}")
        for r in rows:
            print(f"{r['spot'][:26]:26} {r['mop_spots']:9} {str(r.get('backbeach')):9} "
                  f"{str(r.get('transect')):9} {str(r.get('transect_offset')):>4} "
                  f"{str(r.get('transect_along_m')):>7} {str(r.get('nearest')):8} "
                  f"{str(r.get('shore_type')):>4}")
