# CDIP MOP access: how SoCal Coast should read nearshore model output

Research run: 2026-12-03 (PST), queries made 2026-12-04 01:50–02:15 UTC.
Brief: research/CDIP_BRIEF.md. All endpoint claims below come from requests
run in this session; URLs are shown inline or in the appendix. Anything not
verified is marked **UNVERIFIED**.

## TL;DR

- MOP access works and is practical from a script. It's on CDIP's THREDDS server,
  one netCDF file per alongshore point per product, under
  `https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/model/MOP_alongshore/`.
- The best access pattern is **NCSS point subsetting returning CSV**
  (`/thredds/ncss/point/...?...&accept=csv`). It needs no netCDF library, a
  query takes 0.15–0.5 s, and a response runs 2–7 KB per point. OPeNDAP ASCII and
  whole-file download also work.
- Each point has four products: `nowcast` (hourly, buoy-driven, about 1 h latency,
  2025-04-01 to now), `forecast` (3-hourly, WW3-driven, 10-day window
  starting 3 days back), `ecmwf_fc` (same, ECMWF-driven), and `hindcast`
  (hourly, 2000-01-01 to 2025-03-31).
- Points sit on the 10 m depth contour, roughly 60–100 m apart alongshore. Match spots
  on the **backbeach** coordinates in CDIP's transect file, not the
  prediction-site coordinates (details below).
- License: "These data may be redistributed and used without restriction",
  with CDIP's condition that the data is "not altered in any way" and a link to the
  CDIP homepage on web displays. No keys. No rate-limit headers seen.
- Main failure mode: the QC flag stays "good" even when an input buoy drops out.
  During the biggest event in the nowcast record (2026-09-07, Hs 2.62 m at
  OC500), one of the four offshore input buoys had been missing for 6 days.
  The only signal is the `waveModelInputSource` string, so archive it.
- Caveats: Hs is significant wave height **at 10 m depth**, not breaking surf
  face height. And at harbor mouths several MOP points share one location
  (Doheny is the case that matters to us).

Verdict: **integrate MOP.** The spec is at the end.

---

## 1. Where MOP output lives

### Catalog

`https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/model/MOP_alongshore/catalog.xml`
(HTTP 200, 12.5 MB, a single THREDDS DatasetScan with `serviceName=all`).

The catalog advertises these services: OpenDAP (`/thredds/dodsC/`), DAP4,
HTTPServer (`/thredds/fileServer/`), WCS, WMS, NetcdfSubset grid
(`/thredds/ncss/grid/`) and point (`/thredds/ncss/point/`), CdmRemote, ISO,
NcML, UDDC.

Files are named `<LABEL>_<product>.nc`. The labels use a county prefix plus the
transect number within that county, numbered south to north. Point counts seen
in the catalog (each prefix has all four products):

| Prefix | Points | Notes |
|---|---|---|
| D | D0001–D1210 | San Diego County; D1210 is the county line at Trestles |
| OC | OC001–OC668 | Orange County, Trestles (OC001) north to Seal Beach (OC668) |
| L, VE, B, SL, ... | | the rest of California |

Each OC file's catalog entry, as of 2026-12-04T02:00Z:

| Product | Size | Last modified (all 1,878 OC+D files) |
|---|---|---|
| `_nowcast.nc` | 10.41 MB | 2026-12-04T01:xx |
| `_forecast.nc` | 89.36 KB | 2026-12-04T01:xx |
| `_ecmwf_fc.nc` | 89.36 KB | 2026-12-03T21:xx |
| `_hindcast.nc` | 155.4 MB | 2025-05-21/22 (static) |

All 1,878 forecast files had the same modified hour, so they come out of one model run.

### Access patterns tested

