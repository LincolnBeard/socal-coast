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

## Rules v3 restatement (adopted 2026-12-17)

Adopted by Kevin on 2026-12-17 after swarm review 1
(`research/swarm-review-1.md`, ranked item 1), before the first
30-day publication under any rule. Kevin accepted every recommended
default in the draft (decisions D1-D14); accepted values are
stated inline below. This
section changes the publication, sampling-unit, interval, ranking,
diagnostic, Rule 3, Rule 6, Rule 5 and Rule 7 provisions as stated
below. Rules and provisions not named here are unchanged, including
the check-in kill criteria, the check-in weighting rules, the water
cap, and every honesty label. The scorer implements v3 from the
adoption date; figures computed under v2 are restated under v3
wherever the archive allows it (restatement below).

**No publishable figure is retracted by this restatement, because none
exists.** As of 2026-12-17 the archive holds 15 daily snapshots
(2026-12-03 to 2026-12-17) and the largest cell in `scores.json`
carries 13 days against the 30-day minimum. Every Rule 1, 2, 6 and 7
cell is below its minimum; Rule 5 is not computable. What v3 changes
is what the output contains and how future cells will be computed,
before any cell crosses the floor. The withdrawn v1 Rule 1 lead-0
skill of -1.257 (n = 35) stays withdrawn under the v2 restatement and
does not reappear in any v3 output, table, or scoreboard draft,
except in the restatement note that records its withdrawal.

**1. Suppression: below-minimum metrics are absent, not flagged.**
Below a cell's minimum sample, `scores.json` and every scoreboard
draft contain counts only where counts are publishable (Rules 1, 2
and 6: n and issue days; Rule 7: no count, "not enough reports yet"),
and null for every metric, interval, skill, ratio and diagnostic
value. Derived per-day series that would reveal a below-minimum
metric (for example the Rule 6 SRF per-day claim/truth rows, from
which the ratio track is arithmetic) are suppressed until the cell
they feed is publishable. (D1, accepted).
Presentational gating is abolished: if a number is in the committed
file, it is published. The `published` flag may remain as a label; it
is no longer the mechanism. `scores.json` gains `generated_at`,
`rules_version`, bootstrap seed and block length on every run.

This clause exists because the v2 output does not meet the v2 text.
The rules have said "counts only" below 30 days since 2026-12-05; the
2026-12-17 `scores.json` nevertheless carries metric values and
intervals in below-minimum cells, marked `published: false`. That
ends at v3 adoption, and the restatement in section 2 records the
exposure honestly rather than describing the flag as suppression.

**2. Day unit: the issue day.** The sampling unit is the issue day:
the local date of the archive file (Rules 1 and 6 hourly sources),
the `forecast_issued` date (Rule 2 and the CDIP MOP source in
Rule 6), or the SRF issuance date (Rule 6 surf-claim cells), that
carried the forecast. `n_days` means distinct issue days contributing
a complete bin (clause 3). Distinct target days are reported as a
secondary count where they differ. Rule text promising "distinct
target days" (v2 Rules 1 and 6, Rule 7's minimum sample) is
superseded by this clause wherever it appears; Rule 7's floor becomes
30 matched records spanning at least 10 distinct issue days and at
least 5 distinct devices. (D2, accepted).

Rationale, stated once: forecasts issued on the same morning share
one model run, one capture, and overlapping target windows with the
mornings beside them. The archive file is also the unit that can be
missing (three Open-Meteo days of fifteen are absent), so it is the
unit whose absence the sample size must reflect. The v2 scorer
already keys its day blocks by archive date; v3 makes the text match
the computation instead of the reverse.

**3. Complete bins only.** A lead bin for an issue day counts toward
a cell only when (a) the bin window has fully elapsed, (b) truth
coverage extends past the bin end, and (c) at least half the bin's
expected hours are scored per deduplicated series. (D3, accepted)
(the one-half completeness threshold). Partial final bins are
excluded from metrics and from `n_days`. Excluded issue days are
counted and listed by date in the coverage block, so exclusion is
visible rather than silent. The same completeness rule applies to
diagnostic strata and to SRF period cells (a period cell counts an
issue day only when that period's daylight window has fully elapsed
and zone truth exists for it).

