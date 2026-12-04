# Verification scoring rules, v1

Pre-registered 2026-12-04, before any scores were computed. The scorer
(`server/score_archive.py`) implements exactly these rules and nothing
else. If a rule needs to change, this file gets a new dated version and
every published number is restated under the new version. Scores are
computed only from the committed archive files in `data/archive/`;
missing sections shrink the sample, they are never imputed.

## Rule 1: wave height forecasts vs the buoys (primary)

- Forecast: Open-Meteo marine, archived each morning per core spot,
  hourly, 6 days. Total height = sqrt(swell^2 + wind_wave^2), the same
  energy sum our own scoring uses, converted to feet.
- Truth: NDBC buoy WVHT (30-minute rows from the archive's ndbc
  sections). A forecast hour is scored against the nearest buoy row
  within 45 minutes; no row in that window, no score for that hour.
- Station map: 46222 for Blackies / Newport Pier, Newport low 30s,
  Huntington Pier, Crystal Cove; 46224 for San Clemente Pier.
- Lead = target local date minus the archive date of the file that
  carried the forecast, in whole days, 0 to 5.
- Metrics per lead: n, MAE (ft), bias (forecast minus observed, ft),
  RMSE (ft).
- Baseline: persistence, the buoy's latest value in the same archive
  file held constant across all target hours. Skill per lead =
  1 - MAE / MAE_persistence, reported only when both have n > 0.

## Rule 2: CDIP forecast vs CDIP nowcast (model-as-truth)

- Forecast: CDIP MOP forecast rows archived per point, only rows at or
  after the file's `forecast_issued` count (the window's lookback rows
  are not forecasts).
- Truth: CDIP MOP nowcast rows for the same point and timestamp, from
  whichever archive file carries that nowcast day. This is a model
  scored against a later run of the same model family and is always
  labeled model-as-truth; it is not observed surf height.
- Lead = target UTC date minus issue UTC date, whole days.
- Metrics per lead: n, MAE (m), bias (m). Persistence baseline: the
  same file's nowcast value nearest the issue time, held constant.

## Rule 3: the water call vs the county (agreement, not accuracy)

- For each archive day and break (the five core spots, plus every
  library break once the archive carries library outlooks): we
  "flagged" the break if that morning's runoff state was dirty or
  raining, or the outlook level was high or elevated. The county
  "posted" it if the day's OC Health text names it (same match keys
  the server uses).
- Report the 2x2 counts: flagged and posted, flagged and not posted,
  not flagged and posted, neither.
- Caveat, stated wherever these numbers appear: county postings are a
  lagging, partial label. The county posts on samples, not on every
  dirty day, and a posting can outlive the water. Agreement here is a
  sanity check, not an accuracy score. The real water test is Rule 5.

## Rule 4: verdict calibration (descriptive)

- For each archive day and core spot: our morning verdict, against
  that local day's observed buoy WVHT (mean and max, from the union of
  all archived buoy rows). Aggregated by verdict: days, mean of daily
  means, mean of daily maxes. No pass or fail in v1; this is the
  calibration table the scoreboard reads from.

## Rule 5: the outlook vs samples (the real water test, pre-registered)

Not computable yet; registered now so it cannot be tuned later. When
BeachWatch results for post-storm days are joined to the archive
(they publish with a lag), score each break-day in the 14 days after
rain: the outlook's risk r (recomputed from the archived level inputs
is not possible, so the archived level stands as the prediction) and
the flat 72-hour rule, both against the sample outcome. "Beats the
rule" for a winter, per the outlook spec section 5.2: pooled Brier
skill vs the calibrated rule at least +0.03 with the storm-bootstrap
interval's lower bound above 0; miss rate at least 10 points under
the rule's; skill vs persistence above 0. Until samples exist, no
water accuracy claim is made anywhere.

## Known limits of v1

- Buoy truth is offshore, not at the break; that is deliberate (it is
  the same truth for every forecaster) and it is why Rule 2 exists.
- Period and direction are not scored: the archive's buoy rows carry
  dominant period only, not the swell split. The collector now also
  archives the NDBC .spec rows (swell height, period, direction) from
  2026-12-05 onward; a v2 rule can score swell period then.
- One archive day (2026-12-03) has no Open-Meteo section (HTTP 429 at
  collection) and no outlooks (pre-launch). It contributes to Rules 3
  and 4 only.