| Pattern | URL form | Result |
|---|---|---|
| **NCSS point, CSV** | `/thredds/ncss/point/cdip/model/MOP_alongshore/OC337_forecast.nc?var=waveHs&var=waveTp&var=waveDp&time_start=2026-12-04T00:00:00Z&time_end=2026-12-05T00:00:00Z&accept=csv` | **200**, 800 B, CSV. Works for nowcast, forecast and hindcast. `temporal=all` returns the whole file's time axis. `accept=xml` also works. |
| NCSS point capabilities | `/thredds/ncss/point/.../OC337_forecast.nc/dataset.xml` | 200, featureDataset type="station" |
| NCSS grid | `/thredds/ncss/grid/.../OC337_forecast.nc/dataset.xml` | **404** ("FileNotFound"). These are station files, so use `/point/`. |
| NCSS without `/point/` | `/thredds/ncss/cdip/.../OC337_forecast.nc?...` | **404** (Tomcat) |
| OPeNDAP DDS/DAS | `/thredds/dodsC/.../OC500_nowcast.nc.dds` / `.das` | 200. Full schema and global attributes. |
| OPeNDAP ASCII slice | `/thredds/dodsC/.../OC500_nowcast.nc.ascii?waveHs[14676:1:14688],...` | 200. Needs `curl -g` because of the brackets. |
| File download | `/thredds/fileServer/.../OC337_forecast.nc` | 200, 89,368 B, valid netCDF, 0.46 s |
| Nonexistent point | `/thredds/ncss/point/.../OC999_forecast.nc?...` | 404 "FileNotFound: No such file or directory" |

Response headers on NCSS carried no rate-limit, Retry-After, CORS or cache headers
(`server: Apache`, `x-frame-options`, `x-content-type-options`,
`strict-transport-security: max-age=0`).

