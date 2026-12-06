# Engine upgrade: results report

**Run:** 2026-12-06, live queries 18:05–18:40 UTC. Brief:
`research/ENGINE_UPGRADE_BRIEF.md`. Design input:
`research/UPGRADE_ARCHITECTURE.md` (external draft, not adopted).
**Branch:** `claude/engine-upgrade` (one commit, not pushed).
**Code:** `server/engine/` (offline, stdlib only; nothing live imports it).
**Tests:** `cd server && python3 -m unittest discover -s engine/tests -t .`
(26 tests, all passing).

Every surf number below is model-derived: the CDIP MOP nowcast
(model-as-truth at the 10 m contour) run through an uncalibrated
transform with the default `C_spot = 1.2` (a prior, not a fit). None
of it is an observation.

## Summary

1. **USGS OGC is ready, but the draft's gauge list is not.** The
   endpoint, the query and the no-key reads all work. Only one of
   the four named gauges (11078000, Santa Ana River) reports live
   discharge. The other three are real sites whose discharge records
   ended between 1978 and 1982. Active substitutes are listed in
   Phase 1.1.
2. **The draft misread the retirement's impact.** The runoff engine's
   gauges (`/api/gauges`: LA County DPW, Ventura ALERT2 and others)
   do **not** come from USGS WaterServices. Only upstream's `/api/usgs`
   stream-discharge map layer does. So the Q1 2027 retirement breaks
   a map layer and any future discharge feature. It does not break
   the runoff state.
3. **MOP spectral access works from the aggregate files**, with all
   five moment variables per band. `waveFlagPrimary` meanings were read
   from the file. The a1/b1 direction convention is verified.
4. **The landmark join agrees with `MOP_SPOTS` at 37 of 38 breaks.**
   The one real mismatch is Poche Beach: surf.js's current coordinates
   land on OC077, not OC087. I did not change any mapping.
5. **"MOP omits seas below 8 s" is half right.** The MOP v1.1 nowcast
   carries short-period energy: 89% of m0 at Blackies on Dec 4 sat
   above 0.125 Hz. What MOP leaves out is local wind generation inside
   the bight. The draft's blend, as specified, compares an offshore
   buoy's wind sea with MOP's sheltered nearshore sea and over-adds.
6. **Uncalibrated, the engine reads high.** Zone-median face ranges
   came out 1.8–2.6× the SRF midpoint (MOP-only), and higher with the
   blend. The single real check-in size band points the same way.
   With 1 usable size band, `C_spot` cannot be fitted, and I did not
   fit it. The default stays.
7. **The 9410660 residual matters only when the depth cap binds.** It
   averaged +0.27 m on Dec 4 and changed face_min by 0.15 ft on average
   (1.3 ft at most), all through the depth cap. It made no difference on
   Dec 5 or Dec 6.

---

## Phase 1: verified facts

### 1.1 USGS OGC API

| Fact | Evidence |
|---|---|
| Root redirects to v1 | `curl -I https://api.waterdata.usgs.gov/ogcapi/` → `HTTP/2 301`, `location: https://api.waterdata.usgs.gov/ogcapi/v1/` |
| v1 and v0 both list the same 40 collections, including `latest-continuous`, `continuous`, `daily`, `time-series-metadata`, `monitoring-locations` | `GET .../ogcapi/v1/collections?f=json` → 200 (same for `/v0/`) |
| No key needed for basic reads | Every request in this run was anonymous and returned 200. Response header `api-version: 1.24.0` |
| A key only raises the rate limit; over the limit the API returns 429. Pass the key as `api_key=` or the `X-Api-Key` header; limits are reported in `X-RateLimit-Limit` / `X-RateLimit-Remaining` | https://api.waterdata.usgs.gov/docs/ogcapi/keys/ (fetched this run). No rate-limit headers appeared on anonymous responses, so the anonymous limit itself is **UNVERIFIED** |
| Latest discharge query | `https://api.waterdata.usgs.gov/ogcapi/v1/collections/latest-continuous/items?f=json&monitoring_location_id=USGS-11078000&parameter_code=00060` |
| Window query | `.../collections/continuous/items?f=json&monitoring_location_id=USGS-11078000&parameter_code=00060&time=PT3H` → 12 rows at 15 min |
| Value fields | `time`, `value` (string), `unit_of_measure` `ft^3/s`, `approval_status` `Provisional`, `qualifier`, `statistic_id` `00011`, `time_series_id` |

