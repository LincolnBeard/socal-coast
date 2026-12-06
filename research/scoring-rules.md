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

## Rules v2 restatement (2026-12-05)

Adopted 2026-12-05, after the forecast verification research
(`research/forecast-verification-research.md`). This section changes
Rules 1, 2 and 4 as stated below and adds Rule 6. Rules 3 and 5 are
unchanged. The scorer implements v2 from this date; figures computed
under v1 are restated under v2 wherever the archive allows it.

**Withdrawn figure.** The v1 Rule 1 lead-0 skill of -1.257 (n = 35,
published 2026-12-04 from the 2026-12-03 and 2026-12-04 archive
files) is withdrawn. Every scored target hour preceded the file's
capture time (06:13 PST on 2026-12-04), so the forecast was scored on
hours that had already happened, and the persistence baseline used a
buoy observation from after most of those hours. The v1 MAE figures
from that sample describe the same contaminated sample and are not
to be cited either. Under v2 the sample is re-scored with past
targets excluded; until a cell reaches the v2 minimum sample, the
scoreboard shows counts, not skill.

**Rule 1 v2 (replaces the v1 lead, baseline and metric definitions;
the station map and the 45-minute truth window are unchanged).**

- Forecast quantity: Open-Meteo `wave_height` (total significant
  height). The v1 energy sum of the primary swell and wind-wave
  partitions is kept as a secondary diagnostic, because it matches
  what the app scores. Archive files before collector v4 carry no
  `wave_height`; on those files the diagnostic is what is scored,
  and the figure is labeled as such.
- Lead is measured in hours from the archive file's capture time
  (`meta.captured_at`), binned 0-24, 24-48, 48-72, 72-96, 96-120,
  120-144. Target hours before capture are excluded.
- Persistence uses only buoy observations at or before capture.
- A second baseline is added: climatology, the CDIP MOP hindcast
  (2000-2025) median Hs at the target spot's MOP point over a
  plus/minus 15 day-of-year window. Skill is reported against each
  baseline separately.
- Scoring is per buoy. Forecast series that are identical (the same
  returned grid cell) are deduplicated before any pooling; per-buoy
  results are reported before any pooled figure.
- Metrics per cell: n, n_days (distinct target days), MAE, bias,
  RMSE, correlation, scatter index (RMSE / mean observed). Every
  metric carries a 95% block-bootstrap interval resampling whole
  target days (2,000 resamples, seed recorded with the run).
- Minimum sample: no metric is published for a cell with fewer than
  30 distinct target days; below that, counts only. A skill score is
  published only when source and baseline both meet the minimum in
  the same cell.
- Diagnostics (descriptive, same minimums): error stratified by peak
  direction sector (S 170-220, SW 220-250, W 250-285, NW 285-320
  degrees, from the archived .spec SwD, else mwd), by observed-Hs
  tercile, and by peak period band (under 8 s, 8-12 s, over 12 s).
  These bins are fixed here, in advance.
- Absolute errors carry this caveat wherever they appear: truth is
  deep offshore water (46222 at 477 m depth, about 36 km west of
  Blackies; 46224 at 223 m depth), so absolute error includes
  representativeness error; rankings between forecasters on the same
  truth are the primary use.

**Rule 2 v2 (the forecast, truth and model-as-truth labeling are
unchanged).**

- Lead is measured in hours from `forecast_issued`, binned as Rule 1.
- The forecast's driver (`waveModelInputSource` or the product's
  global attributes) is recorded per archive day from collector v4.
  A driver change starts a new series; days before the driver was
  recorded are labeled driver unknown.
- Non-independence: the MOP nowcast's inputs include CDIP 092 (NDBC
  46222), the same buoy Rule 1 uses as truth. Wherever Rules 1 and 2
  appear together, that note appears with them.

**Rule 4 v2.** The table is split by water-cap state (capped vs
uncapped, from the morning's runoff and outlook state in the same
archive file). Until an uncapped day exists, the table is labeled as
describing capped days only.

## Rule 6: published forecasts vs the same truth (pre-registered 2026-12-05)

Pre-registered 2026-12-05, before any Rule 6 score was computed.
Adopted as drafted in `research/forecast-verification-research.md`
section 3; the wording below governs.

- **Forecasts.** Each source is archived daily as issued, with its
  own issue time, and scored separately. Sources are never pooled.
  - **Hs-claim sources**, whose number is significant wave height in
    open water: Open-Meteo named models (ECMWF WAM, GFS Wave, MFWAM,
    best match), using `wave_height` (total); the NWPS point forecast
    at 46224 once adopted; the CDIP MOP forecast (Rule 2 covers it
    against the nowcast; here it is also scored against observed
    truth).
  - **Surf-claim sources**, whose number is a surf or face-height
    estimate of undefined statistic: the NWS SRF "Surf Height" for
    Orange County Coastal Areas.