**4. Moving-block bootstrap.** Every interval resamples circular
moving blocks of consecutive issue days, 2,000 resamples, seed
recorded with the run. Block length is 4 issue days primary, with block lengths 3 and 5
reported as sensitivity (D4, accepted). The v2
independent-day bootstrap is retired: daily errors are autocorrelated
(overlapping target windows guarantee it at longer leads), and
independent resampling understates interval width. One seed is
recorded per run and used across cells, so cell intervals are
comparable within a run; the seed changes only by dated amendment.

**5. Paired-difference ranking with a minimum important difference.**
Sources are ranked only on paired differences over identical issue
days and identical target hours: a paired moving-block interval for
the MAE difference (or, for face and water claims, the hit-rate,
interval-score or Brier difference named in their rules). A ranking
is stated only when the paired interval excludes 0 **and** the point
estimate exceeds the minimum important difference, delta_min:
0.02 m MAE for Hs claims; 10 percentage points for face band hit
rate at no greater mean width, or 5 percent interval-score
improvement at the declared nominal level, for face claims; Rule 5's
existing +0.03 Brier skill bar unchanged for water (D5, accepted). Non-overlap of marginal intervals is retired
as a ranking rule; it wastes the pairing and was the v2 text's
standard. Within each family of comparisons, Holm adjustment applies; the
family is all source pairs compared within one lead bin and truth
tier at one look (D6, accepted). A difference that is
statistically distinguishable but smaller than delta_min is reported
as "distinguishable, below the important-difference floor", never as
a win.

**6. The .spec period index defect, corrected.** The archived NDBC
`.spec` rows are `[time, WVHT, SwH, SwP, WWH, SwD]`
(`server/collect_archive.py`). The v2 scorer's `spec_index` reads
row index 2 as swell period; index 2 is swell height in metres.
Swell period is index 3. Every period-band diagnostic computed under
v2 therefore classified rows by swell height, and in practice every
row landed in "under 8 s". This is a defect correction, not a rule
change: the period bands themselves (under 8 s, 8-12 s, over 12 s)
are unchanged from v2. Affected output: the Rule 1
`by_period_band` diagnostic only. Direction-sector diagnostics read
index 5 (SwD) and are unaffected; no primary metric in any rule uses
the period field. On adoption the index is corrected, covered by a
fixture test that names each column, and period-band diagnostics are
scored within lead bin under the same 30-issue-day minimum per
stratum. Pooled-across-lead diagnostics are retired, because they mix
lead effects into strata. All v2 period-band figures are withdrawn
as miscomputed; none was publishable (clause 1), so nothing public
is retracted.

**7. Frozen terciles.** Observed-Hs tercile thresholds are fixed
numbers per buoy, computed once from NDBC history at adoption and
printed here (D7, accepted). Source: NDBC historical standard
meteorological yearly files
(`https://www.ndbc.noaa.gov/data/historical/stdmet/{station}h{year}.txt.gz`),
WVHT in metres, 2015-2025 inclusive, missing values (>= 99)
excluded, linear-interpolation quantiles at 1/3 and 2/3. Frozen
thresholds: 46222 low/mid 0.76 m, mid/high 1.00 m (n = 188,820);
46224 low/mid 0.77 m, mid/high 0.98 m (n = 187,334). Strata never recompute
from the accumulating scored sample. The v2 scorer recomputes tercile
edges from the pooled scored observations on every run, so the
stratum definitions drift as the archive grows, contrary to the v2
text's "these bins are fixed here, in advance". V3 makes the text
true. Until the frozen thresholds are printed here, tercile
diagnostics are not published at any sample size.

**8. Rule 3: one row per break-day, frozen county matcher.** Rule 3
remains agreement, not accuracy, with its v1 caveat unchanged and
stated wherever the numbers appear. What changes is the counting:

