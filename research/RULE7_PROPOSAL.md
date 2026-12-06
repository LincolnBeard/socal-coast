# Rule 7 (PROPOSAL): face-height forecasts vs check-in size bands

**Status:** draft for the owner, written 2026-12-06 on branch
`claude/engine-upgrade`. Not adopted. `research/scoring-rules.md` is
unchanged. If adopted, the wording below would go into that file
verbatim with an adoption date, and the date would be its
pre-registration date. No Rule 7 score has been computed.

**Why now:** the offline engine (`server/engine/`) produces a face
range (face_min to face_max, with face_set) per break and hour. Rule 6
scores Hs claims against Hs truth and forbids scoring a surf-unit claim
against Hs. The only face-height truth the project owns is the
check-in Q2 size band. Rule 7 scores face claims against that truth and
nothing else.

## Rule 7: face-height claims vs check-in size bands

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

## Gate at the time of writing

The archive holds 1 usable size band (54th Street, 2026-12-04, band 1)
and one test record. Rule 7, if adopted today, would publish counts
only, and would publish nothing at all until 30 records exist, because
publishing a count below the threshold is itself withheld.

## Open choices for the owner

- Whether 5 distinct devices is the right floor (it guards against one
  enthusiastic surfer defining truth), or whether that is too strict
  for a small user base.
- Break clusters: the four above, or per break once samples allow.
- Whether the engine's face_set should be scored against band 4
  ("overhead and up") as a separate exceedance check.