**The four gauges** (names from `collections/monitoring-locations/items/USGS-{id}`;
series from `collections/time-series-metadata/items?monitoring_location_id=USGS-{id}`;
cross-checked against legacy `waterservices.usgs.gov/nwis/iv/?sites={id}&parameterCd=00060,00065&siteStatus=all`):

| Gauge | Verified name | Live discharge? | Latest reading |
|---|---|---|---|
| 11078000 | SANTA ANA R A SANTA ANA CA | **Yes** (15-min points, 1988 → now) | 0.00 ft³/s at 2026-12-06T18:30Z, Provisional |
| 11103500 | BALLONA C NR CULVER CITY CA | **No.** Daily discharge 1928–1978 only | none (no legacy IV series either) |
| 11103010 | LOS ANGELES R AT WILLOW ST BR AT LONG BEACH CA | **No.** Only 1974–1981 water-quality dailies; no discharge series at all | none |
| 11013500 | TIJUANA R NR NESTOR CA | **No.** Daily discharge 1936–1982 only | none |

The draft calls 11103500 and 11103010 "confirmed" from their gauge pages.
The pages exist; the sites are not live.

**Active substitutes** (live `latest-continuous` 00060 found by bbox
search, this run; whether they are the right drivers is a modeling
question, not checked here):

| Gauge | Name | Latest (UTC) |
|---|---|---|
| 11074000 | SANTA ANA R BL PRADO DAM CA | 532 ft³/s, 17:45 |
| 11077500 | SANTIAGO C A SANTA ANA CA | 0.00, 17:45 |
| 11046530 | SAN JUAN C AT LA NOVIA ST BR AT SAN JUAN CAPIS CA | 3.66, 18:15 |
| 11048600 | BONITA C A IRVINE CA | 1.24, 17:45 |
| 11023000 | SAN DIEGO R A FASHION VALLEY AT SAN DIEGO CA | 79.6, 18:15 |
| 11092450 | LOS ANGELES R A SEPULVEDA DAM CA (far upstream) | 77.5, 18:00 |
| 11087020 | SAN GABRIEL R AB WHITTIER NARROWS DAM CA | 21.7, 17:30 |
| 11014000 | JAMUL C NR JAMUL CA (Tijuana basin tributary) | 1.45, 17:45 |

Not live: 11103000 (LA R at Long Beach), 11105500 (Malibu C at Crater
Camp), 11013300, 11013000. **UNVERIFIED:** a live lower-LA-River,
Ballona or Tijuana-mainstem discharge source. Those channels look to be
gauged by LA County DPW and the IBWC, not USGS; I did not query either.

**The retirement's actual impact (correction to the brief and draft).**
`server.py` (upstream LA Rain, deployed as `api.larain.info`) calls
WaterServices only in `refresh_usgs()` (server.py:939), for the `/api/usgs`
stream layer that `docs/app.js` draws (`usgs-c`, "Rising:" events). The
runoff engine reads `/api/gauges`: 434 rain gauges, networks LA County
Public Works 133, Ventura ALERT2 81, San Bernardino County 69, Army Corps
49, RAWS 48, and so on, live this run. The 6 gauges labeled "USGS
Stream/Rain Station" carry `src: "vc"` and come through that county
feed, not WaterServices. So the retirement does not reach `runoff_status`.

### 1.2 MOP spectral access (aggregate files)

DDS/DAS fetched for all three files at
`https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/socal_alongshore_{nowcast,ecmwf_fc,forecast}.nc.{dds,das}` (all 200).