- One row per break-day. Where a break appears in both the core-spot
  snapshot and the library outlooks (as five core breaks do, under
  name variants), the library row supersedes the core duplicate. No
  break-day is counted twice, and no break-day can be both flagged
  and not flagged.
- One flag definition for every row: runoff state dirty or raining,
  or outlook level high or elevated where an outlook exists. Unknown
  runoff with no outlook is "unknown", a separate reported category,
  never "not flagged". (D8, accepted).
- The county matcher is a versioned key table printed in this
  section and frozen. The scorer no longer imports the live
  production matcher, whose keys can change without a rules version.
  Every archived county posting either matches its intended break
  under the frozen table or is listed explicitly as no-break;
  unmatched posting text is logged, never silently dropped. The
  motivating misses, measured in swarm review 1: a Seal Beach
  posting (14th Street, posted 2026-12-09, in the archived text
  Dec 10-16) never matched its break, and a Broadway Creek /
  Laguna Main Beach advisory (posted 2026-12-15) maps to no break.
  A frozen table that still misses either is a failed implementation
  of this clause, not a data problem.

  Frozen key table (normalized substrings matched against a parsed
  posting entry; the scorer table must agree exactly):

  - 15th Street: `15th street`
  - 204s: `204s`
  - 36th Street: `36th street`
  - 40th Street: `40th street`
  - 54th Street: `54th street`
  - 56th Street: `56th street`
  - Agate Street: `agate street`
  - Aliso Beach: `aliso`
  - Blackies / Newport Pier: `blackies`, `newport pier`
  - Bolsa Chica: `bolsa chica`
  - Brooks Street: `brooks street`
  - Church: `church`, `san mateo creek`
  - Corona del Mar: `corona del mar`
  - Cottons: `cottons`, `san mateo creek`
  - Crescent Bay: `crescent bay`
  - Crystal Cove: `crystal cove`
  - Doheny State Beach: `doheny`, `san juan creek`
  - Huntington Cliffs: `huntington cliffs`
  - Huntington Pier: `huntington pier`, `huntington beach pier`
  - Lower Trestles: `lower trestles`, `san mateo creek`
  - Magnolia Street: `magnolia street`
  - Middles: `middles`, `san mateo creek`
  - Newport Pier: `newport pier`
  - Newport, low 30s: `newport low 30s`, `32nd street`, `30th street`
  - Poche Beach: `poche`
  - River Jetties: `river jetties`, `santa ana river`
  - Rockpile: `rockpile`
  - Salt Creek: `salt creek`
  - San Clemente Pier: `san clemente pier`
  - San Clemente State Beach: `san clemente state beach`
  - San Onofre: `san onofre`
  - Seal Beach Pier: `seal beach`
  - T-Street: `t street`, `t-street`
  - Thalia Street: `thalia street`
  - The Wedge: `the wedge`
  - Upper Trestles: `upper trestles`, `san mateo creek`

  Explicit no-break posting places (listed as no-break with reason,
  never silently dropped): Broadway Creek / Laguna Main Beach,
  Huntington Harbour, Coral Cay Beach, Newport Bay / Tower Harbor
  Marina. Any other unmatched posting text is logged as no-break
  with reason "no frozen key matched".

- Same-day posting is the primary comparison; next-day posting is a
  separately reported sensitivity, because county postings lag.
  Core and library strata are reported separately before any pooled
  2x2. Time-to-flag is reported beside the counts. Never accuracy.

**9. SRF period cells.** The Rule 6 surf-claim scoring is unchanged
in substance (zone level only; ratio track, discrimination and
change skill; "units differ: surf height vs significant height" on
every figure; never fitted into a transfer function; no coverage
rate against Hs truth) and changes in cell structure:

- Period 1 ("TODAY") and period 2 (the next named day) are separate
  cells, each with its own 30-issue-day minimum. Later periods, if
  archived, are recorded and not scored until a dated amendment
  names them.
- Each issued claim is scored once per issue-target pair. The v2
  scorer's collapse to the latest claim per target date is retired;
  it hid period overlap across issue days and made period 2
  unscoreable as its own cell.
