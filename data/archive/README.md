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
  tide, gauge, runoff state) as issued that morning.
- `nws_srf`: the NWS San Diego surf zone forecast, Orange County
  section, raw text and parsed fields.
- `openmeteo`: the Open-Meteo marine and wind forecasts issued that
  day for the five core spots, 6 days hourly.
- `ndbc`: the last 50 observations from buoys 46222 and 46224.
- `ochca`: OC Beachinfo (OC Health) closures, warnings, and
  advisories status, with the section text as evidence.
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
  Institution of Oceanography.

Surfline forecasts are deliberately not archived: whether their terms
allow archiving or publishing comparisons is unchecked.

Scoring convention when this gets used: swell height, period, and
direction are scored against the buoys (fair to everyone). Surf height
at the break is scored against CDIP MOP nowcast once integrated, and
must be labeled model-as-truth when it is.
