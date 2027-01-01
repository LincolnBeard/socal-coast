# Verification archive

One JSON snapshot per day, written by `server/collect_archive.py` and
committed to this folder. Started 2026-12-03.

Why: public forecasts are overwritten as they update, so a forecast
can only be scored against reality if someone saved what it said at
the time. This archive is that record. It is the raw material for
forecast verification (whose swell forecast was right, per spot, over
time) and the label set for the runoff risk outlook (county status
versus what our engine said the same morning).

Each day file holds:
- `ours`: our server's per-spot document (verdict, score, buoy, wind,
  tide, gauge, runoff state) as issued that morning. From collector v3
  (2026-12-05) it also carries `library_outlooks`, that morning's
  outlook level for every fitted library break, so the water call can
  be graded at all 32 breaks and not just the core five.
- `nws_srf`: the NWS San Diego surf zone forecast, Orange County
  section, raw text and parsed fields.
- `openmeteo`: the Open-Meteo marine and wind forecasts issued that
  day for the five core spots, 6 days hourly.
- `ndbc`: the last 50 observations from buoys 46222 and 46224. From
  collector v3 each station also carries `spec_rows`, the last 50 rows
  of the NDBC .spec feed (total height, swell height, swell period,
  wind-wave height, swell direction), so swell period can be scored
  later.
- `ochca`: OC Beachinfo (OC Health) closures, warnings, and
  advisories status, with the section text as evidence. From
  collector v7 the full text, heading/length diagnostics, and the
  county posting-event ledger rows for the day ride along
  (versioned frozen matcher; agreement reporting, never accuracy).
- `cdip_mop`: CDIP MOP nearshore model output for the five core
  spots (points OC427, OC447, OC515, OC337, OC043), integrated
  2026-12-03 per research/cdip-mop-access.md. Per point: the settled
  nowcast day (the local day ending two days before the archive date,
  so no hour is inside the model's 8-hour revision window) as rows of
  [time, Hs m, Tp s, Dp deg, Dm deg or null, flag1, flag2, input
  source], and the forecast as issued (all rows, with
  `forecast_issued` from the file's date_created) as rows of [time,
  Hs m, Tp s, Dp deg, Dm deg or null, flag1]. Values are stored
  exactly as returned, in meters. Data courtesy of CDIP, Scripps
  Institution of Oceanography. From collector v7: the ECMWF
  forecast (`ecmwf_fc`) beside the WW3 forecast, derived spectral
  partitions for forecast, ecmwf_fc, and the settled nowcast day
  (band edges from product metadata, raw spectra hashed not
  stored), and driver attributes per product. This is a diagnostic
  archive for the forecast/nowcast scale gap; no correction is
  fitted or published from it.
- `nwps` (from collector v7): NWPS SWAN point spectra at buoys
  46224 (SGX) and 46222 (LOX) as derived partitions plus the raw
  file hash. Verification-only until its cycle and paired gates
  pass; not a scored source yet.
- `pier_wind` (from collector v8): measured wind at San Clemente Pier
  from volunteer station FW1327, through the National Weather Service
  API. Each file holds the three full local days before its date, so
  days overlap on purpose and a missed morning loses nothing. Speeds
  are in km/h as returned. Optional: if the station goes quiet the
  section records an error and the day's health is unaffected. Used
  for grading the wind forecast only, never by the app.
- `health` (from collector v7): provenance assertions and primary
  completeness for the day. Empty outlooks are a labeled hole that
  fails, never a quiet ok. Late captures live in a separate
  `late_arm` (or a `<date>.late.json` salvage file) and never
  count as primary. See research/ARCHIVE_INFRA_BATCH_A.md.

Surfline forecasts are deliberately not archived: whether their terms
allow archiving or publishing comparisons is unchecked.

Scoring convention when this gets used: swell height, period, and
direction are scored against the buoys (fair to everyone). Surf height
at the break is scored against CDIP MOP nowcast once integrated, and
must be labeled model-as-truth when it is.

Scoring itself lives in `server/score_archive.py` and follows
`research/scoring-rules.md` (v1 pre-registered 2026-12-04, before any
scores existed). It reads only these files, writes `scores.json` here,
and prints a scoreboard draft. `scores.json` is a generated summary,
not a day snapshot; the day files remain the evidence.

`server/county_history.py` counts the county postings per break from
these files and writes `docs/county-history.json`, which the spot card
shows. Run it after the collector each morning and commit both.