| File | Steps | Bands | Coverage (DAS) | `date_created` |
|---|---|---|---|---|
| nowcast | 12 hourly | 20, 0.04–0.40 Hz | 2026-12-06T05:30Z → 17:30Z | 2026-12-06T18:05:51Z (`-s 202612060600 -h 12`) |
| ecmwf_fc | 80 3-hourly | 28, 0.04–0.25 Hz | 2026-12-02T23:30Z → 12-12T23:30Z | 2026-12-06T13:37:47Z |
| forecast (WW3) | 80 3-hourly | 28, 0.04–0.25 Hz | same | 2026-12-06T15:27:26Z |

- All three hold `waveEnergyDensity`, `waveMeanDirection`, `waveA1Value`,
  `waveB1Value`, `waveA2Value`, `waveB2Value` and
  `waveModelBinInputCoverage` as `[waveTime][waveFrequency][siteCount=5529]`,
  plus `waveBandwidth` and `waveFrequencyBounds`.
- Per-site selection works through OPeNDAP ASCII, e.g.
  `socal_alongshore_nowcast.nc.ascii?waveEnergyDensity[0:1:11][0:1:19][100:1:100]`
  (one request per site; stdlib parser in `engine/net.py`).
- **`waveFlagPrimary`** (DAS): `flag_values 1, 2, 3, 4, 9`,
  `flag_meanings "good not_evaluated questionable bad missing"`,
  `_FillValue -127`, reference UNESCO IOC Manuals and Guides 54 vol. 3.
  **`waveFlagSecondary`**: `0, 1, 2` = `unspecified insufficient_input low_energy`.
- **Direction convention, verified:** band `waveMeanDirection` =
  atan2(b1, a1) in degrees, mod 360, coming-from. Sample: OC427 nowcast
  2026-12-04T15Z, band 4: a1 −0.85504, b1 −0.51844 → 211.23°; the file
  gives 211.22966°. This is pinned in a test.
- **QC reconstruction:** 4√(Σ E·Δf) reproduces `waveHs` to a relative
  error of ≤ 1e-7 at OC427 and OC515 over all 58 hours, 2026-12-04T08Z to
  12-06T17Z. The 5% gate never came close.
- The architecture draft's "12 hourly steps × 5,529 sites × 20
  frequencies" is right for the nowcast. The forecasts have 28 bands
  that stop at 0.25 Hz, so the two products' partitions are not
  band-for-band comparable.

### 1.3 Landmark MOP join

`python3 -m engine.landmarks` loads the aggregate `meta*` arrays (5,529
sites, live), the spot coordinates from `docs/surf.js`, `MOP_SPOTS` from
`server/coast.py` (parsed with `ast`, not imported), and CDIP's transect
file `https://cdip.ucsd.edu/MOP_v1.1/CA_v1.1_transect_definitions.txt`.
It computes three matches. *Transect*: the site whose `metaShoreNormal`
line passes closest to the break, among sites the break lies 0–3 km
landward of. *Backbeach*: the method that built `MOP_SPOTS`. *Nearest*:
plain distance.

- **Backbeach agrees with `MOP_SPOTS` at 37 of 38 rows.**
- **Mismatch: Poche Beach.** `MOP_SPOTS` = OC087; backbeach and transect
  both give **OC077** (transect line 10 m off the break). Cause: surf.js
  now places Poche at 33.4412, −117.6460, while the 2026-12-04 research
  that chose OC087 used 33.4469, −117.6539. Someone needs to decide which
  coordinate is the break before the mapping changes. Not changed here.
- **Transect off by one** (backbeach agrees): Rockpile (OC273 vs OC274),
  Salt Creek (OC174 vs OC175). This is within the 100 m point spacing,
  so no action.
- **Plain nearest disagrees often** (e.g. Doheny → OC131, Seal Beach →
  OC643, the fill-normal harbor point). That confirms the earlier finding
  that nearest-site matching is the wrong method.
- Doheny stays a harbor-mouth proxy (OC106–OC129 share one site), as
  already flagged in `research/cdip-mop-access.md`.
- The draft's "Huntington Pier at OC515" and "Trestles near D1190–D1210
  (repo D1207)" both hold.

### Other verifications made along the way

