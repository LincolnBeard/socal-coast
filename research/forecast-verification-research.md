# Forecast verification: method audit, source inventory, draft Rule 6

Research run: 2026-12-05 (PST). Brief: `research/FORECAST_VERIFICATION_BRIEF.md`.
Research only: no code, scorer, collector or rules-file changes. Rule 6
below is a draft for pre-registration, not an amendment to
`research/scoring-rules.md`.

Two voices are used and labeled where it matters:

- **[Oceanographer]**: the operational wave-model landscape and how
  nearshore transformation works on this coast.
- **[Verification]**: WMO / JWGFVR practice: baselines, error
  decomposition, sampling uncertainty, sample-size discipline.

Evidence conventions. Every source claim names the page, document, API
response or archive file it came from. "Could not verify" means exactly
that. Archive facts come from the committed files
`data/archive/2026-12-03.json`, `2026-12-04.json`, `2026-12-05.json`
and `data/archive/scores.json`. Every figure carries its sample size.
Model output is labeled as model output. Significant wave height (Hs)
and surf face height are treated as different quantities throughout.

Pages that failed in this run, so nothing below rests on them:
Surfline terms of use (HTTP 403); Bidlot et al. 2002 and Gneiting &
Raftery 2007 (publisher 403s); O'Reilly et al. 2016 full text (publisher
redirect stub); the core.ac.uk PDF on Bight alongshore variability
(403); `weather.gov/sti/coastalact_nwps` (404).

---

## 1. Verification method audit

### 1.1 What the archive and scorer actually do today

Read from `server/collect_archive.py` (v3) and `server/score_archive.py`:

- **Rule 1** pairs Open-Meteo hourly total height,
  `hypot(swell_wave_height, wind_wave_height) × 3.28084`, against the
  nearest NDBC WVHT row within 45 minutes. Lead is the target local date
  minus the archive date (0–5). Persistence is the latest buoy value in
  the same file.
- **Rule 2** pairs CDIP MOP forecast rows at or after `forecast_issued`
  against nowcast rows matched on (point, timestamp). Lead is in UTC
  dates.
- **Rule 3** is a 2×2 agreement table against county postings.
- **Rule 4** describes verdicts against the day's buoy mean and max.
- **Rule 5** is registered but not computable yet.

The published `scores.json` comes from 12-03 and 12-04 only:

| Rule | Published figure | n |
|---|---|---|
| 1, lead 0 | model MAE 2.496 ft, bias −2.496 ft, RMSE 2.664 ft | 35 pairs |
| 1, lead 0 | persistence MAE 1.106 ft, bias −0.787 ft | 35 pairs |
| 1, lead 0 | skill −1.257 | 35 pairs |
| 2 | empty (255 forecast hours waiting on their nowcast day) | 0 |
| 3 | flagged and not posted: 10 | 10 break-days |
| 4 | "Skip it": mean daily mean 6.55 ft, mean daily max 8.46 ft | 10 spot-days |

### 1.2 Findings that would not survive review

