# SoCal Coast data server

Our own data layer, written from scratch (Python stdlib only, no
dependencies). It turns public coastal data into per-spot surf decisions
for the five spots the frontend ranks.

## What it serves

`GET /api/spots` returns one JSON document:

- `nws`: the National Weather Service Surf Zone Forecast summary for
  Orange County Coastal Areas (rip current risk, surf height, water
  temperature, advisories), parsed from SRFSGX.
- `spots[]`: for each spot, the measured buoy swell (NOAA NDBC, split
  from wind waves), spot wind, next Newport tide, the nearest rain
  gauge, the runoff status from our runoff engine, and a score with a
  plain verdict (Good to go / Pick your window / Skip it).
- `basin_buoy`: NDBC 46086, San Clemente Basin, as regional context.

`GET /api/health` returns `{"ok": true}`.

`GET /api/county` returns live OC Health beach postings from
ocbeachinfo.com (closures, warnings, advisories, plus a concatenated
`postings` text of what is in effect). The frontend matches its creek
and river-mouth spots against it. Cached 30 minutes.

`/api/feedback` collects verdict feedback ("Was it? Better / Right /
Worse") from the app. POST appends the record as a line to
`data/feedback/feedback.jsonl` in a private GitHub repo, never this
one. `/api/checkin` does the same with `data/checkins/checkins.jsonl`.
Both need `SOCAL_PRIVATE_REPO` (owner/name) and
`SOCAL_PRIVATE_GITHUB_TOKEN` (contents: write, that repo only).
`SOCAL_FEEDBACK_GITHUB_TOKEN` still writes the storm ledger and the
open counts here. Until the private pair is set, GET reports
`configured: false` and taps live only on users' devices.

Responses are cached for 10 minutes. If an upstream source fails, the
last good response is served stale instead of an error.

## The runoff engine

Standard guidance is to avoid ocean contact for 72 hours after rain.
A spot is dirty when its nearest gauge recorded 0.20 in or more in
72 hours. The gauge feed publishes cumulative window totals (1h to 7d),
not an hourly series, so the engine bounds the rain end time: the
longest window that is already dry (0.01 in or less) is how long ago
the rain ended at the latest, and the 72 hour clock runs from there.
It clears late, never early, on purpose.

## Sources

All public, no keys: NOAA NDBC buoys 46222 / 46224 / 46086, NOAA tides
station 9410580, Open-Meteo forecast wind, NWS api.weather.gov.

Transitional: rain gauges are currently read through the LA Rain
aggregation of the LA County and regional ALERT networks. Reading those
public networks directly is the next step; the constant is marked in
`coast_server.py`.

## Layout

- `coast.py`: the engine. All fetching, parsing, scoring, and the
  runoff model. No HTTP code.
- `coast_server.py`: standalone HTTP wrapper for any host that runs
  Python 3 (a small VPS, Render, Fly.io, Railway):

  ```
  PORT=8791 python3 coast_server.py
  ```

- `api/spots.py`, `api/health.py`: Vercel serverless functions over the
  same engine, configured by `vercel.json` (60s max duration; edge
  caching via Cache-Control). Deploy by creating a Vercel project with
  this `server/` directory as its root.

Once it is deployed, set `window.SOCAL_API` to its base URL in the
frontend config and the Surf tab will prefer buoy data from this
server, labeled by source on each card.

## Deployment: do not connect this project to Git

The Vercel project `socal-coast-api` is deployed manually from this
`server/` directory (Root Directory set to `server`). It must not be
connected to the GitHub repo: check-ins, storm ledger saves, and
archive pushes commit to `main` routinely, and each one would trigger
a production deploy. That happened on 2026-12-29, when a merge
auto-deployed the repo root and every `/api/*` path returned 404
until rollback. Runoff outlook parameters live only in the
`SOCAL_OUTLOOK_PARAMS` environment variable; never deploy an
`outlook_params.json` file.