- Sets parsing covers both "with sets to S feet" and "feet, sets to
  S feet", fixture-tested against archived text. S remains recorded,
  not scored.
- T1 zone truth is the mean of the two buoy daylight means (equal
  buoy weight), not a pool of both buoys' rows. T3 zone truth remains
  the median across the five MOP points, min-max beside it.
- A period whose daylight window had begun before issue is not a
  forecast and is excluded, as in v2; the exclusion is counted in
  coverage, not silent.

**10. Climatology skill against offshore truth is retired.** The
climatology baseline is the CDIP MOP hindcast median at a nearshore
10 m point. Scoring its skill against offshore buoy truth (T1, deep
water tens of kilometres away) compares a nearshore quantity to an
offshore one; the resulting skill measures location mismatch, not
forecast quality. From adoption: climatology is scored only against
truth at the same MOP point (Rule 2 model-as-truth, and Rule 6 T3,
and T2 where the point matches). Skill versus climatology against
T1 is retired in Rules 1 and 6, and existing v2 climatology-skill
figures against T1 are withdrawn on restatement; none was
publishable. Persistence remains the offshore baseline. A
buoy-location climatology built from NDBC history at the buoy itself
may be added later by dated amendment with frozen construction; v3
does not add one, and no placeholder figure is published in its
place. (D9, accepted).

**11. Named-model identity and null integrity.** A source is its
series, not its label:

- Identical series are one source. Where two named sources serve
  identical values on the same grid (measured in December 2026:
  Open-Meteo best match and MFWAM are the same series in this
  archive), they are reported as one source, labeled with the model
  best match resolved to on each day, and the duplicate leaves every
  ranking table. Identity is checked per archive day by series hash,
  not assumed from names.
- An all-null source is "no data", never zero error and never a
  ranked cell. Measured case: ECMWF WAM (`ecmwf_wam01`) is all-null
  on all 11 model days archived through 2026-12-17. Such a source is
  labeled all-null in coverage, absent from ranked tables, and
  returns only after it serves non-null values for a declared run of
  consecutive archive days: 7 consecutive days non-null at at least
  4 of 5 spots (D10, accepted, matching the collector-repair pass
  test in swarm review 1 item 2).
- A source named in the rules but not archived (GFS Wave and NWPS
  today) is listed as not archived, with no cell. Naming a source in
  this file does not create its data.
- Driver-specific Rule 2 series start at the first driver-recorded
  day. Pre-driver days are excluded from driver cells, not pooled
  into them under a "mixed drivers" label. The pooled Rule 2 cell
  keeps its driver provenance note.

**12. Rule 5 packet freeze, incorporated by reference.** Rule 5's
bar is unchanged: pooled Brier skill versus the calibrated flat
72-hour rule at least +0.03 with the storm-bootstrap interval's
lower bound above 0; miss rate at least 10 points under the rule's;
skill versus persistence above 0; and until samples exist, no water
accuracy claim is made anywhere. What v3 adds is the freeze
requirement: the scoring packet defined in
`research/RULE5_PACKET_BRIEF.md` (private probability mirror with
hash commitment, public level-to-probability fallback derived only
from historical out-of-fold predictions, storm definition, join
keys, county-forced-day handling, miss denominator, multi-winter
decision rule with alpha spending) must be frozen, dated and
committed before the first 2026-27 BeachWatch results are joined to
the archive. The join refuses to run against an undated or
post-dated packet. The v1 wording "the archived level stands as the
prediction" is superseded prospectively: from the packet's freeze
date the archived risk r is the prediction, archived privately with
public hash commitments; archive days before the mirror exists are
scored only through the packet's frozen level-to-probability
fallback. Threshold policy is not changed by this clause and stays
parked to its own checkpoint. Water copy is unchanged: no figure,
label or note under this rule asserts that water is clean, safe, or
an all-clear.

**13. Rule 7 archive discipline.** Rule 7's forecast quantity, truth,
metrics, floors, calibration separation, privacy rules and labeling
are unchanged. V3 incorporates the archive discipline that makes the
rule computable, per `research/FACE_ARCHIVE_BRIEF.md` as built:

- The face forecast is archived as issued: exact per-break hourly
  ranges [F_lo, F_hi], set height (recorded, not scored), issue
  time, engine version and code hash, leads 0-72 h, in a private
  exact archive. A daily public SHA-256 hash-chained commitment
  (`data/face-archive/commitments.jsonl`) proves each day existed as
  issued. A delayed coarsened cluster archive is the only public
  range data. Public exact per-break ranges are not published,
  because they would invert to fitted per-break factors; public
  reproducibility of exact values is explicitly not claimed, and
  Rule 7 results are labeled "scored from hash-committed private
  archive; metrics at cluster level".
- Genesis is the 2026-12-17 evening capture, live from that date,
  daily thereafter aligned to the verification collector. A failed
  capture is a labeled hole in both archive and commitments; the
  chain continues past it. Holes are permanent once committed.
- Matching and reconstruction follow Rule 7 as written (same break,
  forecast hour equal to the record's hour on its date, daylight
  only, edit window, weighting rules). A Rule 7 cell must
  reconstruct from the private archive alone, nothing recomputed;
  recomputing a past range with current code is not the forecast
  that was issued and is never scored as one.
- Engine versions are separate sources, never pooled, in the archive
  as in scoring. A parameter change is a new source whether or not
  it ships.
- Sub-floor cells show "not enough reports yet" without the count,
  in `scores.json` as everywhere else (clause 1). No per-break or
  per-day check-in count appears in any output.

**14. Champion/challenger alpha spending.** Descriptive scores
publish on the 30-day floor cadence; that is not a decision.
Promotion and adoption decisions (a challenger engine, model or
source replacing a champion, or a claim that one source beats
another) spend from a declared error budget:

- One champion/challenger family at a time. Every candidate is
  entered in a registry (version, code hash, start date) before its
  first scored day. Selecting the best of k candidates on a period
  and testing it on the same period is forbidden; selection and
  confirmation periods are disjoint. Stopped candidates stay in the
  registry with their outcome; nothing is silently dropped.
- Decision looks occur at declared information points only:
  two-sided family alpha 0.05,
  Lan-DeMets O'Brien-Fleming spending, looks at 30, 60, 90 and 180
  scored issue days for Hs claims, with matched-record and storm
  equivalents pre-declared per rule for face and water claims;
  cumulative alpha spent approximately 0.0000 / 0.0007 / 0.0056 /
  0.0500, exact boundaries computed by the scorer from the spending
  function and recorded with the run) (D11, accepted).
- Promotion requires all of: the paired-difference statistic
  (clause 5) crosses the look boundary; the point estimate exceeds
  delta_min; width and coverage guardrails named in the relevant
  rule are not violated; and no regime cell (frozen tercile, sector,
  lead) degrades beyond a pre-declared tolerance.
- Futility: a candidate stops at a look if conditional power for
  delta_min at the final look falls below 20 percent.
  (D12, accepted).
- Peeks between looks for safety or regression are allowed and
  logged; any adoption-relevant look off schedule spends alpha as if
  it were the next scheduled look. Recycling one champion's scored
  days across many challengers is capped at 2 families per quarter
  against the same champion period (D13, accepted).
- Shadow scoring against MOP nowcast is a divergence monitor labeled
  model-as-truth wherever it appears, never a promotion gate and
  never in a ranking table with observed-truth cells. Promotion is
  against observed truth or samples only: T1/T2 for Hs claims,
  Rule 7 reported size for face claims, Rule 5 samples for water.

---


**15. Rule 4 cap-state definition (D14).** The Rule 4 capped/uncapped
split is redefined to the cap the user actually saw: runoff dirty or
raining anywhere; outlook high anywhere; outlook elevated at outlet
breaks only (Kevin's 2026-12-03 cap decision; outlet breaks are
River Jetties, Salt Creek, Aliso Beach, Poche Beach, Doheny State
Beach, San Onofre, Cottons, Upper Trestles, Middles, Lower Trestles
and Church). The v2 scorer flagged elevated everywhere, broader than
the product cap. December counts are restated under this definition
in the restatement below.

