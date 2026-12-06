# UPGRADE_ARCHITECTURE.md: Rebuilding Waves around CDIP MOP

*Engineering blueprint for upgrading LincolnBeard/socal-coast ("Waves") from an LA–Orange County conditions map into a Malibu-to-Imperial-Beach, spot-level surf, wind and water-quality forecasting engine. Status date 2026-12-06.*

The upgrade should anchor every spot on a CDIP MOP v1.1 alongshore point, fed by one hourly precompute job that writes compact JSON the existing MapLibre PWA can read without new CORS exposure. Several premises in the brief need correcting first. The repo **already pulls MOP nowcast Hs/Tp/Dp for about 38 breaks** through THREDDS NCSS CSV, so this upgrade extends MOP use rather than introducing it ([SC: server/coast.py](https://github.com/LincolnBeard/socal-coast/blob/main/server/coast.py)). The MOP **hindcast stops at 2025-03-31**, and hourly nowcast files carry the record from there. Region-wide `socal_alongshore_*` files hold **all 5,529 SoCal sites** in one request ([CDIP catalog](https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/model/MOP_alongshore/catalog.html)). MOP already propagates offshore buoy spectra to the 10 m contour, so the engine should not re-propagate them. MOP does, however, omit locally generated wind sea ([CDIP models doc](https://cdip.ucsd.edu/m/documents/models.html)). WCOFS runs at about 4 km with no SoCal rivers, HF radar does not resolve the surf zone, and the legacy USGS waterservices API **retires in Q1 2027, during this rainy season** ([USGS](https://waterdata.usgs.gov/blog/api-waterservices-decom)). RRFS v1 replaced NAM on **November 3, 2026** while HRRR continues ([Herbie RRFS docs](https://herbie.readthedocs.io/en/latest/gallery/noaa_models/rrfs.html)). The hard constraints that shape the design are the 60 s stdlib-only Vercel functions, the rule against committing fitted parameters, the CORS allowlist, and the rule that the app never calls water "clean" or "safe." Together they force heavy NetCDF/GRIB work into a scheduled worker that keeps private model files outside the public repo.

---

## Corrections to the brief that change the design

Read these before anything else. Each one changes a module boundary or an endpoint choice.

| # | Premise in the brief | What the research found | Design consequence |
|---|---|---|---|
| C1 | MOP needs to be added | `coast.py` already calls `MOP_alongshore/{label}_nowcast.nc` via NCSS CSV with a 20-min cache and a `MOP_SPOTS` table (e.g. Blackies→OC427, Huntington Pier→OC515, Lower Trestles→D1207) ([SC: coast.py](https://github.com/LincolnBeard/socal-coast/blob/main/server/coast.py)) | Promote MOP from a sidecar field to the spine of the spot model. Keep the NCSS path as the Vercel fallback. |
| C2 | Hindcast/nowcast/forecast per L/OC/D transect | Hindcast runs **1999-12-31T23:30Z to 2025-03-31T23:30Z**; nowcast runs from 2025-03-31, hourly; WW3-driven `_forecast.nc` and ECMWF-driven `_ecmwf_fc.nc` cover about 10 days ([D0650 hindcast DAS](https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/D0650_hindcast.nc.das), [D0650 ecmwf DAS](https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/D0650_ecmwf_fc.nc.das)). There is **no aggregate hindcast**, but `socal_alongshore_{nowcast,forecast,ecmwf_fc}.nc` hold 5,529 sites ([socal DDS](https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/socal_alongshore_nowcast.nc.dds)) | Live path uses 2–3 aggregate requests per hour. Per-site hindcast files (155 MB each) are only for one-time climatology and calibration. |
| C3 | Map offshore buoy spectra + tide onto local MOP spectra | MOP is a linear spectral refraction/island-sheltering transfer of measured buoy spectra to the 10 m point. The nowcast swell model handles periods ≥ 8 s and "doesn't consider any local generation of seas" ([CDIP models doc](https://cdip.ucsd.edu/m/documents/models.html)) | Do not redo propagation. Tide enters only in the 10 m→break transform. Add a separate local wind-sea term. |
| C4 | WCOFS currents drive the plume | WCOFS is about **4 km** ROMS with a daily 72 h forecast. Its river forcing is the Columbia plus climatology for WA and Fraser rivers, with **no SoCal rivers** ([NOAA WCOFS](https://tidesandcurrents.noaa.gov/ofs/wcofs/wcofs_info.html)) | WCOFS gives ambient shelf drift only. Surf-zone transport comes from MOP `waveSxy`. |
| C5 | SCCOOS HF radar resolves the plume | HF radar constrains shelf currents but does not resolve the surf zone; nearshore gaps of 1–3 km are typical (gap width unverified) ([water-quality notes; Scripps PFM context](https://scripps.ucsd.edu/news/scripps-oceanography-researchers-unveil-user-friendly-tool-alert-beachgoers-contamination)) | Use it only for offshore plume steering (Tijuana, Santa Ana) and as a training feature. |
| C6 | USGS via waterservices | Legacy WaterServices retires in **Q1 2027**. The retirement campaign runs **Nov 2026–Feb 2027** and may include "intentional service degradation and blackouts." The replacement is `https://api.waterdata.usgs.gov/ogcapi/` ([USGS WDFN](https://waterdata.usgs.gov/blog/api-waterservices-decom)) | Upstream `api.larain.info` still calls `waterservices.usgs.gov/nwis/iv/` ([SC: server.py](https://github.com/LincolnBeard/socal-coast/blob/main/server.py)), so it will break as well. Build the OGC client in Phase 0. |
| C7 | HRRR (and NAM) wind | RRFS v1 went operational **Nov 3, 2026** and retired NAM, SREF, HREF and HiresW. **HRRR is not retired** and has no announced retirement date ([NWS webinar Q&A](https://www.weather.gov/media/wrn/calendar/RRFS_REF-Webinar%26RegistrationFormQANotes.pdf), [SCN 26-47](https://www.weather.gov/media/notification/pdf_2026/scn26-47_Retirement_of_NAM_SREF_HREF_HiresW_NAM_MOS.pdf)) | Use HRRR as primary, with a Herbie abstraction so RRFS can be swapped in. Drop NAM. |
| C8 | HRRR U/V usable as-is | HRRR U/V are **grid-relative** on a Lambert Conformal grid and must be rotated before direction classification (unverified this session, but widely documented) | Rotate in the worker and test against a known station. |
| C9 | Build Imperial Beach plume from scratch | The Scripps **Pathogen** Forecast Model (pfmweb.ucsd.edu, launched July 2025) gives 5-day shoreline sewage forecasts for Playas Tijuana, Imperial Beach, Silver Strand and Coronado. It is "still experimental," not an advisory tool, and has no documented API ([Scripps](https://scripps.ucsd.edu/news/scripps-oceanography-researchers-unveil-user-friendly-tool-alert-beachgoers-contamination), [pfmweb](https://pfmweb.ucsd.edu)) | Link out, or ingest it under an agreement. Do not compete with it at the south end. |
| C10 | Airport wind = beach wind | Fovell & Capps (2025) find HRRR verifies well against ASOS on average (R² 0.96) but overpredicts at non-ASOS sites (+1.42 m/s at SCE mesonet). A **per-station temporal std-ratio rescale** removed most bias, and naive slope scaling made things worse ([Fovell & Capps 2025](https://www.atmos.albany.edu/facstaff/rfovell/papers/2025-fovell-capps.pdf)) | Use KSNA, KLAX and KSAN as predictors, not beach truth. Correct per station. |
| C11 | Spatial scope LA–OC fits current infra | Upstream MRMS crop is **33.25–34.95°N** ([LR: README](https://github.com/pachterlab/larain/blob/main/README.md)), which cuts off nearly all of San Diego County. The surf `FLOW_BOX` is lat 33.12–33.88, lon −118.62 to −117.22 ([SC: surf.js](https://github.com/LincolnBeard/socal-coast/blob/main/docs/surf.js)), which excludes Malibu (~34.03, −118.68) and Imperial Beach (~32.58) | The project needs its own MRMS path and a larger flow grid before Malibu or San Diego spots are meaningful. |
| C12 | Rain trigger | Code uses **0.20 in** (`RAIN_THRESHOLD_IN`), the root README says 0.25 in ([SC: README](https://github.com/LincolnBeard/socal-coast/blob/main/README.md)), and county convention is 0.1 in/72 h (unverified) | Reconcile copy, and treat the rule as a baseline only, never as the model. |

The following items are **marked UNVERIFIED** throughout this document and must be checked before code depends on them: all USGS gauge names and real-time status (11078000, 11103500, 11103010, 11013500 and the extras); CO-OPS station siting and wind availability; ASOS metadata; landmark MOP IDs for Malibu, Huntington and Trestles (including the existing `MOP_SPOTS` values); breaker-formula coefficients (Komar–Gaudette, Weggel); the `waveFlagPrimary` meanings and the a1/b1 direction convention; the HRRR rotation constants; and the RRFS hourly-file cadence.

---

## Current state: three tiers, request-driven, no scheduler

**Waves is a no-build static PWA on GitHub Pages plus a stdlib-only Python engine on Vercel, and it depends on upstream LA Rain's hosted server for rain and gauges.** The frontend in `docs/` is plain JS with MapLibre GL 5.24.1 from unpkg and OpenFreeMap styles. `surf.js` (2,604 lines) holds all surf logic as an IIFE layered over upstream `app.js`, and it reaches the map through `window.__socalMap` ([SC: CLAUDE.md](https://github.com/LincolnBeard/socal-coast/blob/main/CLAUDE.md)). `server/coast.py` (992 lines) is "the engine. All fetching, parsing, scoring, and the runoff model. No HTTP code." Vercel functions in `server/api/*.py` (spots, grid, health, icon, county, outlooks, mop, feedback, checkin, count) wrap it with `BaseHTTPRequestHandler`, in-memory caches of 10–30 minutes, `s-maxage` headers and stale-on-error. `vercel.json` sets `maxDuration: 60` ([SC: server/README.md](https://github.com/LincolnBeard/socal-coast/blob/main/server/README.md), [SC: vercel.json](https://github.com/LincolnBeard/socal-coast/blob/main/server/vercel.json)).

**There is no cron and no `.github/` directory.** Fetching happens when visitors make requests. The browser calls Open-Meteo, CO-OPS 9410580 and NWS directly, and calls `SOCAL_API` (`socal-coast-api.vercel.app`) for buoys, MOP, outlooks and the 9×6 offshore grid. Rain gauges, MRMS frames and USGS come only from `https://api.larain.info`, through `GAUGES_API` in `coast.py` and `window.LARAIN_API` in `config.js` ([SC: config.js](https://github.com/LincolnBeard/socal-coast/blob/main/docs/config.js)). The README's own top open item is "Own rain data path, replacing the temporary use of the upstream API" ([SC: README](https://github.com/LincolnBeard/socal-coast/blob/main/README.md)). If that feed fails, `gauges = []` and every spot's runoff state becomes "unknown." The daily verification archive (`collect_archive.py` v4, which already snapshots NDBC 46285, CO-OPS 9410660 and 9410230, and CDIP MOP) runs on the owner's machine. The storm ledger is written back to the repo from Vercel through the GitHub Contents API, at most once per minute ([SC: collect_archive.py](https://github.com/LincolnBeard/socal-coast/blob/main/server/collect_archive.py)).

**The runoff engine is a threshold rule implemented twice.** It is "dirty" if the wettest of the 3 nearest gauges shows ≥0.20 in storm total, "raining" if 1 h ≥0.02 in, and otherwise reports `hours_left = 72 − dry_hours`. `runoffStatus` in `surf.js` and `runoff_status` in `coast.py` "must produce identical states for the same inputs." A water cap (`WATER_CAP_SCORE = 20`) forces "Skip it." A private Kaplan-Meier "runoff outlook" loads fitted parameters from `outlook_params.json` or environment variables that are never committed ([SC: CLAUDE.md](https://github.com/LincolnBeard/socal-coast/blob/main/CLAUDE.md)). The BeachWatch backtest already showed that "the flat 72 hour rule fails" at outlet breaks (River Jetties, Salt Creek, Aliso, Poche, Doheny, San Onofre, Cottons) ([SC: surf.js](https://github.com/LincolnBeard/socal-coast/blob/main/docs/surf.js)).

The following project rules carry into every module below ([SC: CLAUDE.md](https://github.com/LincolnBeard/socal-coast/blob/main/CLAUDE.md)):

- **No private material in the public repo.** That covers fitted parameters, the joined BeachWatch dataset and its successors, feedback exports and tokens.
- **CORS stays an allowlist** (`https://lincolnbeard.github.io`, `null`). Do not widen it without the owner's approval.
- **Water copy never asserts "clean," "safe" or "all-clear."** Verdicts stay exactly "Good to go / Pick your window / Skip it."
- **Archived days are never rewritten.** Scoring changes get a new dated version.
- **Every asset change bumps `?v=N`,** and every deploy bumps the `sw.js` `CACHE` name.
- **Licensing is split.** Upstream portions are BSD-2; the fork's additions are "All rights reserved" ([SC: NOTICE](https://github.com/LincolnBeard/socal-coast/blob/main/NOTICE)).

Station IDs are also duplicated across `coast.py`, `surf.js`, `collect_archive.py` and `api/grid.py`. The grid "Must match FLOW_BOX / FLOW_NX / FLOW_NY in docs/surf.js."

---

## Target architecture: one hourly worker, static JSON, thin Vercel fallback

**Move all NetCDF, GRIB and model inference into a scheduled worker. The worker publishes versioned JSON under the Pages origin, and Vercel stays a stdlib fallback that cannot exceed 60 s.** This follows the repo's "repo is the receipt book" pattern of committed JSON. It also removes the per-visitor fan-out that has already caused Open-Meteo 429s (an archive commit is labeled "openmeteo 429"), and it retires `api.larain.info` as a dependency.

```mermaid
flowchart LR
  subgraph Sources
    CDIP[CDIP THREDDS<br/>socal_alongshore_nowcast/ecmwf_fc/forecast.nc<br/>realtime {stn}p1_rt.nc]
    NDBC[NDBC 46222/46224/46086/46285]
    COOPS[CO-OPS 9410580/9410660/9410230<br/>+9410840/9410170 unverified]
    HRRR[HRRR wrfsfc via AWS byte-range<br/>RRFS-ready via Herbie]
    MRMS[MRMS QPE 01H Pass1/Pass2<br/>noaa-mrms-pds]
    USGS[USGS OGC API<br/>api.waterdata.usgs.gov/ogcapi]
    OBS[ASOS via IEM / NWS API]
    BW[BeachWatch CKAN<br/>publish.data.ca.gov]
    CTY[ocbeachinfo / sdbeachinfo / LA DPH]
    WCOFS[WCOFS / HFRNet - optional]
  end

  subgraph Worker["Private worker (GitHub Actions in private repo, or VPS)"]
    ING[ingest/*.py<br/>xarray+netCDF4, Herbie+cfgrib]
    SURF[surf/: partition + shoal/break]
    WIND[wind/: rotate + std-ratio + classify]
    WQ[wq/: features + 1-D plume + calibrated GBM]
    PRIV[(private params<br/>models/*.json)]
    PUB[publish.py<br/>schema validate + gzip]
  end

  subgraph Public
    PAGES[GitHub Pages same-origin<br/>docs/data/v2/*.json<br/>or data branch]
    VERCEL[Vercel stdlib fallback<br/>/api/spot, /api/wq read-through]
    UI[docs/surf.js + MapLibre<br/>spot sheet, WQ layer, wind chips]
  end

  Sources --> ING --> SURF & WIND & WQ
  PRIV --> WQ & WIND & SURF
  SURF & WIND & WQ --> PUB --> PAGES --> UI
  PAGES --> VERCEL --> UI
```

### Worker hosting: pick the private-repo Actions option first

The fitted water-quality model, the wind corrections and the per-spot surf calibration all count as "fitted model parameters," so the job that uses them cannot run with those files committed to the public repo. The recommended setup is a **private companion repo (e.g. `socal-coast-engine`)** that holds the worker code that uses private parameters, the joined BeachWatch training set and the model files. It runs an hourly GitHub Actions cron at minute ~17, after the MOP nowcast rebuild (the D0650 nowcast history shows a rebuild at 17:09Z ([D0650 nowcast DAS](https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/D0650_nowcast.nc.das))). The job pushes only output JSON to the public repo with a fine-grained deploy token. Actions cron is best-effort and can start minutes late, so every output carries `generated_at` and per-source `valid_at`, and the UI shows staleness.

Committing hourly into `docs/data/` on `main` redeploys Pages every hour and adds about 8,760 commits a year. Two cleaner options exist:

- **Option A, preferred for simplicity.** Publish to a dedicated `data` branch and fetch it through `raw.githubusercontent.com`. The storm ledger already reads from raw.githubusercontent.com ([SC: coast.py](https://github.com/LincolnBeard/socal-coast/blob/main/server/coast.py)).
- **Option B.** Write to object storage behind Cloudflare, with CORS restricted to the existing allowlist. This needs the owner's approval because it adds an origin.

A **small US VPS** (the upstream Hetzner pattern, 2 GB RAM, systemd timers) becomes the better host if the worker also needs 2-minute MRMS cadence or if Actions minutes run out. Upstream's `MemoryMax=1500M` note confirms that GRIB decoding fits in that footprint ([SC: deploy/larain.service](https://github.com/LincolnBeard/socal-coast/blob/main/deploy/larain.service)).

**Vercel stays stdlib-only and serves three roles.** `/api/spot/{id}` and `/api/wq/{beach}` read through to the published JSON with the existing cache pattern and stale-on-error, so clients that already call `SOCAL_API` keep working. The existing NCSS-CSV MOP path stays as a degraded fallback when the published JSON is older than 3 h. The feedback, check-in and count POST endpoints stay unchanged. Nothing new needs numpy in a function.

### Single source of truth for spots

Create `config/spots.json`, generated and committed publicly, since it holds no fitted values. Have `coast.py`, `surf.js`, `api/grid.py`, `collect_archive.py` and the worker all load it, and add a CI check that fails when the copies drift. Each entry looks like this:

```json
{
  "id": "hb-pier-south",
  "name": "Huntington Pier (South)",
  "county": "OC",
  "lat": 33.6545, "lon": -118.0040,
  "mop": {"primary": "OC515", "neighbors": ["OC513","OC514","OC516","OC517"], "verified": false},
  "shore_normal_override_deg": null,
  "break_type": "beach",
  "tide_station": "9410580",
  "wind_targets": ["9410580"], "wind_predictors": ["KSNA","KLGB","KSLI"],
  "wq": {"beachwatch_station_ids": [], "sources": ["santa_ana_river","talbert_marsh"], "outlet_break": true},
  "buoy_context": ["46222","46253?"]
}
```

`mop.primary` is seeded from the existing `MOP_SPOTS` table and flagged `verified:false` until the Phase 1 metadata join confirms it.

---

## Module 1: MOP spectra become spot-level surf face height

### 1.1 Data access (verified endpoints and variables)

**Live path.** Each hour, request `https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/socal_alongshore_nowcast.nc` (12 hourly steps × 5,529 sites × 20 frequencies) and `socal_alongshore_ecmwf_fc.nc`, which is ECMWF HRES-WAM driven with a 240 h horizon and is CDIP's primary forecast since May 2022. Fetch `socal_alongshore_forecast.nc` (WW3-driven) too, as a second ensemble member ([CDIP catalog](https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/model/MOP_alongshore/catalog.html), [CDIP models doc](https://cdip.ucsd.edu/m/documents/models.html)). Subset with xarray `isel` on `siteCount`, keeping only the roughly 300–600 sites inside ±10 neighbors of configured spots. Bulk variables are indexed [time, site] and spectral variables [time, freq, site] ([socal DDS](https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/socal_alongshore_nowcast.nc.dds)).

| Variable | Units | Use |
|---|---|---|
| `waveHs`, `waveTp`, `waveTa`, `waveDp` | m, s, s, °T coming-from | bulk display, QC check |
| `waveDm` ("bulk Sxy wave direction"), `waveSxy`, `waveSxx` | °T, m², m² (normalized by ρg) | longshore current (Module 2) |
| `waveFrequency`, `waveBandwidth` | Hz | spectral integration |
| `waveEnergyDensity` | m² s | partitioning |
| `waveMeanDirection`, `waveA1Value`, `waveB1Value`, `waveA2Value`, `waveB2Value` | °T, unitless | partition direction and spread |
| `waveFlagPrimary`, `waveModelBinInputCoverage`, `waveModelInputSource` | — | QC, degraded-buoy detection |
| `metaSiteLabel`, `metaLatitude`, `metaLongitude`, `metaWaterDepth`, `metaShoreNormal` | —, °, °, m, °T | spot join, shore frame |

Source: [D0650 hindcast DAS](https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/D0650_hindcast.nc.das). Timestamps fall at :30 with `waveTimeBounds`, so treat each value as an hour-centered mean. Filter on `waveFlagPrimary`; the CDIP convention is that 1 means good, but read `flag_meanings` before relying on it (UNVERIFIED). Ludka et al. note that output "is sometimes degraded by buoy malfunctions" ([Ludka et al. 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6715754)).

**Offline path.** Per-site `{ID}_hindcast.nc` covers 2000–2025-03-31. Stitch the hindcast to the nowcast at 2025-03-31T23:30Z for continuous calibration series. The repo's `build_climatology.py` already computes hindcast medians, so extend it rather than replacing it.

**Landmark resolution, run once.** Load the four `meta*` arrays from the aggregate (5,529 × 5 values). Nearest-neighbor match each spot's lat/lon, preferring a site whose `metaShoreNormal` agrees with the break orientation, and write the result into `config/spots.json`. Verified anchors are **Imperial Beach D0024–D0065, Torrey Pines D0520–D0598 and Cardiff/Solana D0638–D0682** ([Ludka et al. 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6715754)). Numbering runs south to north within each county prefix, and points are spaced 100 m apart at the 10 m contour. The following are inferences that must be checked against the metadata: Trestles falls near D1190–D1210 (the repo uses D1207), Malibu Surfrider in the high L1100s (L ends at L1185), and Huntington Pier at OC515 (the repo's value). The orientation sanity check is that Imperial Beach's shore normal should come out near 260–270°.

### 1.2 Partitioning primary, secondary and wind swell

MOP supplies a 20-band 1D spectrum with four directional moments per band, not a 2D spectrum. Reconstructing 2D with MEM and running watershed partitioning (wavespectra `ptm3`, or `ptm1`/`hp01` with wind) smears bimodal seas at this resolution ([wavespectra partitioning](https://wavespectra.readthedocs.io/en/latest/partitioning.html)). **Ship 1D peak–valley partitioning first.**

For band i with energy density E_i and bandwidth Δf_i:

```
m0       = Σ E_i Δf_i ;  Hs = 4 √m0           (QC: |Hs − waveHs| / waveHs < 5%)
segments = split E(f) at local minima where E_valley < 0.5·min(E_peakL, E_peakR)
For partition p over bands B_p:
  Hs_p = 4 √(Σ_{i∈B_p} E_i Δf_i)
  Tp_p = 1 / f_peak,p
  a1̄_p = Σ a1_i E_i Δf_i / Σ E_i Δf_i ;  b1̄_p likewise
  θ_p  = atan2(b̄1_p, ā1_p)   → convert to °T coming-from (verify against waveMeanDirection)
  σ_p  = √(2(1 − √(ā1² + b̄1²)))   (circular spread, radians)
Drop partitions with Hs_p < 0.1 m or |θ_p − metaShoreNormal| > 85°.
Label: largest-energy partition with Tp ≥ 12.5 s → primary_swell;
       next → secondary_swell; Tp < 8 s (f > 0.125 Hz) → wind_swell.
```

Fallback bands follow the `ptm5`-style cuts from the research: swell < 0.08 Hz, mid 0.08–0.125 Hz, wind > 0.125 Hz. **Wind-sea gap fill.** The MOP swell nowcast covers periods ≥ 8 s only, and the CDIP models "do not include wind-wave generation by local winds" ([CDIP models doc](https://cdip.ucsd.edu/m/documents/models.html)). When the corrected local wind (Module 3) is onshore and above about 8 kt, blend in the `WWH/WWP` wind-wave fields from the nearest NDBC/CDIP nearshore buoy (already parsed in `parse_buoy`) or from Open-Meteo `wind_wave_height`. Label the result as an estimate.

### 1.3 Transform from 10 m to breaking, then to face height

Run this per partition, then combine. h₁₀ = `metaWaterDepth`, θ is measured relative to `metaShoreNormal`, and η(t) is the CO-OPS predicted tide at the spot's station, relative to MLLW, from `product=predictions&interval=h` ([CO-OPS API](https://api.tidesandcurrents.noaa.gov/api/prod/datagetter)).

```
1. Linear dispersion: ω² = g k tanh(k h); c_g = ½(ω/k)(1 + 2kh/sinh 2kh)
2. Deep-water equivalent: H0_p = Hs_p / (K_s(h₁₀,T)·K_r(h₁₀,θ))
     K_s = √(c_g0 / c_g(h₁₀)),  K_r = √(cos θ0 / cos θ₁₀),  Snell: sin θ / c = const
3. Breaking height (empirical, UNVERIFIED coefficients, check CEM EM 1110-2-1100 Part II-4):
     Hb_p = 0.39 g^{1/5} (T_p H0_p²)^{2/5}            (Komar–Gaudette 1972)
     reef/point spots: Weggel (1972) slope form instead
4. Depth-limited cap with tide-adjusted slope:
     ξ_b = m / √(H0/L0),   L0 = g T² / 2π
     γ_b = 1.06 + 0.14 ln ξ_b                          (Battjes 1974)
     h_b = Hb_p / γ_b ;  if the spot profile's depth at the break point + η(t) < h_b, then Hb_p = γ_b·(h_profile + η)
     m   = m_spot(η) — per-spot tide-dependent slope (lookup from profile; default constant)
5. Combine: Hb_tot = √(Σ Hb_p²), reporting the dominant partition's Tp, Dp
6. Face height (ft):
     face_min = 3.281 · C_spot · Hb_tot                 (Hs-based, ≈ H1/3)
     face_max = 3.281 · C_spot · 1.27 · Hb_tot          (H1/10 ≈ 1.27 Hs, Rayleigh)
     face_set = 3.281 · C_spot · 1.67 · Hb_tot          (H1/100, "occasional sets", optional)
     C_spot ∈ [1.0, 1.5] for beach breaks, higher for reefs — FIT per spot (private param)
7. Tide response: face *= R_spot(η) — per-spot multiplicative curve (e.g. reefs that fill in at high tide), private param
```

The breaker-index forms (Battjes 1974; Goda 2010; Miche) come from [Coastal Wiki](https://marinespecies.org/traits/wiki/Breaker_index). surfpy's `breaking_characteristics(period, incident_angle, deep_wave_height, beach_slope, water_depth)` is a usable open-source reference implementation of steps 2–4 ([surfpy tools.py](https://raw.githubusercontent.com/mpiannucci/surfpy/master/surfpy/tools.py)). Because no vendor publishes its transform, **`C_spot` and `R_spot` are the main levers and must be fitted.** Surfline reports that its forecasters "more than halve" the error of its raw nearshore model, which shows how much spot calibration matters ([Surfline Labs](https://medium.com/surfline-labs/surf-forecast-accuracy-b563605f104c)). Beach-slope priors can come from the Ludka 2019 Dryad profiles (`doi:10.5061/dryad.n5qb383`) for Imperial Beach, Torrey Pines and Cardiff, and from NOAA Digital Coast lidar elsewhere (slope sources UNVERIFIED beyond those cited).

Skill caveat to show in the UI: MOP skill is "high in north San Diego County" and "only fair at Imperial Beach," and it is low in the Santa Barbara Channel. Individual-event errors can be large ([Ludka et al. 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6715754)). Malibu sits near the edge of the well-sheltered domain, so give its confidence band a wider default.

### 1.4 Output: `/data/v2/spots/{id}.json` (mirrored at `/api/spot/{id}`)

```json
{
  "schema": "waves.spot.v2",
  "id": "hb-pier-south",
  "generated_at": "2026-12-06T17:20:00Z",
  "sources": {
    "mop_nowcast": {"file": "socal_alongshore_nowcast.nc", "valid_at": "2026-12-06T16:30:00Z", "site": "OC515", "flag_ok": true},
    "mop_forecast": {"file": "socal_alongshore_ecmwf_fc.nc", "cycle": "2026-12-06T00:00:00Z"},
    "tide": {"station": "9410580", "datum": "MLLW"},
    "wind": {"model": "hrrr", "cycle": "2026-12-06T16:00:00Z", "correction": "std_ratio_v1"}
  },
  "hours": [
    {
      "t": "2026-12-06T18:00:00Z",
      "surf": {"face_min_ft": 2.5, "face_max_ft": 3.5, "face_set_ft": 4.5, "confidence": "med"},
      "partitions": [
        {"role": "primary_swell", "hs_ft": 2.1, "tp_s": 15.4, "dp_deg": 265, "spread_deg": 18},
        {"role": "secondary_swell", "hs_ft": 1.0, "tp_s": 9.1, "dp_deg": 200, "spread_deg": 30},
        {"role": "wind_swell", "hs_ft": 0.6, "tp_s": 6.0, "dp_deg": 280, "estimated": true}
      ],
      "tide_ft": 3.4, "tide_trend": "falling",
      "wind": {"speed_kt": 4, "gust_kt": 7, "dir_deg": 30, "class": "offshore", "rel_deg": 12, "p_glassy": 0.35},
      "score": {"verdict": "Pick your window", "water_capped": false}
    }
  ],
  "best_windows": [{"start": "2026-12-07T14:00:00Z", "end": "2026-12-07T17:00:00Z"}],
  "notes": ["MOP omits locally generated wind seas; wind_swell is estimated."]
}
```

Write a JSON Schema file `schemas/spot.v2.json` (public), and have `publish.py` refuse to write any output that fails validation. The 5-day lever in `surf.js` (`scoreForHour`) reads `hours[]` directly, replacing the per-spot Open-Meteo marine calls. Open-Meteo stays as a fallback when `generated_at` is more than 3 h old.

---

## Module 2: replace the 72-hour clock with an hourly plume-informed exceedance model

### 2.1 Design stance

The goal is **P(Enterococcus > 104 /100 mL)** each hour at each monitored beach. The 104 figure is the AB411 single-sample standard (the regulation text was not fetched; UNVERIFIED). The model is a statistical classifier with physics-derived features, which is the hybrid the research recommends. Pure physics would need source concentrations no one measures, and pure regression ignores transport. The benchmark is the California NowCast: summer 2017 mean sensitivity/specificity was **0.46/0.86 versus 0.10/0.95** for the persistence "current method," and acceptance requires sensitivity ≥ 0.30 and ≥ 0.10 above current, with specificity ≥ min(0.85, current) ([CA WQMC SWIM deck](https://mywaterquality.ca.gov/monitoring_council/swim_workgroup/docs/southern_beaches/socalfeb19ppt1.pdf)). Searcy et al. found that "one-size-fits-all model isn't feasible, even for nearby beaches" and that rainfall appeared in nearly every model ([PubMed 29975890](https://www.pubmed.gov/29975890/)). Expect per-beach or per-cluster models.

### 2.2 Inputs and verified access

| Input | Endpoint / ID | Notes |
|---|---|---|
| Discharge | `https://api.waterdata.usgs.gov/ogcapi/…/collections/continuous/items?monitoring_location_id=USGS-{id}&parameter_code=00060` (path version v0/v1 and API-key header UNVERIFIED) | 11078000 Santa Ana R. at Santa Ana; 11103500 Ballona Cr. nr Culver City; 11103010 LA R. at Long Beach; 11013500 Tijuana R. nr Nestor. **All names/status UNVERIFIED.** Candidates: 11105500 Malibu Cr., 11046530 San Juan Cr., 11023000 San Diego R. Gauge pages confirmed for 11103500 and 11103010 ([USGS](https://waterdata.usgs.gov/monitoring-location/11103500)). LA County DPW gauges cover channels USGS does not gauge ([LACDPW](https://dpw.lacounty.gov/wrd/runoff/)) |
| Rain | MRMS `MultiSensor_QPE_01H_Pass2_00.00` (≈120 min latency, 99% gauges), `…Pass1` (≈60 min), `RadarOnly_QPE_01H_00.00` from `noaa-mrms-pds` | Pass details from [Planetary Computer](https://planetarycomputer.microsoft.com/api/stac/v1/collections/noaa-mrms-qpe-1h-pass2), which also hosts a COG archive from 2022-07-21. Product names match upstream `HOURLY_PRODUCTS` ([SC: server.py](https://github.com/LincolnBeard/socal-coast/blob/main/server.py)). Use Stage IV for pre-2022 training |
| Tide | CO-OPS 9410580, 9410660, 9410230 predictions + water level (siting UNVERIFIED) | Ebb and spring–neap features |
| Surf-zone transport | MOP `waveSxy`, `waveHs`, `metaShoreNormal` per 100 m | from Module 1 cache |
| Shelf currents (optional) | WCOFS (~4 km, daily 72 h); HFRNet 6/2/1 km/500 m totals (dataset IDs UNVERIFIED) | offshore plume steering only |
| UV / insolation | HRRR `DSWRF`; EPA UV hourly (UNVERIFIED); pvlib clear-sky | solar decay |
| Labels | BeachWatch CKAN `datastore_search?resource_id=7bd961cf-abe4-433b-8033-378161237ff3` (results), stations `98e628ff-…`, advisories `d5cd6a23-…` | updated about monthly, ODC-BY ([data.gov](https://catalog.data.gov/dataset/beach-advisories-postings-and-closures-and-beach-water-quality-monitoring)) |
| Live posting | `ocbeachinfo.com` (already scraped), sdbeachinfo, LA DPH | posting overrides the model in the UI |

### 2.3 Physics features: a 1-D alongshore advection–diffusion surrogate

For each coastal cell (cells follow the MOP 100 m points, coarsened to 500 m segments between Malibu and the border, solved per littoral cell separated by headlands and harbor jetties):

```
Longshore current from MOP radiation stress (waveSxy is Sxy/ρg, units m²):
  V   ≈ − g · waveSxy / (c_d · U_rms · L_sz)          c_d ≈ 0.001–0.003
  U_rms ≈ (H_rms/2)·√(g/h̄),  H_rms = Hs/√2,  h̄ = h_b/2   (linear shallow-water, approximation)
  L_sz = h_b / m       (h_b and m from Module 1 step 4)
  Sign: rotate to a local alongshore axis y using metaShoreNormal; verify sign per segment.
Dispersion:  K_yy = α_K · H_b · L_sz / T_scale  (α_K fitted; Clark/Feddersen lineage, UNVERIFIED)
Transport:   ∂C/∂t + V ∂C/∂y = K_yy ∂²C/∂y² − k(t)·C + S(y,t)/(h̄·L_sz·Δy)
Loss:        k(t) = k_dark + k_sun·I_UV(t)·τ(turb) + u_ex / L_sz
             k_dark ≈ 0.1–0.5 /day;  u_ex ≈ 10⁻² m/s (rip-driven exchange, Hally-Rosendahl); UNVERIFIED
             τ(turb) ∈ (0,1], reduced for N hours after Q > Q_storm (post-storm turbidity)
Sources:     S_j(t) = Q_j(t − lag_j) · C_j · f_ebb,j(t)
             f_ebb = 1 + β_ebb · max(0, −dη/dt)/max|dη/dt| · range_ratio (spring–neap)
             C_j = relative source strength (dimensionless; absorbed by the classifier)
             Berm-controlled mouths (Malibu Lagoon, San Juan Cr.): gate S_j by mouth_open flag
Numerics:    upwind advection + explicit diffusion, Δt = 300 s, CFL-limited; 72 h spin-up from archive
```

The coefficients in that block are physical priors, not settled values. Treat C as a **relative tracer index**, not as MPN. The classifier learns the mapping. The Scripps PFM uses the same input families (winds, tides, offshore currents, waves and river flow), which supports the approach ([Scripps](https://scripps.ucsd.edu/news/scripps-oceanography-researchers-unveil-user-friendly-tool-alert-beachgoers-contamination)). For Imperial Beach and Coronado, Tijuana flow (11013500, UNVERIFIED) together with wave direction is the dominant covariate. Show a PFM link rather than an in-house number there until a data agreement allows ingesting PFM output as a feature.

### 2.4 Classifier

The feature vector at beach b, hour t:

- **Rain:** MRMS watershed-mean accumulations for 1, 3, 6, 12, 24, 48 and 72 h, plus 7-day antecedent, and hours since the last ≥0.1 in hour.
- **Discharge:** Q / Q_baseflow, plus hours since the discharge-recession threshold was crossed.
- **Plume:** the plume tracer index C_b(t) and its 6 h maximum.
- **Tide:** η, dη/dt, and the daily range.
- **Waves:** Hs and the sign of the Sxy direction.
- **Solar:** cumulative UV over 6 and 24 h, and an `is_night` flag.
- **Seasonal:** day of year.
- **Persistence:** the last sample result and its age in hours, timestamped by **sample time, not post time**, to prevent leakage.

The model is a regularized logistic regression first. A gradient-boosted model with monotonic constraints on rain, discharge and C comes second, and the GBM must beat the logistic model on held-out seasons to ship, since Searcy & Boehm found tree models did not consistently beat tuned regression on small data (UNVERIFIED citation details). Calibrate with isotonic regression per beach cluster.

### 2.5 Output: `/data/v2/wq/{beach}.json` (mirrored at `/api/wq/{beach}`)

```json
{
  "schema": "waves.wq.v2",
  "beach": "huntington-state-beach-santa-ana-river",
  "generated_at": "2026-12-06T17:20:00Z",
  "standard": {"indicator": "Enterococcus", "threshold_per_100ml": 104},
  "posting": {"source": "ochca", "status": "advisory", "since": "2026-12-05T20:00:00Z"},
  "last_sample": {"value": 52, "sampled_at": "2026-12-04T15:10:00Z", "age_h": 50},
  "hours": [
    {"t": "2026-12-06T18:00:00Z", "p_exceed": 0.41, "band": "elevated",
     "drivers": ["river_flow", "ebb_tide", "low_sun"]}
  ],
  "model": {"version": "wq-2026.12-a", "skill_summary_url": "/data/v2/wq/skill.json"},
  "copy": {"headline": "Elevated bacteria risk from river runoff", "never_say": ["clean","safe","all-clear"]},
  "disclaimer": "Model estimate. County postings take precedence."
}
```

The public JSON exposes `p_exceed`, the band and **driver names only**. It never exposes coefficients, which keeps the fitted-parameter rule intact. The bands are `lower` (p < 0.10), `elevated` (0.10–0.30) and `high` (≥ 0.30). These reuse the repo's existing `OUTLOOK_ELEVATED_MIN = 0.10` and `OUTLOOK_HIGH = 0.30` cut points, and the cuts are retuned against the specificity target. The copy for the lowest band is "Lower modeled risk," never "clean." Any live county posting overrides the band in the UI, matching today's `waterCap(rs, posted)`.

### 2.6 Retire the parity rule

Once `/data/v2/wq` ships, `surf.js` stops computing runoff and only renders server output. The client `runoffStatus` stays as an offline-only fallback, guarded by a **golden-fixture test**: shared JSON inputs run through both engines in CI and must produce identical states. That test turns the CLAUDE.md parity convention into an enforced rule. The storm ledger moves from Vercel writes to the single worker, which removes the token-gated, race-prone write path.

---

## Module 3: HRRR wind downscaled to offshore, glassy and onshore classes

### 3.1 Access

Byte-range subset HRRR `hrrr.YYYYMMDD/conus/hrrr.tHHz.wrfsfcfFF.grib2` from `noaa-hrrr-bdp-pds` using the `.idx` inventory. The worker fetches only `UGRD:10 m above ground`, `VGRD:10 m above ground`, `GUST:surface`, `DSWRF:surface` and `LAND:surface` (inventory strings UNVERIFIED), about 2–4 MB per hour instead of about 150 MB ([Herbie HRRR docs](https://herbie.readthedocs.io/en/stable/gallery/noaa_models/hrrr.html)). Upstream `server.py` already byte-range-fetches HRRR from the same bucket, so its pattern can be reused. Run every hour to f18, and to f48 on 00/06/12/18Z (horizon UNVERIFIED). Wrap the fetch in Herbie with a `model=` switch, because RRFS (3 km, 84 h at synoptic cycles, `noaa-rrfs-ops-pds`, `rrfs.tCCz.2dfld.3km.fFFF.conus.grib2`) is the eventual replacement ([SCN 26-48](https://www.weather.gov/media/notification/pdf_2026/scn26-48_RRFS_and_REFS_Implementation.pdf), [AWS registry](https://github.com/awslabs/open-data-registry/blob/main/datasets/noaa-rrfs-ops.yaml)). Herbie notes that RRFS hourly `2dfld` files may appear only every 3 hours ([Herbie RRFS](https://herbie.readthedocs.io/en/latest/gallery/noaa_models/rrfs.html)). Verify this before relying on RRFS for hourly wind. Retrain corrections when switching cores. NBM v5.0 (hourly to 48 h, with a climatology-aided wind bias fix since May 5, 2026) is the day 1–3 blend member ([MDL NBM 5.0](https://vlab.noaa.gov/web/mdl/-/national-blend-of-models-nbm-upgraded-to-version-5.0-1)).

### 3.2 Algorithm

```
1. Cell selection: from the spot's MOP point, walk the ray along metaShoreNormal (seaward) and
   take the first HRRR cell with LAND = 0 (1–3 km offshore); also keep the nearest land cell.
   Predictor: ΔT2m(land − water) as a sea-breeze proxy.
2. Grid→earth rotation (Lambert Conformal; constants UNVERIFIED, read from GRIB):
     α = n · (λ − λ0),  n = sin(φ_tangent)
     HRRR: λ0 = −97.5°, φ_tangent ≈ 38.5°  → n ≈ 0.62; at λ = −118° α ≈ −13° (research estimated 15–20°; verify)
     u_e = u_g cos α + v_g sin α ;  v_e = −u_g sin α + v_g cos α
   Unit test: rotate a known HRRR cycle and compare direction at KLAX to the METAR.
3. Shore frame: θ_n = metaShoreNormal (seaward) or spot override.
     u_n = wind component blowing toward sea (offshore positive), u_s = alongshore component.
4. Fovell–Capps std-ratio correction, per station s, hour-of-day h, season:
     ŭ_n = μ_obs,s,h + (σ_obs,s,h / σ_fc,s,h) · (u_n,fc − μ_fc,s,h)   (same for u_s and speed)
   Fit on ≥1 year IEM ASOS + archived HRRR (Utah HRRR-Zarr or AWS).
5. Decaying-average bias term per station × lead hour (weight ≈ 0.02–0.05/day) for regime drift.
6. Regime flags: Santa Ana (HRRR 850 hPa wind from 0–90° > 15 kt, or offshore pressure gradient);
   train separate corrections per regime once data allow.
7. Map station correction to spot: target = most exposed station (pier/CO-OPS with wind) for that
   littoral cell; KSNA, KLAX and KSAN serve as predictors, not targets.
```

The std-ratio step is supported directly. In Fovell & Capps, non-ASOS observed σ averaged 1.44 m/s against a forecast σ of 2.05 m/s. Rescaling by that ratio "removed most of the mean error and bias-bias," while network-slope scaling and roughness adjustment failed ([Fovell & Capps 2025](https://www.atmos.albany.edu/facstaff/rfovell/papers/2025-fovell-capps.pdf)). KSNA sits about 8 km inland, so it sees a delayed, weaker sea breeze. Huntington and Newport should target the Balboa/9410580 sensor if it reports wind, and otherwise a KLGB/KSLI blend (all station metadata UNVERIFIED).

### 3.3 Classification

Let Δ = angdiff(θ_w, θ_n + 180°), where θ_w is the corrected wind's coming-from direction. No provider publishes numeric thresholds; surf-forecast.com defines states only qualitatively ([surf-forecast FAQ](https://www.surf-forecast.com/pages/faq)). These defaults are design choices, documented in `config/wind_classes.json`:

| Class | Rule |
|---|---|
| Glassy | speed < 3 kt and gust < 6 kt |
| Offshore (light / mod / strong) | \|Δ\| ≤ 45°; 3–10 / 10–20 / > 20 kt |
| Cross-offshore | 45° < \|Δ\| ≤ 67.5° |
| Cross-shore (side from N/S by sign of Δ) | 67.5° < \|Δ\| ≤ 112.5° |
| Cross-onshore | 112.5° < \|Δ\| ≤ 135° |
| Onshore (light < 7 kt is "fair") | \|Δ\| > 135° |
| Downgrade | gust/sustained > 1.6 or gust > 15 kt removes "glassy" |

The score uses a continuous term, `speed × cos(Δ)`, rather than hard classes. Per-spot overrides cover points and reefs whose working orientation differs from the smoothed 10 m-contour normal; Malibu First Point and La Jolla reefs are the known cases.

---

## UI changes in surf.js and the map

All changes stay vanilla JS inside the `surf.js` IIFE and keep MapLibre sources added through `window.__socalMap`.

**Data loading.** Add `loadSpotV2(id)`, which fetches `DATA_BASE + "/v2/spots/" + id + ".json"`. `DATA_BASE` is a new constant in `config.js` pointing at the same-origin or `data` branch URL, with `SOCAL_API + "/api/spot/"` as fallback. The existing per-spot Open-Meteo path is kept for when data is more than 3 h stale. Add one `index.json` manifest (spot list, `generated_at`, per-source health) so the app fetches one small file on load.

**Spot sheet.** Replace the single swell line with a face-height range bar (`face_min`–`face_max`, with the set height as a tick), a partitions table (primary, secondary, wind swell, each with ft @ s and a direction arrow), a tide sparkline with η(t), and a wind chip colored by class, plus `p_glassy` at dawn. Label the wind swell row "estimated" when blended. Show a MOP-confidence badge, and use a wider default band at Malibu and Imperial Beach.

**Water block.** Order the block as follows: the county posting (unchanged priority), then the hourly `p_exceed` band strip for 72 h, then the top drivers, then the last-sample age. Copy follows the existing rules: "Elevated bacteria risk," "Lower modeled risk," and never "clean," "safe" or "all-clear." At Imperial Beach, Silver Strand and Coronado, add "Scripps Pathogen Forecast →" linking to pfmweb.ucsd.edu, with its experimental, non-advisory status stated.

**Map layers.** Add a `geojson` line source of 500 m coastal segments colored by `p_exceed` (a WQ layer in the Layers tab), plus spot markers sized by `face_max`. Optionally add an `image` source showing the HF radar current field offshore. Extend `FLOW_BOX` and `api/grid.py` together, reading both from `config/spots.json`, to roughly lat 32.5–34.1 and lon −118.9 to −117.1. Raise `FLOW_NX/NY` to match, and check that the Open-Meteo multi-location call still fits in a single request. Expand `SPOT_LIBRARY` from Seal Beach–Church to Malibu–Imperial Beach as spots are verified.

**Housekeeping.** Bump `?v=` on every touched asset and the `sw.js` CACHE name, per the existing rules. Keep data JSON out of the service-worker cache, or make it network-first, so stale forecasts never persist.

---

## Phased roadmap

| Phase | Weeks | Scope | Exit criteria |
|---|---|---|---|
| **P0 Foundations (urgent)** | 1–2 | `config/spots.json` as single source; golden-fixture parity test; GitHub Actions CI (lint + schema + parity); **USGS OGC client** with waterservices fallback; private `socal-coast-engine` repo with a cron skeleton publishing `index.json`; reconcile the 0.20/0.25/0.1 in copy | CI green; OGC client returns discharge for all four gauges (IDs verified); hourly `index.json` arrives with < 20 min median lag |
| **P1 MOP surf engine (OC + north SD)** | 3–6 | Aggregate-file ingest; landmark join and verification of all `MOP_SPOTS`; partitioning; 10 m→break transform with default `C_spot`=1.2; `spots/{id}.json`; spot-sheet UI | Hs QC within 5% of `waveHs`; MOP Hs vs NDBC 46222/46224 and CDIP 284 (NDBC 46285) bias reported; face-height MAE vs check-ins logged under a new pre-registered scoring version |
| **P2 Wind** | 5–8 | HRRR byte-range ingest + rotation test; 1 yr IEM backfill; std-ratio per station × hour; classes; NBM blend for days 2–3 | Shore-normal u_n MAE improves ≥ 20% over raw HRRR at verification stations; dawn glassy/offshore hit rate reported |
| **P3 Water quality v1 (OC + LA)** | 6–12 | Own MRMS watershed accumulations (retire `api.larain.info` gauges); BeachWatch label join (private); logistic baseline; wq JSON + UI; storm ledger moved to worker | Meets NowCast acceptance on ≥ 60% of modeled beaches in time-split backtest; beats the 72 h rule's sensitivity at equal specificity |
| **P4 Plume physics + south/north expansion** | 12–20 | 1-D advection–diffusion tracer; ebb/berm features; Malibu (L-range) and San Diego (D-range) spots; PFM link/feature at IB; FLOW_BOX extension | Tracer feature adds ≥ 0.02 AUC or ≥ 0.05 sensitivity at fixed specificity; Malibu/IB spots live with confidence badges |
| **P5 Ensembles + calibration** | 20+ | ECMWF vs WW3 MOP spread; `C_spot`/`R_spot` fitted from observations; GBM wind residuals; RRFS swap test | Calibrated surf intervals (≈80% of observations inside min–max); RRFS parallel run evaluated |

P0's USGS work cannot wait. The retirement campaign is already under way and overlaps the wet season, when the water-quality model matters most ([USGS WDFN](https://waterdata.usgs.gov/blog/api-waterservices-decom)).

---

## Validation and acceptance

**Follow the repo's pre-registration discipline.** `research/scoring-rules.md` already versions its scoring rules by date, and `score_archive.py` scores only committed archive files offline ([SC: score_archive.py](https://github.com/LincolnBeard/socal-coast/blob/main/server/score_archive.py)). Each module adds a dated scoring version before its first backtest, and the archive collector gains the new v2 outputs so live skill accrues without rewriting history.

**Surf.** Hindcast backtest (2000–2025) compares MOP-derived Hs at points nearest the NDBC/CDIP nearshore buoys against the buoys, which separates MOP error from transform error. Face height is scored against `data/checkins/checkins.jsonl` and any obtainable cam or observer reports, using MAE in feet and the coverage of the min–max interval. Surfline's "less than 1 ft of error out at six days" at HB Pier (human-adjusted) is the aspirational ceiling, not a requirement ([Surfline Labs](https://medium.com/surfline-labs/surf-forecast-accuracy-b563605f104c)). Interim acceptance: day-0 face MAE ≤ 1.5 ft at the beach breaks in P1, and min–max coverage of 60–85%.

**Water quality.** Use time-ordered splits only: train on seasons up to year N−1 and test on season N, with no random splits. Report per beach and per season (summer AB411 window versus winter):

- sensitivity and specificity at the operating threshold;
- AUC and Brier score;
- calibration curves;
- comparisons against three baselines: the persistence "current method," the 72 h/0.20 in rule, and NowCast's published numbers.

The acceptance rule is NowCast's: **sensitivity ≥ 0.30 and ≥ 0.10 above current method, specificity ≥ min(0.85, current)** ([CA WQMC](https://mywaterquality.ca.gov/monitoring_council/swim_workgroup/docs/southern_beaches/socalfeb19ppt1.pdf)). Beaches that fail stay on the posting-plus-rule display with "model not yet reliable here." Note that NowCast's summer 2018 sensitivity dropped to 0.19, so seasonal variance is real and acceptance should be judged over ≥ 2 seasons. Labels come from sparse samples, mostly weekly and daily at some LA and San Diego ddPCR sites (UNVERIFIED), so the hourly probabilities can only be verified at sample hours. Say so in the skill page.

**Wind.** Score against held-out months at CO-OPS and ASOS stations. Report MAE of u_n and u_s, the class confusion matrix (most important: offshore/glassy versus onshore at 06–10 local), and sea-breeze onset timing error. Accept when corrected u_n MAE beats raw HRRR by ≥ 20% and class accuracy beats persistence of the morning observation.

---

## Risks and mitigations

**Data-path fragility is the top operational risk.** THREDDS reachability from GitHub runners is untested: the research sandbox got HTTP 403 on direct curl, and only WebFetch worked ([CDIP notes, catalog](https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/model/MOP_alongshore/catalog.html)). Test from an Actions runner in P0 week 1, and keep the existing NCSS-CSV fallback. A degraded offshore buoy silently degrades nearby MOP sites, so watch `waveFlagPrimary` and `waveModelBinInputCoverage` and show a confidence downgrade. USGS blackouts this winter make the OGC migration critical-path. `api.larain.info` is third-party and itself depends on the retiring USGS API. Actions cron delays mean staleness must be visible in the UI.

**Model-validity risks.** MOP skill is weaker at Imperial Beach and near the Santa Barbara Channel edge, and MOP omits local wind sea ([CDIP models doc](https://cdip.ucsd.edu/m/documents/models.html)). Breaker coefficients and face-height factors are unverified or uncalibrated, so treat early surf numbers as provisional and fit them per spot. The fixed shore-normal Sxy is "internally inconsistent" for shoreline-change use according to Ludka et al. ([Ludka et al. 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6715754)), and the same caveat applies to the plume's alongshore axis around Palos Verdes and Point Loma: solve per littoral cell. WCOFS and HF radar add little inside the surf zone. RRFS will replace HRRR at an unannounced date with different coastal biases, so the Herbie abstraction and retraining plan are mandatory.

**Liability and governance.** A probability model will produce false negatives. Mitigations: never assert "clean" or "safe," always let county postings override the model, show sample age, and publish skill per beach. PFM is explicitly experimental and non-advisory, and any embedding should repeat that. Keeping fitted parameters private means the private engine repo becomes critical infrastructure and needs access control and backups. The NOTICE file reserves rights on fork additions while upstream stays BSD-2, so new code and output licensing should be decided before any public data endpoint is advertised. Widening CORS or adding an object-storage origin needs the owner's explicit approval under the project rules.

---

## Conclusion

The upgrade is less a new model than a change in where the computing happens. The physics the app needs (propagated nearshore spectra, radiation stress and shore normals) is already published hourly by CDIP. The missing pieces are a private scheduled worker, a per-spot calibration layer, and a disciplined statistical wrapper around transport features. That means the hard work is data plumbing and validation, not oceanography. Most of the remaining uncertainty sits in the parts no one publishes: spot face-height factors, the beach-specific links between bacteria and transport, and exposed-station wind corrections. Those can only come from the project's own committed archive and check-ins. The one item that cannot wait is the USGS migration, followed by ending the dependency on `api.larain.info`, because both failure modes hit hardest in the same rainy season the water-quality engine exists for.