**F1. The published Rule 1 lead-0 sample is hindcast, not forecast.
[Verification]** Open-Meteo's hourly series starts at 00:00 local. The
12-04 file was captured at 14:13:41Z, which is 06:13 PST
(`meta.captured_at`). All 35 published lead-0 pairs fall between 00:00
and 06:00 PST on 12-04, so every target hour was already over when the
forecast was archived. A forecast cannot be scored on hours that had
already happened when it was saved. The persistence baseline leaks the
same way: its "latest" observation, 46222 at 13:26Z, comes after most of
those target hours. The skill of −1.257 (n = 35) therefore measures
neither forecast skill nor a fair baseline, and should be withdrawn or
restated.
*Fix:* define lead from the issue time (`meta.captured_at`, or the
source's own issue time where it has one) in hours. Drop every target
earlier than issue. Persistence uses only observations at or before
issue.

**F2. Pseudo-replication inflates n. [Verification]** Four of the five
core spots share buoy 46222, so one buoy row is scored up to four times.
Blackies / Newport Pier and "Newport, low 30s" receive byte-identical
Open-Meteo series (same grid cell). Only four distinct forecast series
exist: [Blackies + Newport low 30s], [Huntington Pier], [Crystal Cove],
[San Clemente Pier]. With 12-05 added, lead 0 has 120 pairs but only 48
distinct (station, time) observations, and only one or two calendar days
behind them. Hs is strongly autocorrelated from hour to hour, so 24
hourly pairs from one day are closer to one independent sample than to
24.
*Fix:* score per buoy, deduplicate identical forecast series before
pooling, and treat the **target day** as the independence unit for
intervals and minimum samples.

**F3. No sampling uncertainty, no minimum n. [Verification]** The
JWGFVR verification pages (https://jwgfvr.github.io/forecastverification,
redirected from cawcr.gov.au) say "It is always a good idea to put some
error bounds on the verification results themselves", via "analytic,
approximate, or bootstrapping methods". The same page warns that skill
scores "can be unstable for small sample sizes"; that point is from a
summary of the page, not read verbatim.
*Fix:* attach a block-bootstrap 95% interval to every metric (resample
whole target days), and publish nothing below a pre-registered minimum
(section 3 proposes 30 distinct target days per source, lead and truth).
The outlook spec already does this for water (storm or water-year
bootstrap), so the surf rules are behind the repo's own standard.

**F4. Forecast and truth are different quantities. [Oceanographer]**
NDBC WVHT is total significant height over the whole spectrum. The
archive's own `.spec` row shows the energy sum: 46222 at
2026-12-05T13:56Z has WVHT 1.4 m, SwH 0.8 m, WWH 1.2 m, and
√(0.8² + 1.2²) = 1.44 m (one row, shown only to illustrate the
identity). Rule 1's forecast sums only the *primary* swell partition and
wind waves. Open-Meteo also offers `wave_height` (total) and
`secondary_swell_wave_height`; the second is "only available for some
models", per https://open-meteo.com/en/docs/marine-weather-api. In
mixed seas (the 12-05 SRF remarks read "Mixed west swell from 270
degrees and south swell from 190 degrees"), the primary-plus-wind sum
undercounts by construction, which pushes bias negative.
*Fix:* archive and score `wave_height`. Keep the primary-plus-wind sum
as a secondary diagnostic, because it matches what the app scores.

**F5. "Best match" is not a named, stable forecast. [Verification]** The
marine docs define it only as "the best forecast for any given location
worldwide". No selection rule is published. A verification series whose
underlying model can change without notice cannot be compared across
time. The API returns the grid-cell centre actually used ("might be a
few kilometres away from the requested coordinate", same page), and the
collector discards it.
*Fix:* archive named models (section 2.5) and the returned
`latitude`/`longitude` per spot.

**F6. Representativeness error dominates, and it is not decomposed.
[Oceanographer]** CDIP's station pages put 46222 (CDIP 092, San Pedro)
at 33.614 N, −118.314, depth 477 m, about 36 km west of Blackies. They
put 46224 (CDIP 045, Oceanside Offshore) at 33.181 N, −117.475, depth
223 m, about 30 km south-southeast of San Clemente Pier and in deep
water. Sources: https://cdip.ucsd.edu/m/products/?stn=092p1 and
https://cdip.ucsd.edu/m/products/?stn=045p1. Rule 1's truth is two deep,
offshore points, and four of the five spots are tens of kilometres from
theirs.
*Fix:* `scoring-rules.md` already says this is deliberate ("the same
truth for every forecaster"). That defence holds for *ranking*
forecasters, not for *absolute* error. Absolute numbers need the
representativeness caveat on the figure itself, and should be reported
alongside a nearshore truth where one exists (section 2.2: CDIP 284).

**F7. Missing diagnostics. [Verification]** Professional wave
verification reports more than MAE, bias and RMSE:
- correlation and scatter index (RMSE ÷ mean observed), so error
  compares across wave climates;
- an error decomposition into bias and random parts
  (MSE = bias² + error variance, or the Murphy split);
- conditional bias by observed-Hs bin, by peak direction and by peak
  period (section 4 explains why each matters here);
- a climatology baseline next to persistence. Persistence is very hard
  to beat at lead 0 and very easy at lead 5; climatology is the reverse.
  Reporting only persistence flatters long leads. CDIP's MOP hindcast
  (hourly, 2000-01-01 to 2025-03-31, per `research/cdip-mop-access.md`)
  supplies a day-of-year climatology at every MOP point with no new
  data source.

The JWGFVR page names both climatology and persistence as reference
forecasts ("it may be better to use climatology ... or persistence").
I could not read Bidlot et al. 2002 (403), so I do not cite its
metric set or its collocation window.

**F8. Rule 2 truth is not independent of Rule 1 truth.
[Oceanographer]** The archived MOP nowcast at OC427 lists its inputs as
`191p1-067p1-071p1:271p1-092p1-028p1` (`cdip_mop.points.OC427.nowcast`
in the 12-05 file), and CDIP 092 is NDBC 46222 (station page above). The
nowcast is a linear spectral transformation of the same buoys Rule 1
uses as truth. CDIP's models page (https://cdip.ucsd.edu/m/documents/models.html)
describes the nowcast as buoy-driven; that part of the page was read
only in summary. The two rules are not independent confirmations, and
any write-up that pairs them should say so.

**F9. Rule 2 lead and issue handling. [Verification]** Rule 2 leads use
UTC dates, while Rule 1 uses local dates. The 8-hour trailing revision
of the nowcast (`research/cdip-mop-access.md`, section 2) means a
nowcast day is only final once every hour in it is at least 8 hours old.
The collector's archive-date-minus-2 offset satisfies that. The
forecast rows in the archive carry no `waveModelInputSource`. The
access research saw WW3 node strings in the `forecast` product (and a
separate `ecmwf_fc` product). CDIP's models page, in its summary-only
portion, says forecasts are ECMWF-driven since May 2022, with WW3
before. **Which driver feeds the archived `forecast` product is
unresolved: the two sources disagree and the archive does not record
it.** Leads should be in hours from `forecast_issued` for both rules.

**F10. Rule 4 is all water-capped. [Verification]** Every verdict on
all three archive days is "Skip it" under the water cap (runoff dirty or
raining). The table (10 spot-days, published) says nothing about surf
judgement. It should be split by cap state, with surf-only rows starting
when the first uncapped day exists. Comparing a verdict against offshore
buoy Hs is a weak test of a verdict whose inputs include wind and tide.

**F11. Rules 3 and 5 hold up. [Verification]** Rule 3 is honestly
labeled as agreement against a lagging, partial label. Rule 5 is the
best-specified rule in the file: pre-registered competitors, a
storm-block bootstrap, and a miss-rate guardrail. The surf rules should
be brought up to Rule 5's standard.

**F12. Collection fragility. [Verification]** Open-Meteo returned
HTTP 429 on 12-03 and 12-05, so two of three archive days have no Rule 1
forecast. Open-Meteo's terms (https://open-meteo.com/en/terms) set the
free tier at 600 calls/minute, 5,000/hour and 10,000/day, per IP and
application. They warn that shared cloud hosts (Vercel, Netlify, Render,
Google Sheets are named) "may cause earlier rate-limiting". The
collector makes about 10 calls a day, so a 429 points to a shared
egress IP, not our volume. A missing day cannot be re-collected later:
an "as issued" forecast exists only if it was saved at the time. The
buoy side is different: the archive keeps a 50-row tail, about 25 hours
at 30-minute rows, so a missed day also loses that day's truth unless
it is backfilled from NDBC. I did not verify NDBC's realtime2 retention
window in this run.

### 1.3 What professional practice would add

[Verification]
1. **Lead in hours from issue**, binned (0–24 h, 24–48 h, …), with
   targets before issue excluded.
2. **Two baselines**: persistence (observations at or before issue) and
   climatology (MOP hindcast or NDBC history, same day-of-year window).
3. **Block-bootstrap 95% intervals** over target days on every
   published number.
4. **Minimum samples**: no published figure below 30 distinct target
   days per (source, lead bin, truth). Below that, publish the count
   only.
5. **Stratified diagnostics**: by station, by Hs tercile, by peak
   direction sector, by peak period. Pre-register the bins so nobody
   can pick them after seeing the results.
6. **Event scores for the decision the app actually makes**: hit rate
   and false-alarm rate for "Hs ≥ threshold" at the verdict thresholds
   already in `surf.js` / `coast.py`. This scores whether the forecast
   got the *call* right, which MAE does not capture.

---

## 2. Source inventory

Verdict key: **adopt** (collect daily now), **watch** (worth it, blocked
or premature), **skip**.

### 2.1 NWS Surf Zone Forecast (SRF, SGX)

- **What it provides.** Evidence: archived product text, plus NWS
  Instruction 10-320, June 5, 2025, read from
  https://www.weather.gov/media/directives/010_pdfs/pd01003020curr.pdf
  (37 pages, text extracted locally). The Orange County section carries
  a "TODAY" period and the next day, each with Rip Current Risk, Surf
  Height (for example "2 to 4 feet with sets to 5 feet", 12-05), water
  temperature, tides and swell remarks with directions ("Mixed west
  swell from 270 degrees and south swell from 190 degrees"). Issue times
  in the archive: 12-03 21:14Z, 12-04 09:59Z, 12-05 08:15Z. NWSI 10-320
  §2.3.3 requires "a two-day forecast", with an optional "3 to 5 Day
  Extended Forecast".
- **The quantity is undefined. [Oceanographer]** A full-text search of
  NWSI 10-320 found no definition of what "surf height" measures: no
  mention of significant height, one-third or one-tenth highest, face,
  or breaker height as a defined statistic. The instruction requires
  only that the SRF "contain wave/surf height". Its advisory examples
  speak of "breaking waves of 4 to 6 feet", which implies a breaker-face
  convention, but that is an inference. **Could not verify** any NWS or
  SGX statement of what the SRF's surf heights measure.
- **Zone geography.** The collector extracts one section, matched by
  `Orange County Coastal Areas-`. One range covers the whole county
  coast, from Seal Beach to San Clemente.
- **Parsing gaps.** These are in the existing parse, not the archive,
  which stores `section_text`. The regex
  `Surf Height\.*\s*([0-9]+(?:\s*to\s*[0-9]+)?\s*feet)` keeps "2 to 4
  feet" and drops "with sets to 5 feet". It reads only the first period,
  so the next day (lead 1) is never parsed. Because the text is stored,
  both can be re-parsed from the archive with no loss.
- **Access and terms.** api.weather.gov, no key. US government work. The
  CO-OPS disclaimer (https://tidesandcurrents.noaa.gov/disclaimers.html)
  says information on government servers is public domain unless
  annotated, and "NOS requests that attribution be given". I did not
  read an NWS-specific statement in this run.
- **Effort.** Small: a re-parser over stored text for both periods, low,
  high, sets and issue time.
- **Verdict: adopt.** This is the one published *human* forecast we can
  collect lawfully every day. Score it at zone level (Rule 6).

### 2.2 CDIP beyond the MOP points and the two buoys

- **Evidence.** https://cdip.ucsd.edu/m/stn_table/;
  https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/realtime/catalog.html;
  station pages `?stn=092p1`, `045p1`, `284p1`, `213p1`;
  https://cdip.ucsd.edu/m/documents/data_access.html.
- **The find: CDIP 284, Capistrano Beach Nearshore.** It is at
  33.44517 N, −117.68015, in **11 m** of water, NDBC id 46285
  (https://cdip.ucsd.edu/m/products/?stn=284p1). It is in the THREDDS
  realtime catalog with `rt` and `xy` files. It is an *observed*
  nearshore wave record inside our domain, between Doheny and San
  Clemente, at almost the same depth as the MOP 10 m points. It can
  ground-truth MOP at its nearest point (observation against model) and
  can be truth for south-county forecasts. Its deployment start
  ("d01") is shown, but no date is; **could not verify** how long the
  record is.
- **Other stations.** CDIP 213, San Pedro South (NDBC 46253), at 72 m,
  33.57617 N, −118.18179, is shallower and closer to the north-county
  breaks than 46222. North San Diego nearshore stations listed: 271
  Green Beach Offshore, 264 Red Beach Nearshore, 262 Leucadia
  Nearshore, 153 Del Mar Nearshore, 100 Torrey Pines Outer (stn_table).
  No Huntington or Newport station appears on the recent-observations
  table or in the realtime catalog.
- **Spectral products.** Realtime `_rt.nc` files contain "wave spectra
  and wave parameters" (data_access page). The MOP files' `a1, b1, a2,
  b2` directional moments are verified in `research/cdip-mop-access.md`.
  The buoy `rt` variable names were **not verified** in this run.
- **Terms.** "CDIP data and products are freely available for public
  use, provided that they are not altered in any way", with a CDIP link
  on web displays (data_access page).
- **Effort.** Small for bulk Hs, Tp and Dp (THREDDS NCSS, the same
  pattern as MOP). Moderate for spectra.
- **Verdict: adopt 284 now** (bulk parameters: Hs, Tp, Dp). **Watch
  213** as a closer offshore truth for the north spots. **Watch**
  buoy spectra until a rule needs them.

### 2.3 NOAA NWPS (Nearshore Wave Prediction System)

- **Evidence.** https://polar.ncep.noaa.gov/nwps/ (page last modified
  2016) and NOMADS listings under
  https://nomads.ncep.noaa.gov/pub/data/nccf/com/nwps/prod/.
- **What it is.** "The nearshore wave model used is SWAN", with WW3
  boundaries. It is "driven by forecaster-developed wind grids produced
  in AWIPS", and runs are "triggered in real time by forecast wind grids
  prepared and submitted by the individual offices". Nearshore grid
  resolution is "1.8 km-500 m". Outputs are integral parameters,
  spectra and tracked wave systems.
- **What SGX publishes (NOMADS, 2026-12-05).** Cycles `00/` and `12/`
  under `wr.20261205/sgx/`, domains CG0–CG3. CG1 holds:
  - `nwps.t12z.cg1.sgx.grib2` (16 MB);
  - `nwps.t12z.5m_cg1_ripprob.sgx.txt`, a rip-probability product at
    5 m depth;
  - `nwps.t12z.20m_cg1_runup.sgx.txt`, a runup product at 20 m depth;
  - 2-D spectrum text files at points including `46224`, `46225`,
    `46231`, `46232`, `46242`, `46254`, `46086`.
- **Not verified:** forecast horizon, time steps inside the files, the
  CG domain resolutions for SGX, and NWPS-specific licence text.
- **Why it matters. [Oceanographer]** NWPS is a nearshore model whose
  winds a forecaster edited, so it sits *between* the human SRF and the
  global models. Scoring it beside the SRF separates "the human's winds"
  from "the human's surf call". The `spc2d_46224` file is a forecast
  *at our own truth buoy*, which is the cleanest model-against-buoy pair
  available, with no representativeness gap.
- **Effort.** Moderate. Start with the point spectrum text at 46224, a
  text format whose layout I did not verify. GRIB2 needs eccodes or
  cfgrib.
- **Verdict: watch, then adopt the 46224 point file** once one cycle's
  format and horizon are confirmed by reading a file.

### 2.4 Copernicus Marine global wave analysis and forecast

- **Evidence.**
  https://data.marine.copernicus.eu/product/GLOBAL_ANALYSISFORECAST_WAV_001_027/description
  and https://marine.copernicus.eu/user-corner/service-commitments-and-licence.
- **What it provides.** MFWAM (Météo-France), 0.083°, "daily analyses
  and 10 days forecasts", updated at 00 and 12 UTC. Variables include
  total, wind-wave, primary-swell and secondary-swell significant
  heights, periods and directions. "Data assimilation: Significant Wave
  Height (SWH)"; the page does not name altimeters. The page conflicts
  on time step ("3-hourly instantaneous" against "Hourly"); unresolved.
  The listed temporal extent ends 15 Dec 2026; **could not verify**
  whether that marks a product transition.
- **Terms.** Free of charge. Derived works allowed "for any purpose",
  with the attribution "Generated using E.U. Copernicus Marine Service
  Information" and the DOI. Licensees must "maintain such records to
  document and trace use" (§2.6). Access is behind a personal login.
- **Overlap.** Open-Meteo already serves MFWAM 0.08° (marine docs
  table).
- **Verdict: skip direct access; adopt MFWAM through Open-Meteo** with
  both attributions. A Copernicus account adds a login and
  record-keeping duties for data we can already get.

### 2.5 Open-Meteo named wave models

- **Evidence.** https://open-meteo.com/en/docs/marine-weather-api,
  `/en/terms`, `/en/pricing`, `/en/licence`.
- **Models on the page** (display names; **API model ids not shown on
  the page, could not verify**):

  | Model | Grid | Step | Horizon | Updates |
  |---|---|---|---|---|
  | MeteoFrance MFWAM | 0.08° | 3-hourly | 10 days | every 12 h |
  | ECMWF WAM | 9 km | hourly | 15 days | every 6 h |
  | ECMWF WAM 0.25 | 0.25° | 3-hourly | 15 days | every 6 h |
  | GFS Wave | 0.25° | hourly | 16 days | every 6 h |
  | GFS Wave regional | 0.16° | hourly | 16 days | every 6 h |
  | DWD GWAM | 0.25° | hourly | 174 h | every 12 h |
  | DWD EWAM | Europe only | | | |
  | ERA5-Ocean | 0.5° reanalysis | | | 5-day delay |

- **Variables.** `wave_height`, `wind_wave_height`,
  `swell_wave_height`, plus secondary and tertiary swell ("Tertiary
  components are only available for the GFS wave models"); periods,
  peak periods and directions.
- **Coast.** The page says "Accuracy at coastal areas is limited" (in
  the tides and currents note). `cell_selection` defaults to `sea`. The
  grid-cell centre used is returned.
- **Terms.** The free tier is for non-commercial use, which includes
  "non-profit websites or apps that do not have subscriptions or
  advertising"; sites with subscriptions or ads are commercial. The data
  licence is CC BY 4.0, with "a link next to any location Open-Meteo
  data are displayed", and upstream providers must be credited as well
  (marine page). Publishing a derived comparison is not addressed
  explicitly. Under CC BY it is permitted with attribution, but whether
  the app stays inside "non-commercial" is Kevin's call, and it changes
  the day the app gets a subscription or ads.
- **Effort.** Small: one more `models=` parameter, `wave_height`, and
  saving the returned coordinates. Mind the "more than 10 weather
  variables ... considered multiple API calls" rule (pricing page).
- **Verdict: adopt.** Archive ECMWF WAM 9 km, GFS Wave 0.16°, MFWAM
  0.08° and best match, each with `wave_height`, partitions and grid
  coordinates. Fix the 429 exposure first (F12).

### 2.6 SCCOOS / regional IOOS: models and HF radar

- **Evidence.** https://sccoos.org/high-frequency-radar/,
  `/models/`, `/data-access/`.
- **HF radar.** "Hourly surface current observations at 6km resolution"
  (about 100 miles offshore) and at 2 km (about 30 miles offshore).
  Access through HFRNet THREDDS (https://hfrnet-tds.ucsd.edu/thredds),
  NDBC, NCEI, and a CORDC API. **Could not verify** 2 km coverage at the
  OC shoreline.
- **Models.** The page lists WCOFS, Real-Time ROMS, COAMPS and others by
  name only. ROMS forecast and nowcast files are on SCCOOS ERDDAP. **No
  regional wave model** appears on the pages read.
- **Terms.** None stated on the pages read; **could not verify**.
- **Verdict: skip for surf verification.** Currents at 2–6 km do not
  verify breaker height. **Watch** HF radar only as a possible covariate
  for the water outlook, which is out of scope here.

### 2.7 NOAA CO-OPS observed water level and wind

- **Evidence.** CO-OPS Data API (https://api.tidesandcurrents.noaa.gov/api/prod/)
  and its metadata API, queried 2026-12-05.
- **9410580, Newport Beach, Newport Bay Entrance.** Predictions return
  for 2026-12-05: H 5.88 ft 06:21, L −0.232 ft 13:32, H 3.578 ft 19:48,
  MLLW. Observed `water_level` for the same day returned "No data was
  found. This product may not be offered at this station at the
  requested time." The metadata is contradictory: `details.json` shows
  established 1955, removed 1994, and `sensors.json` returns `null`.
  **Treat Newport as prediction-only.** Its live status is not verified.
- **Nearest observing stations.** 9410660, Los Angeles: microwave water
  level, barometric pressure, no wind. 9410230 (name not fetched in this
  run): wind, air temperature, water temperature, barometric pressure,
  microwave water level.
- **Why it matters.**
  - **Wind has no truth today.** All 300 archived NDBC rows (46222 and
    46224, 50 rows each, 12-03 to 12-05) have `wspd_ms: null`; the 12-05
    rows also show `wdir: null`. The archive saves Open-Meteo wind
    forecasts every day and can never score them. CO-OPS 9410230 is a
    candidate wind truth, though it lies south of our domain.
  - **Water-level anomaly is real and the SRF reports it.** The 12-05
    SRF headline reads "OBSERVED TIDES ARE 1.2 TO 1.3 FEET ABOVE
    ASTRONOMICAL TIDE PREDICTIONS". Observed minus predicted at 9410660
    measures that anomaly, which our predictions-only tide line cannot
    see.
- **Terms.** Public domain unless annotated; attribution requested;
  "sleep statements" between calls (disclaimers page, API page).
- **Effort.** Small (JSON API).
- **Verdict: adopt** 9410660 observed water level (anomaly) and 9410230
  wind as covariates and wind truth, labeled with their distance from
  the breaks.

### 2.8 Public per-break forecast pages (surf-forecast.com)

- **Evidence.** https://www.surf-forecast.com/pages/terms;
  https://www.surf-forecast.com/breaks/Fourtieth-Street/forecasts/latest
  (the Huntington Pier URL returned 404); robots.txt.
- **Published per break, no login.** Height in m or ft (for example
  "1.5ft (0.5m), 16s period with S swell"), swell partitions, wind,
  "Rating (10 max)", tides.
- **Terms (Meteo365 Ltd).**
  - IP includes "database rights".
  - Personal use: "print off one copy, and may download extracts ... for
    your personal reference".
  - "You must not use any part of our Content for commercial purposes
    without obtaining a licence".
  - Linking is allowed only to the home page.
  - No clause on bots or scraping was found. The acceptable-use policy
    (/pages/acceptable_use) was **not read**.
- **robots.txt.** Disallows `anthropic-ai` and others from `/breaks/*`
  except `/breaks/*/forecasts/*`.
- **Assessment.** A daily automated read, stored in a public archive
  and republished as a comparison, goes beyond "personal reference". The
  database-rights clause makes storage the issue, not the fetch. The
  robots allowance does not grant a licence.
- **Verdict: skip automated collection. Watch:** write to Meteo365 for
  a licence if a third-party model comparison is wanted. Their numbers
  are model-derived (the terms say they "gather data from a variety of
  third-party sources"), so they add less than a human forecast would.

### 2.9 Surfline (terms assessment only)

- **Terms.** https://www.surfline.com/terms-of-use returned HTTP 403 to
  this run. **Could not verify anything in Surfline's terms.**
- **robots.txt** (fetched). The generic `User-agent: *` disallows `/api`,
  `/search/`, `/syndication`, `/widgets2` and others, but not forecast
  paths. robots.txt is a crawler convention, not a licence.
- **Public content.** Not checked (same host refusal).
- **Assessment.** No collection is proposed. A compliant comparison
  might exist, such as Kevin occasionally recording a public number by
  hand for a private sanity check, but only after Kevin has read the
  current terms himself. Even then, publishing Surfline numbers next to
  ours is a separate question the terms must answer. The collector's
  standing decision not to archive Surfline is consistent with this.
- **Verdict: skip.** Revisit only after a human reads the terms.

### 2.10 Inventory summary

| Source | Verdict | Effort | What it adds |
|---|---|---|---|
| NWS SRF (re-parse) | adopt | small | the only daily human forecast |
| CDIP 284 Capistrano Nearshore | adopt | small | observed 11 m truth in-domain |
| Open-Meteo named models + `wave_height` | adopt | small | named, stable model series |
| CO-OPS 9410660 WL, 9410230 wind | adopt | small | wind truth, surge anomaly |
| NWPS SGX 46224 point | watch → adopt | moderate | forecaster-wind model at our buoy |
| CDIP 213, buoy spectra | watch | small–moderate | closer offshore truth, partitions |
| Copernicus direct | skip (use via Open-Meteo) | moderate | nothing new |
| SCCOOS models / HF radar | skip | moderate | no wave product |
| surf-forecast.com | skip (licence needed) | — | model-derived, terms bar it |
| Surfline | skip (terms unread) | — | — |

---

## 3. Draft Rule 6 (for pre-registration; not in force)

Written in the style of `research/scoring-rules.md`. It gets a date
only when Kevin pre-registers it, before any score runs.

## Rule 6: published forecasts vs the same truth (per source, per lead)

- **Forecasts.** Each source is archived daily as issued, with its own
  issue time, and scored separately. Sources are never pooled.
  - **Hs-claim sources**, whose number is significant wave height in
    open water: Open-Meteo named models (ECMWF WAM, GFS Wave, MFWAM,
    best match), using `wave_height` (total); the NWPS point forecast at
    46224 once adopted; the CDIP MOP forecast (Rule 2 already covers it
    against the nowcast; here it is also scored against observed truth).
  - **Surf-claim sources**, whose number is a surf or face-height
    estimate of undefined statistic: the NWS SRF "Surf Height" for
    Orange County Coastal Areas.
- **Issue and lead.**
  - Issue time is the source's own time where it has one (SRF
    `issuanceTime`, MOP `forecast_issued`); otherwise the archive's
    `meta.captured_at`.
  - Lead is measured from issue: in hours for hourly sources, binned
    0–24, 24–48, … h, and as period index for the SRF (period 1 =
    "TODAY", period 2 = the next named day).
  - A target hour, or an SRF period whose daylight window has begun
    before issue, is not a forecast and is excluded.
- **Truth, in tiers, never mixed in one figure.**
  - **T1, observed offshore Hs:** NDBC WVHT, 46222 (north spots and
    Crystal Cove) and 46224 (San Clemente), nearest row within 45 min.
  - **T2, observed nearshore Hs:** CDIP 284 (NDBC 46285, 11 m) for
    south-county targets, once archived.
  - **T3, modeled nearshore Hs (model-as-truth):** the MOP nowcast at
    the target's MOP point, at 10 m depth. Labeled model-as-truth
    everywhere. Its inputs include 46222 (CDIP 092), so it is not
    independent of T1.
- **Hs-claim scoring** (same measures as Rule 1). Per source, lead bin
  and truth tier:
  - n (pairs) and n_days (distinct target days);
  - MAE, bias (forecast minus observed), RMSE, correlation, and scatter
    index (RMSE ÷ mean observed), in metres, with feet as presentation;
  - baselines: persistence (truth at or before issue, held constant) and
    climatology (MOP hindcast 2000–2025 at the same point, ±15
    day-of-year window, median Hs), with skill = 1 − MAE / MAE_baseline
    against each;
  - deduplication: identical forecast series (same grid cell) count
    once. Per-buoy results are reported separately before any pooled
    figure.
- **Surf-claim scoring (the SRF). Zone level, not per break.**
  - **Why zone level.** The SRF issues one range for the whole Orange
    County coast. Assigning it to breaks would invent a precision the
    forecaster did not claim. Breaks differ in exposure by more than the
    range's width, so the zone number cannot be a per-break claim.
  - **Zone truth for a day:** for each OC core-spot MOP point (OC427,
    OC447, OC515, OC337, OC043; T3), the mean Hs over 07:00–17:00 local.
    The zone truth is the **median** across points, with the **min–max
    across points** reported beside it. A parallel T1 version uses the
    daylight mean of 46222 and 46224. **T1 and T3 are reported
    separately.**
  - **The claim parsed:** low L and high U in feet from "L to U feet",
    a single "N feet" as L = U = N, and "sets to S feet" recorded as S.
    S is **recorded, not scored in v1**: no truth here measures sets.
  - **Face height vs Hs, the central constraint.** The SRF's statistic
    is undefined (NWSI 10-320 defines none) and is in practice a
    breaker-face convention. Truth is Hs. **They are different
    quantities, and no figure in this rule may present
    SRF-minus-Hs as an "error".** Allowed, and labeled
    "units differ: surf height vs significant height":
    1. **Ratio track:** the midpoint (L+U)/2 divided by zone-truth Hs,
       in feet, reported as median and interquartile range with n_days.
       Descriptive only, never fitted into a transfer function, never
       labeled accuracy.
    2. **Discrimination:** Spearman rank correlation between the
       midpoint and zone truth across days. Does a bigger SRF number
       mean bigger water?
    3. **Change skill:** for consecutive days with both forecasts and
       truth, the share of days where the sign of the forecast's
       day-over-day change (up, flat within ±0.5 ft, down) matches the
       sign of truth's change (up, flat within ±10 %, down), against a
       climatological base rate. Change skill is unit-free.
    4. **Range consistency (diagnostic only):** the range width U − L,
       and whether the ordering of daily truth is preserved inside the
       ranges.
  - **What is not allowed.** A coverage rate ("truth fell inside 2–4 ft")
    against Hs truth is **not reported**: the range is in surf units and
    the truth is not, so coverage would be a units artifact. Coverage
    becomes reportable only with a face-height truth, and none exists in
    this archive (see "Known limits").
- **If a source states a range in Hs units** (none does today), it is
  scored with both:
  - **coverage:** the share of targets with L ≤ truth ≤ U;
  - **range miss distance:** 0 inside the range, otherwise the distance
    to the nearer edge, reported beside the mean width.

  A pre-registered interval score with a stated nominal coverage is left
  for a v2 rule: the sources do not state one, and the scoring-rule
  reference (Gneiting & Raftery 2007) could not be read in this run.
- **Minimum samples.**
  - No metric is published for a (source, lead bin, truth tier) cell
    until it holds **at least 30 distinct target days**. Below that,
    only the counts n and n_days are published.
  - Every published metric carries a **95% block-bootstrap interval**,
    resampling whole target days, 2,000 resamples, seed recorded.
  - A skill score is published only when both the source and the
    baseline meet the minimum in the same cell.
- **Honesty labels**, carried on every figure, table row and chart:
  - the source name and "model output" or "human forecast (NWS)";
  - the truth tier: "observed offshore Hs (NDBC 46222, 36 km west)",
    "observed nearshore Hs (CDIP 284, 11 m)" or "modeled Hs at 10 m
    (CDIP MOP, model-as-truth)";
  - "units differ: surf height vs significant height" on every
    surf-claim figure;
  - n, n_days, the lead bin and the interval;
  - for skill: which baseline.

  No figure says "accurate", "right" or "correct". Rankings between
  sources are stated only where their intervals do not overlap.
- **Known limits of the draft.**
  - No face-height truth exists. Breaker height is not observed by any
    archived source, and check-in size bands are private (CLAUDE.md:
    never public at any delay) and are not a calibrated instrument. The
    SRF is therefore scored for discrimination and change, never for
    absolute accuracy.
  - T1 is offshore and deep (477 m and 223 m depth). T3 shares inputs
    with T1. T2 covers the south county only.
  - Wind forecasts stay unscored until a wind truth is archived
    (CO-OPS 9410230, labeled with its distance).

---

## 4. Where the models miss on this coast, and how we would see it

Literature read in full text this run (PDFs extracted locally):

- **Crosby, O'Reilly & Guza (2016)**, "Modeling Long-Period Swell in
  Southern California: Practical Boundary Conditions from Buoy
  Observations and Global Wave Model Predictions", *J. Atmos. Oceanic
  Technol.*, August 2016, pp. 1673ff.
- **Crosby, Cornuelle, O'Reilly & Guza (2017)**, "Assimilating Global
  Wave Model Predictions and Deep-Water Wave Observations in Nearshore
  Swell Predictions", *J. Atmos. Oceanic Technol.*, August 2017,
  pp. 1823ff (doi 10.1175/JTECH-D-17-0003.1).
- **Caldwell & Aucan (2007)**, "An Empirical Method for Estimating Surf
  Heights from Deepwater Significant Wave Heights and Peak Periods in
  Coastal Zones with Narrow Shelves, Steep Bottom Slopes, and High
  Refraction", *J. Coastal Research* 23(5): 1237–1244.

Seen only as search abstracts or tables of contents, so cited only as
pointers: Pawka et al. (1984) on Channel Islands sheltering;
O'Reilly et al. (2016), *Coastal Engineering* 116: 118–132, on the
California monitoring and prediction system.

**M1. Island sheltering and directional sensitivity, the dominant
error. [Oceanographer]** Crosby et al. (2016), with no paraphrase
needed: "Directional inaccuracies of the waves specified at the
offshore boundary are believed to be the dominant source of wave model
prediction error in Southern California." Sheltering makes the
nearshore field "extremely sensitive to the offshore wave direction",
and swell transformation (0.04–0.09 Hz) "is dominated by island
sheltering, and bathymetry-controlled shoaling and refraction". At 16
nearshore buoys over 2000–2009, buoy-derived boundary conditions beat
WW3-derived ones. WW3 Hs was "biased high" at the initialization buoy
and "correspondingly high in the southern half of the model domain".
Crosby et al. (2017) found that assimilating local buoys improved
predictions at independent sites over WW3 alone. Global models at
8–25 km (Open-Meteo, section 2.5) do not resolve the islands' shadows
at the scale a break sees. The identical Blackies and Newport low 30s
series is the visible symptom.
*Detect it:* stratify Rule 1/6 error by offshore peak direction from
the NDBC `.spec` SwD (archived from 12-05), NDBC `mwd`, and MOP `waveDp`.
Pre-register sectors (for example S 170–220°, SW 220–250°, W 250–285°,
NW 285–320°). Expect conditional bias to change sign or size between
sectors, and the 46224 cell to behave differently from the 46222 cell.

**M2. Refraction over local bathymetry: alongshore variability below
the model grid. [Oceanographer]** MOP points sit 60–100 m apart on the
10 m contour (`research/cdip-mop-access.md`), with transfer
coefficients at 1° directional resolution (Crosby et al. 2016). The
core.ac.uk study of Bight alongshore variability could not be read
(403), so I do not quote its scales.
*Detect it:* the spread of MOP Hs across neighbouring points against the
spread of Open-Meteo across the same spots, per day. Wherever MOP spread
is large and Open-Meteo spread is near zero, the global model cannot
carry the break-to-break signal a local forecaster uses. T2 (CDIP 284)
against its nearest MOP point measures MOP's own refraction error with
an observation.

**M3. Wind-sea contamination. [Oceanographer]** The swell model in
Crosby et al. (2016) is limited to 0.04–0.09 Hz and "captures
approximately 60% of offshore energy flux". CDIP's models page (read in
summary) describes the nowcast swell model as periods of 8 s and longer
with no local wind-wave generation. **Could not verify** whether MOP
v1.1's 20-band nowcast adds a sea band. On 12-05 at 46222, WWH (1.2 m)
exceeded SwH (0.8 m) (one row). On mornings like that, a swell-only
nowcast misses most of the energy, and a forecaster who knows the
afternoon sea breeze has an edge.
*Detect it:* Rule 1/6 error and T3-minus-T1 differences against the
`.spec` wind-wave share WWH/WVHT, and against observed wind once CO-OPS
9410230 is archived.

**M4. Tide-dependent breaking and reflection. [Oceanographer]** Hs
offshore does not change with tide, but breaker type and height at many
OC breaks do. Crosby et al. (2016) also report "weak, tidally modulated
coastal reflection" that "significantly increases the observed
directional spread". The 12-05 SRF carried a +1.2–1.3 ft anomaly over
predicted tides.
*Detect it:* for any score that touches breaking (verdicts, and any
future face-height truth), residuals against tide stage (9410580
predictions) and against the observed-minus-predicted anomaly (9410660).
Offshore Hs scores should show *no* tide signal; a tide signal there
would point to a data problem.

**M5. Period-dependent shoaling: Hs is not surf. [Oceanographer]**
Caldwell & Aucan (2007) build surf height from deepwater Hs *and* peak
period with a site refraction coefficient. Their trough-to-crest surf
height is measured "at the moment and location along the wave front of
highest cresting". Visual reports "nominally represent the H1/10". They
cite a "10-20% margin of error" in translating Hawaii scale to
trough-to-crest, and note that confusion between scales "added
uncertainty to the surf forecast validation". Two lessons for us: the
same Hs gives different faces at different periods, and "surf height"
statistics differ by convention and region. This is why Rule 6 refuses
to score SRF minus Hs.
*Detect it:* the Rule 6 ratio track stratified by peak period
(`.spec` SwP, MOP `waveTp`). A ratio that rises with period is shoaling
showing through.

**M6. Silent model-input loss. [Oceanographer]** MOP's QC flag stayed
"good" while an input buoy was missing for 380 hours, including the
largest event in the nowcast record (`research/cdip-mop-access.md`
§5). This is a known way for the T3 truth to fail.
*Detect it:* the nowcast input string is archived; flag and report
separately any score whose T3 input set differs from the usual set.

---

## 5. Things the brief did not ask

1. **An observed nearshore buoy exists in our domain** (CDIP 284, 11 m,
   NDBC 46285). It changes the truth story more than any new model
   would, because it is observation where we currently have only model
   (T3) or deep water (T1).
2. **Wind forecasts are archived and have no truth.** Both truth buoys
   report no wind in every archived row.
3. **Rule 1 and Rule 2 truths are coupled** through CDIP 092 = NDBC 46222
   (F8).
4. **The archive cannot say which model fed the CDIP `forecast` rows**
   (F9). Archiving the forecast's `waveModelInputSource`, or the file's
   global attributes, would settle the WW3-or-ECMWF question per day.
5. **NWPS has forecaster-edited winds**, so it can attribute human skill
   between winds and surf (section 2.3).
6. **The SRF parse drops the next day and the sets clause.** The stored
   text makes both recoverable.
7. **The Open-Meteo grid cell is returned and discarded.** Without it, a
   change of cell (or of "best match") is invisible in the record.
8. **NWSI 10-320 defines no surf-height statistic.** Any public
   comparison against NWS must say so instead of assuming one.
9. **A licensing threshold exists.** Open-Meteo's free tier ends where
   subscriptions or ads begin. If the Phase 3 account work ever adds
   either, the data terms change with it.

---

## Summary: the three findings that most change what to build next

**1. Restate Rule 1 before building anything new. The published skill
(−1.257, n = 35) scores hours that had already passed.** All 35 lead-0
pairs fell between 00:00 and 06:00 PST on 12-04. The file was captured
at 06:13 PST. Persistence used a later observation. On top of that, four
spots share one buoy and two spots share one grid cell, so 120 lead-0
pairs rest on 48 distinct observations from at most two days. The fix
is a v2 of the rules file, dated, with a restatement:
- lead in hours from issue, with past targets excluded;
- persistence from observations at or before issue;
- a climatology baseline from the MOP hindcast;
- `wave_height` instead of the primary-swell sum;
- day-block bootstrap intervals;
- no metric below 30 distinct target days.

Until then, the scoreboard should show counts, not skill. Everything in
Rule 6 inherits this machinery, so it comes first.

**2. Add an observed nearshore truth and stop the forecast side
silently changing.** CDIP 284 (Capistrano Beach Nearshore, 11 m, NDBC
46285) is an observation inside our domain, close to the MOP depth, and
it needs only the THREDDS pattern we already use. On the forecast side:
- archive Open-Meteo by named model (ECMWF WAM 9 km, GFS Wave 0.16°,
  MFWAM 0.08°) with `wave_height` and the returned grid coordinates;
- record which driver fed each CDIP forecast;
- move the collector off a shared-egress host, or retry with backoff,
  so 429s stop erasing days (two of three so far).

Every later comparison depends on this: a forecast that was never saved
can never be scored.

**3. Score the NWS forecast at zone level for discrimination and change,
never as an error against significant height.** The SRF is the one
human forecast we can collect lawfully every day, and we already store
its text. It is one range for the whole county, and its statistic is
undefined in NWSI 10-320, so a per-break "SRF error in feet" against Hs
would be a units artifact presented as a finding. Draft Rule 6 scores
it on what can be measured honestly:
- the ratio track;
- rank correlation;
- day-over-day change skill;
- all against a pre-registered zone truth, labeled "units differ".

The two other candidates fail on terms: surf-forecast.com bars
commercial reuse and claims database rights, and Surfline's terms could
not be read. Neither is collectable. The useful third party to add is
NWPS, the forecaster-wind model with a point forecast at our own 46224
buoy, once one cycle's file has been read to confirm horizon and
format.
