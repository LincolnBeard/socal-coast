"""Pull the numbers for the Dec 17 to 21, 2026 swell page out of data/archive.
Run from the repo root. Prints JSON. Nothing here is typed in by hand."""
import glob, json
from datetime import datetime, timedelta

FT = 3.28084
A = {f[-15:-5]: json.load(open(f)) for f in sorted(glob.glob("data/archive/2026-12-??.json"))}


def pst(t):
    return datetime.strptime(t[:16], "%Y-%m-%dT%H:%M") - timedelta(hours=8)


def mean(v):
    return sum(v) / len(v)


buoy = {}
for a in A.values():
    for r in (a["ndbc"]["stations"].get("46222") or {}).get("spec_rows") or []:
        buoy[pst(r[0])] = r  # t, total m, swell m, swell s, wind wave m, dir
t0, t1 = datetime(2026, 12, 17), datetime(2026, 12, 22)
rows = [(t, buoy[t]) for t in sorted(buoy) if t0 <= t < t1]
out = {"buoy": [[round((t - t0).total_seconds() / 3600, 2), round(r[1] * FT, 2),
                 round(r[2] * FT, 2), r[3], round(r[4] * FT, 2)] for t, r in rows]}
out["first_long_period"] = next(str(t) for t, r in rows if r[3] and r[3] >= 20)
near8 = min(rows, key=lambda x: abs(x[0] - datetime(2026, 12, 18, 8)))
out["buoy_8am_18"] = [str(near8[0]), round(near8[1][1] * FT, 1), near8[1][3]]
out["windsea_over_swell"] = next(str(t) for t, r in rows if t > datetime(2026, 12, 21) and r[4] > r[2])

mop = {}
for a in A.values():
    for q in ((a.get("cdip_mop") or {}).get("points") or {}).values():
        for r in q.get("nowcast") or []:
            mop.setdefault(q["spot"], {})[pst(r[0])] = r[1] * FT


def daylight(series, day):
    return round(mean([v for t, v in series.items() if (t.month, t.day) == (12, day) and 7 <= t.hour <= 16]), 1)


tot = {t: r[1] * FT for t, r in buoy.items()}
out["daylight_7_to_5"] = {d: {**{"buoy 46222": daylight(tot, d)}, **{s: daylight(v, d) for s, v in mop.items()}}
                          for d in (16, 17, 18, 19, 20)}
out["issues_8am_18"] = {}
for k, a in A.items():
    s = ((a.get("openmeteo") or {}).get("spots") or {}).get("Huntington Pier")
    if s and "2026-12-18T08:00" in s["marine_hourly"]["time"]:
        v = s["marine_hourly"]["wave_height"][s["marine_hourly"]["time"].index("2026-12-18T08:00")]
        if v is not None:
            out["issues_8am_18"][k] = round(v * FT, 1)
out["calls"] = {}
for d in (17, 18, 19, 20):
    o = A[f"2026-12-{d}"]["ours"]["doc"]
    out["calls"][d] = {"at": str(pst(o["updated"])), "nws": o["nws"].get("surf_height"), "spots": {
        s["name"]: [s["verdict"], s["buoy"]["station"], s["buoy"]["wvht_ft"], s["runoff"]["state"], (s.get("wind") or {}).get("label"), s["why"]]
        for s in o["spots"]}}
print(json.dumps(out))