## Restatement (v3)

**What is restated.** Every count the v2 scorer produced from the
2026-12-03 to 2026-12-17 archive, under v3 definitions, by the v3
scorer run at adoption (2026-12-17). Counts below are the implemented
v3 counts.

**Counts that carry over unchanged:**

- Archive: 15 daily snapshots, 2026-12-03 to 2026-12-17.
- Coverage: Open-Meteo section absent on 3 of 15 days (Dec 3, 5, 17;
  HTTP 429); CDIP forecast hours awaiting their nowcast day: 1,140
  at the 2026-12-17 run.
- Largest cell: 13 issue days (CDIP MOP forecast vs T1, lead
  0-24 h; SRF period 1 also carries 13 issue days with truth, period
  2 carries 12). No Rule 1, 2, 6 or 7 cell meets its minimum. Rule 5
  absent from `scores.json`, not computable, no water accuracy claim
  made.
- Rule 7: face archive live from the 2026-12-17 genesis capture;
  matched records below floor, shown without a count.

**Counts that change meaning or value under v3:**

- Every `n_days` is renamed from "distinct target days" (v2 text) to
  distinct issue days (clause 2), with distinct target days reported
  secondarily. Complete-bin exclusion (clause 3) reduced counts where
  bin windows had not elapsed or truth coverage did not extend past
  bin end; excluded issue days are listed by date in the coverage
  block. Headline restated counts: Rule 1 pooled lead 0-24 h n = 1,056
  over 11 issue days; Rule 2 lead 0-24 h n = 440 over 11 issue days;
  Rule 6 CDIP vs T1 lead 0-24 h n = 520 over 13 issue days; Open-Meteo
  best match (resolved to MFWAM) vs T1 lead 0-24 h n = 960 over 10
  issue days. All counts only; no metric publishes.
- Rule 3 counts (v2: flagged and posted 10, flagged not posted 44,
  not flagged posted 0, neither 405, over 459 counted break-days) do
  not carry over. They double-count the five core breaks on library
  days under two flag definitions, and the matcher behind them is
  the unfrozen production matcher with measured misses. The v2
  figures are withdrawn as uninterpretable. Restated under v3, one
  row per break-day under the frozen table, pooled: flagged and
  posted 11, flagged not posted 34,
  not flagged posted 5, neither 320,
  unknown posted 0, unknown not posted
  5 (375 break-days). Core and library strata
  and the next-day sensitivity are reported separately in
  `scores.json`. The Seal Beach posting matches Seal Beach Pier; the
  Broadway Creek advisory is listed explicitly as no-break.
- Rule 4's capped/uncapped split is restated under the D14 cap
  definition (clause 15): capped spot-days 19 (all "Skip it");
  uncapped 56 ("Good to go" 24, "Pick your window" 28, "Skip it" 4).
  No v2 Rule 4 figure was gated by a minimum and none is retracted;
  the split now matches the cap the user saw.
- Diagnostics: direction-sector strata carry over as counts;
  period-band strata are withdrawn as miscomputed (clause 6);
  tercile strata are withdrawn until frozen thresholds are printed
  (clause 7), because their edges moved with the sample.

**Output changes versus v2, exhaustively:**

1. Below-minimum metric, interval, skill, ratio and diagnostic
   values become null; counts remain where publishable (clause 1).
2. `n_days` means issue days; distinct target days appear as a
   secondary count (clause 2). Complete-bin exclusions are listed by
   date in coverage (clause 3).
3. Intervals come from moving-block resampling; block length, seed,
   `generated_at` and `rules_version` are recorded (clauses 1, 4).
4. Ranking statements come from paired differences against delta_min
   with Holm adjustment; marginal-interval non-overlap statements
   disappear (clause 5).
5. Period-band diagnostics use swell period, within lead bin;
   pooled-across-lead diagnostics disappear (clause 6).
6. Tercile diagnostics use frozen printed thresholds or do not
   appear (clause 7).
