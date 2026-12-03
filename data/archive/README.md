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
- `cdip_mop`: placeholder until CDIP MOP nearshore access is
  integrated.

Surfline forecasts are deliberately not archived: whether their terms
allow archiving or publishing comparisons is unchecked.

Scoring convention when this gets used: swell height, period, and
direction are scored against the buoys (fair to everyone). Surf height
at the break is scored against CDIP MOP nowcast once integrated, and
must be labeled model-as-truth when it is.