- **Breaker formula.** EM 1110-2-1100 Part II-4, eq. II-4-8:
  Hb/H′0 = 0.56 (H′0/L0)^(−1/5), where H′0 is the "equivalent unrefracted
  deepwater wave height", "coefficient 0.56 determined empirically from
  laboratory and field data", cited **Komar and Gaughan (1973)**
  (https://coastalengineeringmanual.tpub.com/Part-II-Chap4/Part-II-Chap40006.htm;
  the page rendering lost some symbols). The draft's 0.39 g^(1/5)(T H0²)^(2/5)
  is the same law, since 0.56/(2π)^(1/5) = 0.388 (pinned in a test). The
  brief's "Komar & Gaughan (1972)" and the CEM's "(1973)" are the same
  paper: ICCE 13 met in 1972 and the proceedings came out in 1973.
  The original paper was not retrieved.
- **Battjes breaker index**, γ ≈ 1.06 + 0.14 ln ξ, from the Coastal Wiki
  "Breaker index" page (https://marinespecies.org/traits/wiki/Breaker_index),
  attributed to Battjes (1974). The original was not retrieved, so the
  coefficients are **UNVERIFIED at source**. The fit holds only over a
  restricted ξ range, so the engine clamps γ to [0.6, 1.2] (the clamp is
  my choice).
- **MOP wind-sea limitation.** https://cdip.ucsd.edu/m/documents/models.html,
  "Known Limitations": "The CDIP coastal wave propagation models do not
  include wind-wave generation by local winds between the ECMWF deep water
  sites and the coast." The "8 seconds and longer" sentences on that page
  describe the legacy Southern California Swell Model map product, not
  MOP v1.1 files. The nowcast's 20 bands reach 0.40 Hz and carry energy
  there.
- **CO-OPS stations** (mdapi `stations/{id}.json` and `sensors.json`):
  9410580 = NEWPORT BEACH, NEWPORT BAY ENTRANCE (prediction-only, no
  sensors listed); 9410660 = Los Angeles (water level and pressure, **no
  wind sensor**); **9410230 = La Jolla** (32.867, −117.257), with a wind
  sensor. The comment in `server/collect_archive.py` `coops()` calls
  9410230 "LA Berth 161 area". That is wrong: the archive's "wind truth"
  station sits about 90 km south of the OC spots. The collector was not
  edited (out of scope for this pass); the scorer's distance label needs
  checking.

---

## Phase 2: offline engine prototype (`server/engine/`)

| File | What it does |
|---|---|
| `net.py` | Fetch with an on-disk cache **outside the repo** (`SOCAL_ENGINE_CACHE`, default `~/.cache/socal-coast-engine`), plus an OPeNDAP ASCII parser for plain arrays, Grids and scalars |
| `mop.py` | Aggregate meta and per-site series (nowcast, ecmwf_fc, forecast); per-site nowcast and hindcast slices; `stitched()` joins the hindcast (to 2025-03-31T23Z) to the nowcast (from 2025-04-01T00Z) |
| `partition.py` | Module 1.2 peak-valley split, QC gate, roles, drop rules, fixed-band fallback |
| `transform.py` | Module 1.3 dispersion, shoaling, refraction, Komar & Gaughan, Battjes cap with tide-adjusted depth, energy combination, face_min/max/set |
| `tide.py` | CO-OPS 9410580 predictions; 9410660 observed-minus-predicted residual |
| `windsea.py` | Deficit blend, labeled `estimated: true`; NDBC `.spec` and Open-Meteo wind readers |
| `landmarks.py` | Phase 1.3 cross-check |
| `run_prototype.py` | Five core spots over the archived SRF daylight windows, plus the SRF comparison |
| `usgs.py` | Phase 4 OGC client |
| `tests/` | 26 offline tests: partition QC (pass inside 5%, fail outside, strict boundary, missing/zero `waveHs`, fill bands, report mode), splitting and energy conservation, roles, direction convention, dispersion limits, breaker-form equivalence, depth cap, face ratios, blend rules, ASCII parsing, USGS parsing |

**Where the code departs from the draft, and why:**

- **Refraction to the break.** The draft's step 2 removes refraction to
  get H0 and then feeds H0 to the breaker formula. The CEM formula takes
  H′0, the *refracted* equivalent deep-water height. Without that step,
  oblique swell breaks as if it arrived square on. The engine refracts
  deep water → break (Snell at √(g h_b), iterated) before applying the
  formula.
- **Depth cap inputs.** The draft leaves "the spot profile's depth at the
  break point" undefined. The engine uses one public prior per spot:
  `slope 0.02`, `control_depth_m 2.0` below MLLW (an uncalibrated
  order-of-magnitude bar depth), in `transform.SPOT_PROFILES`. The cap
  bound in 3–4 of 11 daylight hours on Dec 4 at low tide, and never on
  Dec 5–6.
- **Roles when no partition reaches 12.5 s.** primary_swell falls to the
  largest partition of 8 s or longer. Extras become `other_swell` or
  `other_sea`.
- **Fallback bands** (ptm5 cuts 0.08/0.125 Hz) are used only when every
  peak-valley partition is individually dropped.
- **Radiation stress:** not used in this pass. As the brief notes,
  `waveDm`/`waveSxy`/`waveSxx` exist only at shore-type-1 points. Of the
  five core spots, Blackies (OC427) is type 2; OC447, OC515, OC337 and
  OC043 are type 1.

**Wind-sea blend (Phase 2.4), as specified, and what it did.** When
Open-Meteo model wind at the spot was onshore and above 8 kt, the engine
added √(max(0, WWH² − Hs_MOP,sea²)) from NDBC 46222 (46224 for San
Clemente) as an `estimated: true` `local_wind_sea` partition. On Dec 4 it
fired in 8 of 11 daylight hours at Blackies, adding 1.3–1.65 m partitions
on top of a 0.9–1.2 m MOP spectrum. 46222 sits in the open bight and is
itself one of MOP's input buoys (CDIP 092). Its wind-wave height is not
sheltered the way the nearshore point is, so subtracting MOP's sheltered
sea from it is not a like-for-like deficit. **I consider the blend
unsafe to ship as specified.** Sample output therefore carries both
variants (`predicted` with the blend, `mop_only` without). A sheltering
factor or a nearshore buoy (CDIP 284 / NDBC 46285) would be the next
step. Wind is Open-Meteo best-match model wind (labeled as model),
because no OC wind station was verified (see 9410230 above).

**Tide variant (Phase 2.3).** The 9410660 residual (observed minus its
own predictions) averaged +0.271 m on Dec 4 (n=55 spot-hours), +0.250 m
on Dec 5 and +0.095 m on Dec 6 (partial day). The SRF headers those days
said "observed tides are 1.1 to 1.3 feet above astronomical predictions",
which is consistent in sign and similar in size. Effect on face_min:
Dec 4 mean +0.15 ft, max +1.30 ft, entirely through the depth cap (capped
hours dropped from 3–4 per spot to 0, except San Clemente 4→3). Dec 5 and
Dec 6: 0.00 ft. **The residual matters only when the cap binds.**

## Sample output: Blackies and Huntington Pier vs the SRF

Window: SRF period 1 ("TODAY"), daylight 07:00–17:00 PT, hourly MOP
nowcast at OC427 and OC515. Means over the window; tide = 9410580
predicted. Dec 6 has only 3 hours (15–17Z), because the nowcast ran to
17:30Z at run time. SRF = NWS SGX SRF "Surf Height", Orange County
Coastal Areas, from `data/archive/<date>.json`.

| Day | SRF TODAY (as issued) | Spot | MOP Hs (ft, model-as-truth) | Face, MOP-only (ft) min–max (sets) | Face, with blend (ft) | Mid ratio engine/SRF (MOP-only) |
|---|---|---|---|---|---|---|
| Dec 4 | 2 to 4 ft, sets to 5 (issued 09:59Z) | Blackies | 3.3 | 5.5–6.9 | 7.7–9.7 (sets 12.8) | 2.07 |
| | | Huntington Pier | 4.2 | 7.0–9.0 | 8.7–11.0 (sets 14.5) | 2.67 |
| Dec 5 | 2 to 4 ft, sets to 5 (08:15Z) | Blackies | 2.1 | 3.6–4.6 (6.1) | same (blend never fired) | 1.37 |
| | | Huntington Pier | 3.1 | 6.0–7.6 (10.0) | same | 2.26 |
| Dec 6 (3 h) | 2 to 4 ft, sets to 5 (09:20Z) | Blackies | 1.6 | 3.0–3.8 (5.0) | same | 1.14 |
| | | Huntington Pier | 2.6 | 5.2–6.7 (8.8) | same | 1.99 |

Zone level (median across the five core spots, the Rule 6 framing),
MOP-only: Dec 4 6.9–8.7 ft (ratio 2.60), Dec 5 5.2–6.6 (1.96), Dec 6
4.7–5.9 (1.77). Range overlap with the SRF's 2–4 ft: **0** on all three
days, at both spots and at zone level, in both variants.

Partitions for Blackies were mostly a single ~6–7 s partition from
~240° (role `wind_swell`, because Tp < 8 s). Huntington Pier showed 8–12 s
west swell with a weak 17–18 s south partition at times. The SRF remarks
said "swell from 280°" (Dec 4) and "west 270° and south 190°" (Dec 5–6).

**How to read this (descriptive only, n = 3 days, Rule 6 spirit):**
both quantities are in surf units, so ratio and overlap are allowed. No
accuracy is claimed, because neither side is truth. The engine's ordering
across days (Dec 4 > Dec 5 > Dec 6) moved while the SRF's number stayed
flat at 2–4 ft. The level gap is explained by three multiplicative
pieces: Komar & Gaughan gives Hb/Hs ≈ 1.3–1.6 for these steep short
waves, the default `C_spot = 1.2` is stacked on top, and the face_min
definition is Hs-based. Fitting `C_spot` to the SRF is ruled out
(Rule 6: the SRF ratio is "never fitted into a transfer function").
Calibration must come from check-ins.

Full per-hour output (partitions, η, residual, cap flags, blend reasons)
is written by `python3 -m engine.run_prototype` to
`~/.cache/socal-coast-engine/engine-prototype-output.json`, outside the repo.

## Phase 3: check-ins and what they gate

`data/checkins/checkins.jsonl` at this commit: **5 records**, dated
2026-12-04 (4) and 2026-12-04 local / 2026-12-05T03:52Z UTC (1).

| ts (UTC) | Spot | Size band |
|---|---|---|
| 2026-12-04T19:46Z | "Setup Test" | 2, but a **test record**, not a break |
| 2026-12-04T23:19Z | Blackies / Newport Pier | none |
| 2026-12-04T23:20Z | Blackies / Newport Pier | none |
| 2026-12-04T23:27Z | Blackies / Newport Pier | none |
| 2026-12-05T03:52Z | 54th Street (hour 19 local, Dec 4) | **1** (knee to waist, about 1–3 ft) |

**Usable Q2 size bands: 1** (one break, one day). That cannot support
fitting `C_spot` at any spot, so **no fit was attempted** and the
default 1.2 stands. Nothing was written to `~/socal-coast-private-staging/`,
because no calibration output exists. For context only (n = 1, not
evidence): the engine at OC450 for 2026-12-05T03Z reads MOP Hs 1.26 m
(9.1 s) and face 6.9–8.7 ft, against the reported 1–3 ft. That hour is
after sunset, and the record is one person's eye. The proposed Rule 7
sets the minimum sample before any fit.

Phase 3.3: `research/RULE7_PROPOSAL.md` (draft; `scoring-rules.md`
untouched).

---

## Phase 4: USGS client and patch plan

`server/engine/usgs.py`: stdlib only. `latest_discharge(ids)` returns per
gauge `{status: ok|no_live_discharge|error, time, cfs, unit, approval,
qualifier}`, with 429/5xx backoff and an optional key from `USGS_API_KEY`
or an argument. `discharge_window(id, "PT6H")` fetches a recent window.
CLI: `python3 -m engine.usgs 11078000 ...`. Errors are recorded, never
raised.

### Patch plan A: a `usgs` section in `server/collect_archive.py` (not applied)

1. Add `USGS_GAUGES = {"11078000": "Santa Ana R at Santa Ana",
   "11074000": "Santa Ana R bl Prado Dam", "11077500": "Santiago C at
   Santa Ana", "11046530": "San Juan C at La Novia", "11048600":
   "Bonita C at Irvine"}`. These are the OC outlet drivers verified live
   above. LA and San Diego gauges wait until those spots exist.
2. `def usgs():` for each gauge, GET
   `.../collections/continuous/items?f=json&monitoring_location_id=USGS-{id}&parameter_code=00060&time={D-1 local midnight}/{D local midnight}&limit=200`
   (an ISO interval, the same local-day bounds `cdip_mop` uses). Store rows
   as `[time, cfs]` plus `approval_status` once per gauge. Record
   `{"status": "no_live_discharge"}` for an empty result rather than
   raising, so a retired gauge is data, not an error.
3. Register as `"usgs": section(usgs)` beside `coops`, and bump the
   collector to v5 with a one-line `meta.note`. Archived days are not
   rewritten. Provisional values may be revised later, so archive them as
   issued and note the approval status (the same discipline as the MOP
   trailing-hour note).
4. Payload: 96 rows × 5 gauges ≈ 10 KB/day at `indent=1`. Five requests
   a day, well inside any anonymous limit. No key is needed. If one is
   added, it goes in the collector's environment, never the repo.

### Patch plan B: an own-gauge path in `server/coast.py` (not applied)

1. Do **not** route the runoff engine's rain gauges through USGS. They
   don't come from WaterServices (Phase 1.1). The live path
   (`GAUGES_API`, `runoff_status`, `pick_gauge`) stays as is, and the
   client/server parity rule is unaffected.
2. Add `USGS_OGC = "https://api.waterdata.usgs.gov/ogcapi/v1/collections/"`
   and `def discharge(gauge_ids)`, a port of `engine.usgs.latest_discharge`
   using coast.py's own `fetch_json`. Cache it in memory for 15 minutes,
   as the other sources are. Return `[]` on failure, matching the
   `gauges = []` degradation.
3. Expose it as an optional `discharge` block on the outlet spots
   (OUTLETS) in the `/api/spots` document, or behind a new endpoint.
   Either widens what `/api/spots` serves, so Kevin needs to approve it
   (Lockdown: "/api/spots serves only the buoy fields the app renders").
   No CORS change is needed.
4. Copy rules: the number is "river flow", never a water verdict. Nothing
   reads as "clean", "safe" or "all-clear".
5. Whether discharge should feed the outlook (`outlook_for`) is a
   model question for the private staging fit, not this patch.
6. Separately, the upstream `/api/usgs` map layer (app.js `usgs-c`) will
   go dark when WaterServices blacks out, which may happen any time from
   now through February 2027. The smallest fix is an OGC-backed
   replacement for that one feed. That is an upstream-file change and
   needs its own brief.

---

## UNVERIFIED (with what was tried)

- Anonymous USGS rate limit: no `X-RateLimit-*` headers came back on
  anonymous calls; the docs page doesn't state the anonymous number.
- Live discharge for lower LA River, Ballona and the Tijuana mainstem:
  USGS bbox searches found none. LA County DPW and IBWC were not queried.
- Battjes (1974) coefficients at source: only secondary sources (Coastal
  Wiki) were reached.
- Komar & Gaughan original paper text: only the CEM's statement of it
  was read (as HTML with damaged symbols).
- `control_depth_m` and `slope` per spot: priors, not measurements. Beach
  profiles (Ludka 2019 Dryad, Digital Coast lidar) were not fetched.
- Whether the SRF "Surf Height" is a face-height convention comparable
  to face_min–face_max: NWSI 10-320 defines no statistic (per Rule 6), so
  ratios here describe, they do not validate.
- Anonymous CDIP THREDDS load limits at aggregate scale: this run made
  about 40 OPeNDAP requests without throttling. The draft's report of a
  403 from a research sandbox was not reproduced from this machine.

## Conflicts with CLAUDE.md

None that changed the work. Two notes. (1) The brief puts Rule 7 in a
proposal file, and CLAUDE.md requires dated versions in
`scoring-rules.md` for adopted rules; the proposal is not adopted.
(2) The patch plans touch `/api/spots` contents, which CLAUDE.md's
Lockdown section reserves for Kevin's approval; they are written as plans
only.