7. Rule 3 is one row per break-day under a frozen printed matcher,
   with unknown category, strata separated, time-to-flag reported
   (clause 8).
8. SRF output is period 1 and period 2 cells, one row per
   issue-target pair, both sets phrasings parsed, T1 as mean of buoy
   means (clause 9).
9. Climatology cells and skill versus climatology disappear from
   T1 (offshore) tables; they remain where truth is at the MOP point
   (clause 10).
10. Identical named sources merge into one labeled source; all-null
    and not-archived sources appear in coverage with those labels
    and in no ranked table; driver cells exclude pre-driver days
    (clause 11).
11. Rule 5 remains absent from output until the packet is frozen and
    samples are joined under it; then it appears only as the packet
    defines (clause 12).
12. Rule 7 output appears only above floor, at cluster level,
    labeled as scored from the hash-committed private archive
    (clause 13).
13. Promotion decisions, when any exist, report the look, the alpha
    spent and the boundary crossed (clause 14).

**Exposure restatement.** Between the first v2 `scores.json` and v3
adoption, below-minimum metric values were present in a committed
file marked `published: false`. They were never publishable under
the rules then in force and are not cited anywhere as results; v3
records that the gating was presentational, removes the values, and
does not describe the episode as suppression. No publishable figure
is retracted by this restatement, because no cell had reached its
minimum. The withdrawn v1 figure (minus 1.257) stays withdrawn and
does not reappear.

## Rules v3.1 (2026-12-29): days without county data

This changes one thing in v3 clause 8 (Rule 3). Everything else in v3
stands.

**What happened.** On 2026-12-19, 2026-12-25 and 2026-12-28 the county
site answered HTTP 202 with an empty page. The collector accepted it and
the archive files say `ok` with no text under any heading. Under v3 those
days would have been counted as "not posted" at every break. For
2026-12-25 that is very likely false: the Dec 24 and Dec 26 pages both
carry the San Juan Creek and Aliso Creek postings dated 12/23/2026.

**The rule.** A day has county data only if its county section is `ok`
and closures, warnings and advisories were all found with text. The page
prints a sentence under every heading even when nothing is posted, so
empty text means the page was not read. On a day without county data,
every break-day counts as `no_county_data`, a separate reported category.
It is never "not posted" and it never enters the 2x2. The next-day
sensitivity applies the same test to the next day's page. The dates are
listed in `no_county_data_days`.

The archive files for those days are not edited. The ledger audit still
lists them as heading misses.

**Restatement.** No published number changes. The committed `scores.json`
covers 2026-12-03 to 2026-12-18, and every one of those days has a
readable county page. The new category is zero throughout.

## System change note (2026-12-30): not a rule change

No scoring rule, matcher or published number changes here. The system
being scored does, from the first archive day after this code is
deployed:

- A county posting forces the outlook to "high". The live matcher now
  also reads Seal Beach postings and Newport's numbered streets. At those
  breaks Rule 3 will show "flagged" on posted days by construction. Read
  any rise in agreement as our copy of the county's page getting better,
  never as skill. `county_posted` in the archive marks those rows.
- The outlook remembers storms at all three nearby gauges. Expect more
  flagged days after rain.
- The frozen v3 matcher still misses "between 15 th and 16 th Streets".
  Changing it needs a new dated version, so it stays as it is.

## Rules v3.2 (2026-12-30): the 30-day county count starts again

This changes one thing: which days count toward the ledger audit's
30-day pass. Everything else in v3 and v3.1 stands, the matcher
included.

**What happened.** The count began on 2026-12-19. That day, 2026-12-25
and 2026-12-28 were archived with an empty county page. Counting them
would credit days on which nothing could have been missed because
nothing was read.

**The rule.** The count starts again on 2026-12-30, the first morning
after the collector learned to retry an empty page. Only days with a
readable county page (v3.1) count. An unreadable day is listed in
`no_county_data_days`. It is not a pass day and not a miss, so the pass
takes 30 readable days however long that needs. The earliest possible
date is 2027-01-28.

**Restatement.** No published number changes. The audit had not passed,
and no result from it was ever published.