CDIP's own docs say THREDDS "is the preferred method of accessing the data"
(https://cdip.ucsd.edu/m/documents/data_access.html). CDIP also publishes a
Python API, but it isn't needed: NCSS CSV parses with the standard library,
which fits `collect_archive.py`'s urllib-only style.

## 2. Products, variables, cadence, latency, archive depth

### Products (OC500 and OC337 inspected)

| Product | Time step | Coverage (as seen 02:10Z Dec 4) | Driven by (`waveModelInputSource`) | Freq bands |
|---|---|---|---|---|
| `nowcast` | hourly | 2025-04-01T00Z → 2026-12-04T00Z (14,689 records, no gaps in the time axis) | CDIP buoys `191p1-067p1-071p1:271p1-092p1-028p1` (current set) | 20 |
| `forecast` | 3-hourly | 2026-12-01T00Z → 2026-12-10T21Z (80 records) | WaveWatch III nodes `191w3-071w3-...:...-111w3` | 28 |
| `ecmwf_fc` | 3-hourly | 2026-11-30T00Z → 2026-12-09T21Z (80 records) | ECMWF nodes `EG001-...-EG119` | 28 |
| `hindcast` | hourly | 2000-01-01T00Z → 2025-03-31T23Z (221,328 records) | buoys (MOP v2.0/2.1 combined run) | 20 |

So the **nowcast plus hindcast together give an hourly record from 2000 to now** at
every point. They're two files with a seam at 2025-04-01.

### Variables (from the OC500_nowcast DDS)

Bulk, per time step:
- `waveHs` (significant wave height, m), `waveTp` (peak period, s), `waveTa`
  (average period, s)
- `waveDp` (peak direction, deg true), `waveDm` (mean direction, deg true)
- `waveSxy`, `waveSxx` (radiation stress)
- `waveFlagPrimary` (1 good / 4 bad), `waveFlagSecondary` (reason code),
  `waveModelInputSource` (string listing the input buoys or model nodes)

Spectral, per time step × frequency band: `waveEnergyDensity`,
`waveMeanDirection`, `waveA1Value`, `waveB1Value`, `waveA2Value`, `waveB2Value`
(directional Fourier coefficients), `waveModelBinInputCoverage`.

Static: `metaSiteLabel`, `metaLatitude`, `metaLongitude`, `metaWaterDepth`,
`metaShoreNormal`.

Note: **`waveDm`, `waveSxy` and `waveSxx` are only populated at shore-type-1
points** (natural coast, planar bathymetry), per CDIP's transect file. This is
confirmed live: at OC427 (Blackies, type 2) and OC113 (Doheny, type 2), NCSS
returns `waveDm = NaN`. `waveDp` is always present. Use `waveDp` as the
direction field, with `waveDm` optional.

### Latency and update cadence

- Nowcast: at 02:05Z the file was created 01:13:50Z and ran to 00:00Z, so data is
  about **1–2 h** behind real time. The run arguments (`-s 202612031700 -h 8`) show each
  run **recomputes the trailing 8 hours**, so those hours can still change.
  Values more than 8 h old are, by design, not rewritten by the next run.
  **UNVERIFIED:** whether older hours are ever revised later. CDIP's attribute
  text says "If date_modified is after date_created, contact CDIP".
- Nowcast run frequency: **UNVERIFIED.** Two reads 57 minutes apart (01:14Z,
  02:12Z) showed the same 01:13:50Z run. Hourly is the obvious guess but I
  didn't watch a second run land.
- Forecast (WW3): the file was created 01:08Z and covered the 3 days back plus about
  6.9 days ahead. **UNVERIFIED:** which WW3 cycle fed it, and how often it
  reruns. The file has no cycle attribute, and it hadn't been rewritten by 02:12Z.
- ECMWF forecast: created 21:33Z Dec 3, starting a day earlier than the WW3
  product. It's clearly on a slower cadence than WW3; the exact cadence is UNVERIFIED.

## 3. Nearest MOP point per spot

### Method

1. Download CDIP's transect definitions once:
   `https://cdip.ucsd.edu/MOP_v1.1/CA_v1.1_transect_definitions.txt`
   (HTTP 200, 777,921 B, 11,594 transects statewide, tab-delimited). The columns are:
   sequence, label, **backbeach lon/lat**, prediction-site lon/lat, depth
   (negative m), shore normal, shore-type flag (1 natural/planar, 0 coastal
   structures, 2 complex bathymetry, 3 offshore).
2. Match each spot's lat/lon to the **nearest backbeach point**, not the nearest
   prediction site. Our spot coordinates are on the beach. Prediction sites
   are on the 10 m contour 0.3–1.9 km offshore, and near points or bays that
   offset skews the match. Matching on the site picked a different transect for
   25 of the 39 rows in Appendix C, usually only 1–3 transects off, but at Doheny it
   was 18 off.
3. Cross-check: the file's prediction-site coordinates matched THREDDS
   `metaLatitude`/`metaLongitude` for all 380 points I queried live (0
   mismatches, tolerance 2e-4°).
4. Use the CDIP label to build the URL. Keep the shore-type flag, because it
   decides whether `waveDm` exists.

### Five core spots

| Spot | Spot lat,lon | MOP | Backbeach dist | Site (10 m) lat,lon | Site dist | Shore normal | Type |
|---|---|---|---|---|---|---|---|
| Blackies / Newport Pier | 33.607,-117.929 | **OC427** | 29 m | 33.60420,-117.93244 | 444 m | 222.0 | 2 |
| Newport, low 30s | 33.618,-117.945 | **OC447** | 457 m | 33.61363,-117.94897 | 607 m | 216.0 | 1 |
| Huntington Pier | 33.655,-118.003 | **OC515** | 106 m | 33.64867,-118.01002 | 956 m | 220.5 | 1 |
| Crystal Cove | 33.575,-117.842 | **OC337** | 30 m | 33.57205,-117.84492 | 424 m | 215.6 | 1 |
| San Clemente Pier | 33.418,-117.622 | **OC043** | 221 m | 33.41500,-117.62811 | 658 m | 236.0 | 1 |

Blackies is type 2 (complex bathymetry: Newport submarine canyon), so it has no `waveDm`.
For "Newport, low 30s", the 457 m backbeach gap is because the library point
sits seaward of the sand. OC447 is still the right transect.

### Trestles zone, San Clemente, Doheny

| Spot | Spot lat,lon | MOP | Backbeach dist | Site dist | Shore normal | Type |
|---|---|---|---|---|---|---|
| Doheny State Beach | 33.4602,-117.6768 | **OC113** (see caveat) | 30 m | 1,706 m | 189.9 | 2 |
| Poche Beach | 33.4469,-117.6539 | OC087 | 14 m | 1,097 m | 221.5 | 1 |
| 204s | 33.4249,-117.6141 | OC045 | 818 m | 1,750 m | 236.0 | 2 |
| T-Street | 33.4162,-117.6176 | OC039 | 38 m | 815 m | 234.0 | 1 |
| San Clemente State Beach | 33.4039,-117.6017 | OC019 | 329 m | 1,097 m | 236.0 | 1 |
| San Onofre (as in surf.js) | 33.3985,-117.5990 | OC013 | 214 m | 951 m | 242.5 | 1 |
| Cottons | 33.3935,-117.5995 | OC008 | 39 m | 679 m | 251.0 | 1 |
| Upper Trestles | 33.3895,-117.5970 | OC003 | 29 m | 893 m | 245.1 | 1 |
| Middles | 33.3873,-117.5953 | D1210 | 43 m | 787 m | 232.5 | 1 |
| Lower Trestles | 33.3853,-117.5937 | D1207 | 37 m | 790 m | 209.5 | 1 |
| Church | 33.3800,-117.5900 | D1202 | 337 m | 569 m | 214.0 | 1 |

Notes:
- **Trestles crosses the county line.** Uppers and Cottons are OC; Middles,
  Lowers and Church are D (San Diego). The collector must use the label's
  prefix, not assume `OC`.
- **Doheny caveat (stacked points).** OC106–OC129 all share one prediction site,
  33.44505,-117.68026, outside the Dana Point harbor mouth. Only the shore
  normal rotates from 214° to 145°. I checked live: OC109 and OC113 return identical
  Hs/Dp for the same hours. So MOP's "Doheny" value is the wave field outside the
  harbor entrance, not inside the jetty's lee where Doheny breaks. It will read
  high on south swells that the jetty shadows. Label Doheny comparisons as
  "harbor-mouth proxy", or leave Doheny out of surf-height scoring.
  Seal Beach has the same issue: OC643 and the transects around it carry shore normal
  `999.99`/`-999.99` (fill), type 0.
- **San Onofre coordinates look wrong in surf.js (UNVERIFIED, from memory, not a
  live check).** The library puts San Onofre at 33.3985,-117.5990. That's north of
  Cottons and inside San Clemente State Beach. The San Onofre surf beach (Old
  Man's) is south of Trestles, around 33.373,-117.566. At that location the
  match would be **D1177** (backbeach 50 m). I didn't edit surf.js because the brief
  rules it out. This needs a separate fix and should be checked against a map.
- Huntington Cliffs (1,321 m) and Magnolia Street (546 m) also sit far from
  any backbeach point, so their library coordinates may be off the sand. Check
  them before relying on those matches.

The full 39-spot table, including the Huntington, Newport and Laguna spots, was computed
the same way. It's reproduced in Appendix C.

## 4. Terms

- netCDF global attribute in every file read: `license "These data may be
  redistributed and used without restriction."`
- CDIP "Data Use and Acknowledgements"
  (https://cdip.ucsd.edu/m/documents/data_access.html#data-use-and-acknowledgements),
  fetched this session: "CDIP data and products are freely available for public
  use, provided that they are not altered in any way. When used for web displays
  and online resources, please provide a link to the CDIP homepage", e.g. `Data
  courtesy of <a href="https://cdip.ucsd.edu/">CDIP</a>`. There's also a short form
  for captions: "… data from CDIP, Scripps Institution of Oceanography." The
  full form adds "under the sponsorship of the U.S. Army Corps of Engineers and the
  California Department of Parks and Recreation", and the dataset DOI is
  https://doi.org/10.18437/C7WC72.
- Keys: none. Every request in this session was anonymous.
- Rate limits: none documented on the page fetched, and no rate-limit headers.
  **UNVERIFIED** whether limits are enforced at higher volume. This session made
  about 470 small requests, most of them about 0.15 s apart, and got no errors or throttling.
- What this means for us: archive values exactly as returned (rounding for
  storage is fine as long as the raw precision is documented, but keep
  meters). Unit conversion to feet for display is fine as presentation, but
  never label a converted, adjusted or model-to-surf-face number as "CDIP
  data". Add the CDIP link to docs/terms.html and the Sources tab when MOP shows
  up in the UI or the published scoreboard.

## 5. Failure modes

- **Silent input loss.** In the whole OC500 nowcast record (14,689 hours),
  `waveFlagPrimary` is 1 for every hour and `waveFlagSecondary` is 0 for every
  hour. There are no fills and no negatives. Meanwhile the input buoy set changed
  40 times (Appendix B). The largest Hs in the record, 2.62 m on
  2026-09-07T09Z, fell inside a 380-hour stretch
  (2026-09-01T19Z → 09-17T14Z) when buoy `191p1` was missing from the input.
  At OC500, `222p1` has also been missing since 2026-11-07, and it still was at the time
  of writing. **Conclusion: the QC flag doesn't tell you that a storm-time
  value rests on fewer buoys. Store `waveModelInputSource` with every record and
  flag storm-period scores whose input set differs from the usual one.**
  (Buoy station names for 191/067/071/222/271/092/028/045/220 are UNVERIFIED in
  this session.)
- **Trailing-hour revision.** The nowcast recomputes its last 8 hours each run.
  Snapshot a local day only once all of its hours are at least 8 h old.
- **Forecast staleness.** The forecast product has no issue-cycle field. The
  forecast window starts 3 days back, so "latest" can't be read off the first
  timestamp. Record the file's `date_created` from the `.das` (one request per
  run is enough, because every point is written in the same run) and treat it as
  the issue time. **UNVERIFIED:** how stale WW3 input can be by the time it's
  written. The ECMWF product was 4.5 h older than the WW3 product at read time.
- **Service availability during storms: UNVERIFIED.** I couldn't test it. The
  collector's existing `section()` wrapper already records
  `{"status":"error"}` and moves on, which is the right behavior. Since the nowcast
  keeps history back to 2025-04-01, **a missed day can be backfilled later**
  from the same endpoint, unlike most sources in the archive.
- **Physics, not a fault:** Hs at 10 m depth isn't surf height. Scoreboard copy
  should say "CDIP MOP modeled Hs at 10 m (model-as-truth)", not "observed surf".

---

## Verdict: integration spec for `server/collect_archive.py` `cdip_mop`

MOP access is practical. Replace the `"pending"` stub with this.

**Points (core five):** `OC427` (Blackies/Newport Pier), `OC447` (Newport
low 30s), `OC515` (Huntington Pier), `OC337` (Crystal Cove), `OC043` (San
Clemente Pier). Optional extension: Trestles zone `OC003`, `D1207` (Lowers),
`D1210` (Middles). Keep the label-to-spot map as a constant in the collector,
with the backbeach-match provenance in a comment.

**Base URL:**
`https://thredds.cdip.ucsd.edu/thredds/ncss/point/cdip/model/MOP_alongshore/`

**Per point, two requests (CSV):**

1. Observed-by-model day (nowcast), for the previous local day D-1, run any time
   after 16:00 local on day D (so 07Z of D is at least 8 h old) or simply the
   next morning for D-2:
   ```
   {LABEL}_nowcast.nc?var=waveHs&var=waveTp&var=waveDp&var=waveDm
     &var=waveFlagPrimary&var=waveFlagSecondary&var=waveModelInputSource
     &time_start={D-1}T08:00:00Z&time_end={D}T07:00:00Z&accept=csv
   ```
   PST is UTC-8. During PDT use T07:00Z to T06:00Z, or just compute the local
   midnight bounds with zoneinfo. This returns 24 rows, about 2.3 KB without the
   input-source column. That column adds about 130 B per row as returned (it's padded
   with `_`; strip the trailing underscores before storing).
2. Forecast as issued (WW3), whole window:
   ```
   {LABEL}_forecast.nc?var=waveHs&var=waveTp&var=waveDp&var=waveDm
     &var=waveFlagPrimary&temporal=all&accept=csv
   ```
   This returns 80 rows at 3-hourly steps, about 7 KB. Store only rows with time ≥ the run time
   if you want "issued forecast" without the 3-day lookback.

**Once per run (any one point):**
- `https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/OC337_forecast.nc.das`.
  Parse `date_created` (forecast issue time) and the `history` run
  arguments.

**The input source varies by point, so store it per point.** I tested it live:
NCSS CSV does return the string variable `waveModelInputSource`
(`.../OC337_nowcast.nc?var=waveHs&var=waveModelInputSource&time_start=2026-12-03T22:00:00Z&time_end=2026-12-04T00:00:00Z&accept=csv`
→ 200). For 2026-12-03T22–00Z it returned
`191p1-067p1-071p1:045p1-271p1-092p1` at OC337, while OC500 used
`191p1-067p1-071p1:271p1-092p1-028p1` for the same hours. So the nowcast
query above carries the column directly, and it needs no extra OPeNDAP call.

**Response format:** CSV with header
`time,station,latitude[unit="degrees_north"],longitude[unit="degrees_east"],waveHs[unit="meter"],waveTp[unit="second"],waveDp[unit="degreeT"],waveDm[unit="degreeT"],waveFlagPrimary,waveFlagSecondary[,waveModelInputSource]`.
`waveDm` is `NaN` at type-2 points. Parse with `csv.reader`; there's no netCDF
dependency.

**Fields to store (per point):**
```json
"cdip_mop": {
  "status": "ok",
  "source": "CDIP MOP v1.1 alongshore, THREDDS NCSS",
  "attribution": "Data courtesy of CDIP, Scripps Institution of Oceanography (https://cdip.ucsd.edu/)",
  "label": "model-as-truth: modeled Hs at 10 m depth, not surf face height",
  "forecast_issued": "2026-12-04T01:08:27Z",
  "points": {
    "OC337": {
      "spot": "Crystal Cove", "lat": 33.57205, "lon": -117.84492,
      "depth_m": 10.0, "shore_normal": 215.6, "shore_type": 1,
      "nowcast": [["2026-12-03T08:00Z", 1.251, 11.1, 232.7, 229.5, 1, 0, "191p1-067p1-071p1:271p1-092p1-028p1"], ...],
      "forecast": [["2026-12-04T03:00Z", 0.647, 13.3, 209.2, 219.3, 1], ...]
    }
  }
}
```
Row order: time, Hs (m, 3 dp), Tp (s, 1 dp), Dp (°, 1 dp), Dm (° or null),
flag1, flag2 [, input source]. Store meters, not feet.

**Expected daily payload:** measured from live responses this session, the raw CSV for 8
points × (nowcast day + forecast) totals 74.5 KB. Converted to rows and
JSON-encoded for the 5 core points it's about **19 KB compact or about 39 KB at the
collector's `indent=1`**. Storing the stripped input-source string on every nowcast hour adds about 1 KB per point
per day, so about 5 KB for the core five. With the Trestles extension (8 points) it's about 62 KB/day at
`indent=1`. That's roughly 14–23 MB/year in the repo. If that's too much, write
rows as compact single-line arrays.

**Request budget:** 10 NCSS calls plus 1 OPeNDAP `.das` call per day, each under 0.6 s.
Send the collector's existing User-Agent and space calls about 0.2 s apart.

**Errors:** a 404 "FileNotFound" means a bad label. A timeout or 5xx means record
`{"status":"error"}` per the collector's convention. Because the nowcast keeps
history, add a later backfill pass for missed days rather than leaving holes.

**For the swell-window use case (consumer 2):** the same endpoint plus the
hindcast file (`{LABEL}_hindcast.nc` via NCSS; a single 4-hour query took
1.5 s) gives 25+ years of hourly Hs/Tp/Dp per spot. That's enough to fit per-spot
direction windows against modeled nearshore Hs. Whether the fitted windows are
private material under the Dec 3 lockdown (i.e. fitted model parameters) is
Kevin's call. Flag that before building it into the public repo.

---

## Appendix A: live query samples (trimmed)

**A1. OPeNDAP DDS** `https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/OC500_nowcast.nc.dds`
```
Dataset {
    Int32 waveTime[waveTime = 14689];
    Byte waveFlagPrimary[waveTime = 14689];
    Float32 waveHs[waveTime = 14689];
    Float32 waveTp[waveTime = 14689];
    Float32 waveTa[waveTime = 14689];
    Float32 waveDp[waveTime = 14689];
    String waveModelInputSource[waveTime = 14689];
    Float32 waveDm[waveTime = 14689];
    Float32 waveSxy[waveTime = 14689];
    Float32 waveSxx[waveTime = 14689];
    Float32 waveFrequency[waveFrequency = 20];
    Grid { Float32 waveEnergyDensity[waveTime = 14689][waveFrequency = 20]; ... }
    ... waveMeanDirection, waveA1Value, waveB1Value, waveA2Value, waveB2Value,
        waveModelBinInputCoverage (same shape)
    String metaSiteLabel; Float32 metaLatitude; Float32 metaLongitude;
    Float32 metaWaterDepth; Float32 metaShoreNormal;
}
```

**A2. DAS globals** (same file, `.das`)
```
history "2026-12-04T01:14:23Z: dataset created; Net_model version 2.1. Runtime arguments: ... -s 202612031700 -h 8 ... -z nowcast ..."
title "Bulk wave parameters and directional wave spectra as predicted by the CDIP MOP version 1.1 model for the sites defined in OC500."
time_coverage_start "2025-03-31T23:30:00Z"
time_coverage_end "2026-12-04T00:30:00Z"
time_coverage_resolution "PT01H00M"
license "These data may be redistributed and used without restriction."
acknowledgment "CDIP is primarily supported by the U.S. Army Corps of Engineers (USACE)."
```
Forecast DAS: `-s 202612010000 -h 240 -g 3 ... -i WW3_forecast.INPUT -z forecast`, coverage 2026-11-30T23:30Z → 2026-12-10T23:30Z.
Hindcast DAS: coverage 1999-12-31T23:30Z → 2025-03-31T23:30Z, 221,328 records.

**A3. OPeNDAP ASCII slice, last 13 nowcast hours**
`https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/OC500_nowcast.nc.ascii?waveTime[14676:1:14688],waveHs[14676:1:14688],...`
```
waveTime[13]  1796299200, ..., 1796342400        (2026-12-03T12Z .. 2026-12-04T00Z)
waveHs[13]    1.1930693, 1.1572036, ..., 1.1511388
waveTp[13]    12.300123, 12.300123, 11.111111, ...
waveDp[13]    230.62802, 228.84409, ..., 232.51093
waveModelInputSource[13] "191p1-067p1-071p1:271p1-092p1-028p1____...", ...
```

**A4. NCSS point CSV, forecast** `https://thredds.cdip.ucsd.edu/thredds/ncss/point/cdip/model/MOP_alongshore/OC337_forecast.nc?var=waveHs&var=waveTp&var=waveDp&time_start=2026-12-04T00:00:00Z&time_end=2026-12-05T00:00:00Z&accept=csv` (HTTP 200, 800 B)
```
time,station,latitude[unit="degrees_north"],longitude[unit="degrees_east"],waveHs[unit="meter"],waveTp[unit="second"],waveDp[unit="degreeT"]
2026-12-04T00:00:00Z,OC337,33.572,-117.844,0.6400771,13.333333,209.54541
2026-12-04T03:00:00Z,OC337,33.572,-117.844,0.6469439,13.333333,209.22998
2026-12-04T09:00:00Z,OC337,33.572,-117.844,0.99984694,6.6666665,243.95865
2026-12-04T15:00:00Z,OC337,33.572,-117.844,0.8173795,18.181818,208.69135
2026-12-05T00:00:00Z,OC337,33.572,-117.844,0.73643905,18.181818,208.17543
```

**A5. NCSS point CSV, nowcast, type-2 point** `.../OC427_nowcast.nc?var=waveHs&var=waveTp&var=waveDp&var=waveDm&var=waveFlagPrimary&var=waveFlagSecondary&time_start=2026-12-03T00:00:00Z&time_end=2026-12-04T00:00:00Z&accept=csv` (HTTP 200, 2,143 B)
```
2026-12-03T00:00:00Z,OC427,33.604,-117.932,1.1538931,6.25,236.76984,NaN,1,0
2026-12-03T01:00:00Z,OC427,33.604,-117.932,1.1622674,6.25,236.76642,NaN,1,0
```

**A6. Stacked Doheny points return identical values**
```
OC113_forecast 2026-12-04T03:00Z  Hs 0.70447576  Dp 208.619
OC109_forecast 2026-12-04T03:00Z  Hs 0.70447576  Dp 208.619
```

**A7. Hindcast via NCSS** `.../OC337_hindcast.nc?var=waveHs&var=waveTp&var=waveDp&var=waveFlagPrimary&time_start=2005-01-10T00:00:00Z&time_end=2005-01-10T03:00:00Z&accept=csv` (HTTP 200, 458 B, 1.53 s)
```
2005-01-10T00:00:00Z,OC337,33.572,-117.844,1.0187726,5.5555553,200.14182,1
2005-01-10T03:00:00Z,OC337,33.572,-117.844,0.91061026,4.8192773,192.28194,1
```

**A8. Per-point request timings (collector dry run, 2026-12-04 ~02:10Z)**
```
OC427_nowcast 200 2143B 0.48s   OC427_forecast 200 6675B 0.24s
OC447_nowcast 200 2346B 0.49s   OC447_forecast 200 7081B 0.18s
OC515_nowcast 200 2363B 0.53s   OC515_forecast 200 7088B 0.16s
OC337_nowcast 200 2358B 0.38s   OC337_forecast 200 7128B 0.18s
OC043_nowcast 200 2358B 0.44s   OC043_forecast 200 7110B 0.23s
OC113_nowcast 200 2212B 0.43s   OC113_forecast 200 6670B 0.22s
D1207_nowcast 200 2359B 0.39s   D1207_forecast 200 7134B 0.27s
OC003_nowcast 200 2354B 0.37s   OC003_forecast 200 7138B 0.17s
```

**A9. Transect file** `https://cdip.ucsd.edu/MOP_v1.1/CA_v1.1_transect_definitions.txt` (200, 777,921 B)
```
seq   label  bb_lon      bb_lat    site_lon    site_lat  depth   normal  type
1208  D1208  -117.59430  33.38580  -117.59937  33.38048  -10.01  218.51  1
1211  OC001  -117.59620  33.38770  -117.60422  33.38367  -10.01  238.96  1
1319  OC109  -117.67350  33.45810  -117.68026  33.44505  -10.00  203.38  2
1547  OC337  -117.84230  33.57510  -117.84492  33.57205  -10.00  215.59  1
1637  OC427  -117.92920  33.60720  -117.93244  33.60420  -10.04  221.97  2
1853  OC643  -118.10180  33.72700  -118.10180  33.72700  -10.02  999.99  0
```

## Appendix B: OC500 nowcast input-set runs (QC flag = 1 throughout)

From `.../OC500_nowcast.nc?var=waveHs&var=waveFlagPrimary&var=waveFlagSecondary&temporal=all&accept=csv`
plus `.../dodsC/.../OC500_nowcast.nc.ascii?waveModelInputSource`. Excerpt of the
40 runs:
```
2025-04-01T00Z -> 2025-05-04T03Z   796h maxHs=1.90  191p1-067p1-071p1-222p1:271p1-092p1-028p1   (normal)
2025-07-16T01Z -> 2025-07-18T15Z    63h             191p1 missing (220p1 substituted for 25h)
2026-09-01T19Z -> 2026-09-17T14Z   380h maxHs=2.62  067p1-071p1-222p1:271p1-092p1-028p1          (191p1 missing; record max Hs)
2026-11-03T06Z -> 2026-11-06T07Z    74h             222p1 missing
2026-11-07T22Z -> 2026-11-21T17Z   332h maxHs=1.91  222p1 missing
2026-11-21T19Z -> 2026-12-04T00Z   294h maxHs=2.24  222p1 missing (current)
+ ~20 single-hour swaps of 271p1 -> 045p1
```
Flag counts over all 14,689 hours: `waveFlagPrimary` {1: 14689}, `waveFlagSecondary` {0: 14689}.

## Appendix C: full library match (backbeach method)

| Spot | MOP | Backbeach d | Type |
|---|---|---|---|
| Seal Beach Pier | OC660 | 81 m | 2 |
| Bolsa Chica | OC580 | 34 m | 1 |
| Huntington Cliffs | OC549 | 1,321 m (check coords) | 1 |
| Huntington Beach Pier | OC515 | 106 m | 1 |
| Magnolia Street | OC477 | 546 m (check coords) | 1 |
| River Jetties | OC463 | 38 m | 1 |
| 56th Street | OC451 | 56 m | 1 |
| 54th Street | OC450 | 96 m | 1 |
| 40th Street | OC441 | 369 m | 1 |
| 36th Street | OC438 | 202 m | 1 |
| Blackies | OC427 | 29 m | 2 |
| Newport Pier | OC425 | 30 m | 1 |
| 15th Street | OC419 | 212 m | 1 |
| The Wedge | OC381 | 170 m | 2 |
| Corona del Mar | OC376 | 58 m | 0 |
| Crystal Cove | OC337 | 30 m | 1 |
| Crescent Bay | OC285 | 122 m | 1 |
| Rockpile | OC274 | 57 m | 1 |
| Thalia Street | OC259 | 138 m | 1 |
| Agate Street | OC249 | 66 m | 1 |
| Brooks Street | OC218 | 216 m | 1 |
| Aliso Beach | OC219 | 56 m | 1 |
| Salt Creek | OC175 | 56 m | 1 |
| Doheny State Beach | OC113 (harbor-mouth proxy) | 30 m | 2 |
| Poche Beach | OC087 | 14 m | 1 |
| 204s | OC045 | 818 m | 2 |
| San Clemente Pier | OC043 | 221 m | 1 |
| T-Street | OC039 | 38 m | 1 |
| San Clemente State Beach | OC019 | 329 m | 1 |
| San Onofre (surf.js coords, likely wrong) | OC013 | 214 m | 1 |
| Cottons | OC008 | 39 m | 1 |
| Upper Trestles | OC003 | 29 m | 1 |
| Middles | D1210 | 43 m | 1 |
| Lower Trestles | D1207 | 37 m | 1 |
| Church | D1202 | 337 m | 1 |
| Old Man's (approx coords, not in surf.js) | D1177 | 50 m | 1 |

Type: 1 natural/planar (`waveDm`/`Sxx`/`Sxy` present), 0 coastal structures,
2 complex bathymetry (no `waveDm`).


## Correction (2026-12-06): Poche Beach mapping

The Poche Beach rows in the appendices above (OC087) were joined on
2026-12-04 from coordinates 33.4469,-117.6539. The current surf.js pin
(33.4412,-117.6460, set 2026-12-03 at the Poche Creek mouth, county
station S-15) joins to **OC077** by both the backbeach and transect
methods, its transect line passing about 10 m off the break
(`research/engine-upgrade-results.md`, Phase 1.3). `MOP_SPOTS` in
`server/coast.py` was changed from OC087 to OC077 on 2026-12-06. The
appendix tables stand as the record of the Dec 4 join at the old
coordinates; they are not rewritten.