- **Issue and lead.**
  - Issue time is the source's own time where it has one (SRF
    `issuanceTime`, MOP `forecast_issued`); otherwise the archive's
    `meta.captured_at`.
  - Lead is measured from issue: in hours for hourly sources, binned
    0-24, 24-48, ... h, and as period index for the SRF (period 1 =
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
- **Hs-claim scoring** (same measures as Rule 1 v2). Per source, lead
  bin and truth tier: n and n_days; MAE, bias (forecast minus
  observed), RMSE, correlation, and scatter index, in metres with
  feet as presentation; baselines persistence (truth at or before
  issue, held constant) and climatology (MOP hindcast 2000-2025 at
  the same point, plus/minus 15 day-of-year window, median Hs), with
  skill = 1 - MAE / MAE_baseline against each; deduplication of
  identical forecast series; per-buoy results before any pooled
  figure.
- **Surf-claim scoring (the SRF). Zone level, not per break.**
  - **Why zone level.** The SRF issues one range for the whole Orange
    County coast. Assigning it to breaks would invent a precision the
    forecaster did not claim.
  - **Zone truth for a day:** for each OC core-spot MOP point (OC427,
    OC447, OC515, OC337, OC043; T3), the mean Hs over 07:00-17:00
    local. The zone truth is the median across points, with the
    min-max across points reported beside it. A parallel T1 version
    uses the daylight mean of 46222 and 46224. T1 and T3 are reported
    separately.
  - **The claim parsed:** low L and high U in feet from "L to U feet",
    a single "N feet" as L = U = N, and "sets to S feet" recorded as
    S. S is recorded, not scored in v1 of this rule: no truth here
    measures sets.
  - **Face height vs Hs, the central constraint.** The SRF's statistic
    is undefined (NWSI 10-320 defines none) and is in practice a
    breaker-face convention. Truth is Hs. They are different
    quantities, and no figure in this rule may present SRF-minus-Hs
    as an "error". Allowed, and labeled "units differ: surf height vs
    significant height":
    1. **Ratio track:** the midpoint (L+U)/2 divided by zone-truth Hs,
       in feet, reported as median and interquartile range with
       n_days. Descriptive only, never fitted into a transfer
       function, never labeled accuracy.
    2. **Discrimination:** Spearman rank correlation between the
       midpoint and zone truth across days. Does a bigger SRF number
       mean bigger water?
    3. **Change skill:** for consecutive days with both forecasts and
       truth, the share of days where the sign of the forecast's
       day-over-day change (up, flat within plus/minus 0.5 ft, down)
       matches the sign of truth's change (up, flat within plus/minus
       10 percent, down), against a climatological base rate. Change
       skill is unit-free.
    4. **Range consistency (diagnostic only):** the range width U - L,
       and whether the ordering of daily truth is preserved inside
       the ranges.
  - **What is not allowed.** A coverage rate ("truth fell inside
    2-4 ft") against Hs truth is not reported: the range is in surf
    units and the truth is not, so coverage would be a units
    artifact. Coverage becomes reportable only with a face-height
    truth, and none exists in this archive.
- **If a source states a range in Hs units** (none does today), it is
  scored with both: coverage (the share of targets with L <= truth
  <= U) and range miss distance (0 inside the range, otherwise the
  distance to the nearer edge), reported beside the mean width. A
  pre-registered interval score with a stated nominal coverage is
  left for a later version of this rule: the sources do not state
  one.
- **Minimum samples.** As Rule 1 v2: no metric published below 30
  distinct target days in its cell (counts only below that), every
  metric with a 95% block-bootstrap interval over target days
  (2,000 resamples, seed recorded), and skill published only when
  source and baseline both meet the minimum in the same cell.
- **Honesty labels**, carried on every figure, table row and chart:
  the source name and "model output" or "human forecast (NWS)"; the
  truth tier ("observed offshore Hs (NDBC 46222, 36 km west)",
  "observed nearshore Hs (CDIP 284, 11 m)" or "modeled Hs at 10 m
  (CDIP MOP, model-as-truth)"); "units differ: surf height vs
  significant height" on every surf-claim figure; n, n_days, the lead
  bin and the interval; and for skill, which baseline. No figure says
  "accurate", "right" or "correct". Rankings between sources are
  stated only where their intervals do not overlap.
- **Known limits of this rule.**
  - No face-height truth exists. Breaker height is not observed by
    any archived source, and check-in size bands are private (never
    public at any delay) and are not a calibrated instrument. The SRF
    is therefore scored for discrimination and change, never for
    absolute accuracy.
  - T1 is offshore and deep (477 m and 223 m depth). T3 shares inputs
    with T1. T2 covers the south county only.
  - Wind forecasts stay unscored until a wind truth is archived
    (CO-OPS 9410230, labeled with its distance).


## Rule 7 (adopted 2026-12-06): face-height forecasts vs check-in size bands

Adopted by Kevin on 2026-12-06 from `research/RULE7_PROPOSAL.md` (drafted
the same day on branch `claude/engine-upgrade`, merged in 2cb934d), with the
proposal's defaults: the 5-device floor stands, the four break clusters
stand, and the engine's set height is recorded, not scored. The adoption
date is the pre-registration date. No Rule 7 score has been computed. At
adoption the archive holds 1 usable size band, so the rule publishes
nothing until its minimum sample is met.

- **Forecast quantity.** A face range [F_lo, F_hi] in feet at a named
  break and local hour, with its issue time and engine version (for
  this engine: face_min and face_max, after any `C_spot`/`R_spot`).
  The engine's set height is recorded, not scored (no truth measures
  sets). Every engine version is a separate source. Sources are never
  pooled.
- **Truth.** A check-in record (`data/checkins/checkins.jsonl`) with a
  Q2 `size_band` at the same break, matched to the forecast hour equal
  to the record's `hour` on its `date`. Band to feet, as the check-in
  spec words them: 0 under 1 ft; 1 about 1-3 ft; 2 about 3-4 ft; 3
  about 4-6 ft; 4 6 ft and up. Records are excluded when the spot is
  not a break (e.g. "Setup Test"), the hour is outside daylight
  (sunTimes, the same rule as bestWinFor), or the record was edited
  after the forecast's target hour plus 24 h. The check-in weighting
  rules (written 2026-12-04) apply unchanged. Truth is one person's eye
  on "most sets". It is labeled "reported size", never "observed
  height".
- **Issue and lead.** As Rule 6: lead from the source's own issue
  time; a target hour that began before issue is not a forecast. Lead
  bins 0-24, 24-48, 48-72 h. Same-day nowcast-driven output is scored
  as lead 0 and labeled "nowcast (model-as-truth input)".
- **Metrics, per source, break cluster and lead bin.**
  1. **Band hit rate:** the share of records whose band interval
     overlaps [F_lo, F_hi].
  2. **Band distance:** 0 if the intervals overlap, else the number of
     whole bands between the forecast's nearest band and the reported
     band. Report the mean and the distribution, and the signed mean
     (forecast high is positive).
  3. **Rank agreement:** Spearman correlation between the forecast
     midpoint and the band index across records.
  4. **Interval width:** the mean F_hi - F_lo, reported beside the hit
     rate so that a wide range cannot buy hits unseen.
  No feet-valued MAE against a band midpoint is published: the bands
  are ordinal and open-ended at the top.
- **Minimum sample.** No metric is published for a cell with fewer
  than 30 matched records spanning at least 10 distinct target days
  and at least 5 distinct devices; below that, counts only. Every
  published metric carries a 95% block-bootstrap interval resampling
  whole target days (2,000 resamples, seed recorded).
- **Calibration is separate from scoring.** A fitted `C_spot` or
  `R_spot` is private (fitted parameters never enter the public repo).
  It may be fitted only on check-ins dated before a pre-declared
  cutoff, and Rule 7 scores only records after that cutoff. Any fit
  needs at least 30 matched records at that break or break cluster.
  Fitting to the NWS SRF is not allowed (Rule 6: the SRF ratio is never
  fitted into a transfer function).
- **What is never published.** Per the check-in privacy rules:
  individual records, record counts per break or per day, or anything
  about a person. Cells are published as metrics at break-cluster level
  (north OC beach breaks, Newport, Laguna, south OC). A cell that would
  reveal a count under the minimum shows "not enough reports yet"
  without the count.
- **Labeling.** Face output is labeled "model estimate of face height
  (CDIP MOP model input, uncalibrated)" until a fit passes this rule
  out of sample. MOP stays "model-as-truth", never observations. Any
  blended wind-sea partition is labeled "estimated". Results are
  labeled "vs reported size (check-ins)".
- **Baselines.** Skill is reported against (a) persistence: the band
  reported at the same break on the previous check-in day, when one
  exists; (b) a constant: the median band across all scored records.
  Skill is published only for cells that meet the minimum sample.
