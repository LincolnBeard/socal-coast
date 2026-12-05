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

## Check-in kill criteria (pre-registered 2026-12-04)

Written the day the check-in shipped, before any check-in data exists.
These judge the game layer (the logbook and the tally), not the
check-in itself. Changing a threshold after the season starts requires
a new dated section in this file and a restatement of any verdict
already published from them.

**Season.** The first full wet season after ship: 2026-12-04 to
2027-04-30. (The check-in shipped four days into December; the window
runs from ship day, not from a clean month boundary.)

**Baseline.** The retired "Was it?" feedback records: repeat rate per
device and the share of "Right" ratings, over that feature's life up
to 2026-12-04. The baseline is only measurable for devices whose
records reached the server or are counted on-device in aggregate; if
the server token was never set for part of that life, the baseline is
the on-device records that exist, and the comparison says so.

**Data.** Check-in records in `data/checkins/checkins.jsonl` (plus
on-device records that never reached the server, which the criteria
cannot see and must not pretend to). Opens come from `/api/count`
(`data/counts/counts.jsonl`, keys `logbook` and `tally`, counts only,
no device ids). Where a criterion needs per-device counts and the
server store is empty because the token was not set, the criterion is
reported as not measurable, not as passed.

Strip the game layer back to the plain tap if, after the season:

1. **No repeat lift.** The share of check-in devices with 3 or more
   check-ins is not higher than the baseline's repeat share at the
   same point in its life.
2. **The payback is not looked at.** Fewer than 25 percent of devices
   with 5 or more graded size calls ever open the tally.
3. **The game made the data worse.** Optional-question completion
   (size, water) drops versus the season's first month, or the
   "About right" share on Q1 exceeds the baseline's "Right" share by
   10 or more points.
4. **Gaming despite nothing to win.** More than 10 percent of
   check-ins come from devices flagged by the weighting rules
   (zero-variance answers, or persistently off-instrument). The
   weighting rules themselves must be written into this file, dated,
   before they are first applied.
5. **Health follow-up (phase 2, judged separately, only if it
   ships).** Fewer than 30 percent of opt-ins answer any follow-up,
   or fewer than half of the answers are "fine". Failing this kills
   the follow-up only, not the logbook.

**Immediate, no season needed.** Any credible report that something
from the check-in exposed a person or a break. Fix or pull the same
week.

**Reverse case.** If more than half of the devices that reach 5
graded calls open the tally more than once, that is the evidence to
test a private level: private, graded on being right, never on
frequency.

## Check-in weighting rules (written 2026-12-04)

Criterion 4 above needs these rules to exist, dated, before they are
first applied. Written the same day as the criteria, when the only
check-ins in the store were the setup test records. They are applied
only when criterion 4 is scored, only over server-received records
(`data/checkins/checkins.jsonl`), and they produce a per-device flag
for that scoring run only. A flag is never shown in the app, never
attached to anything but the random on-device id, and is a statement
about answer patterns, not about a person.

**Minimum evidence.** A device with fewer than 5 check-ins in the
season window cannot be flagged under either rule. Devices under the
minimum count as unflagged in the criterion 4 share.

**Zero-variance flag.** A device with 8 or more check-ins spanning
4 or more distinct dates is flagged if every recorded answer is
identical: the same Q1 rating on every check-in, the same size band
on every check-in that answered Q2 (with Q2 answered at least 3
times), and water answers either absent throughout or the identical
set throughout. One differing answer anywhere clears the flag. (The
bar is set high on purpose: a creature of habit at one break can
honestly answer the same way for weeks. This flag is for answer
streams with no variance at all, ever.)

**Off-instrument flag.** A graded size call is a check-in with a
size band and an instrument snapshot; the instrument band uses the
tally's rule (MOP feet preferred, buoy feet otherwise, the same band
edges). A call is off if the instrument band differs from the
reported band by 2 or more bands. One-band differences are the
known instrument mismatch (offshore significant height vs wave
faces) and never count. A device with 5 or more graded calls is
flagged if 60 percent or more of its graded calls are off.

**Criterion 4 share.** Check-ins from flagged devices divided by
all server check-ins in the season window. If the server store
covers only part of the window, the share is reported with its
coverage dates, under the same honesty clause as the criteria.

**Changing these rules.** Only by a new dated section in this file,
with any criterion 4 verdict already published restated under the
new rules alongside the old.
