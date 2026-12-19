# Model shadows, Batch B (items 9-10)

Date: 2026-12-18. Approved by Kevin 2026-12-18 (swarm review 1
items 6-7). Status: shadow and harness only. Nothing live changes,
no verdict, cap, outlook level, or wire shape changes, and no
scoring rule is edited by this document. Face output keeps its
uncalibrated label. No water accuracy claim is made anywhere.
Implementation lives in private staging; this summary is scrubbed:
no fitted parameters, no per-break or per-day check-in counts, and
public reproducibility of exact shadow values is not claimed.

## 9. Statistic-identity face model (shadow)

Estimand: the predictive distribution of reported most-sets face
height, meaning the Rule 7 check-in size band a person reports.
Not Hs, and not set max; no truth measures either of those as a
face height.

Architecture, as built in shadow:

- Nearshore model Hs and period set the latent face scale, with a
  bounded period factor. The scale is pushed shoreward through a
  depth limit, so larger days narrow against the cap instead of
  scaling linearly without bound.
- Tide enters through water depth only, with datum-consistent
  water level. Absolute tide or residual is not a generic
  covariate. Bar depth is scenario-only until bathymetry or a
  passed fit exists.
- Spectral partitions are diagnostics and uncertainty inputs only:
  disagreement among partitions widens the predictive spread.
  Partition heights are never summed, in quadrature or otherwise,
  into a breaker height, and they never move the location of the
  distribution. A test pins both properties.
- A reported-statistic layer (observer bias and spread in log
  space) maps latent face height to the reported band. It may be
  fitted only on check-in bands dated strictly before a
  pre-declared cutoff, per Rule 7 calibration separation; records
  on or after the cutoff are a hard error, not silently dropped.
  Current state: not enough reports yet, below the Rule 7 floor,
  so no fit on real check-ins is claimed. The layer is exercised
  by simulation calibration only: synthetic bands generated from a
  known layer are recovered by the fitter within tolerance, for
  both bias signs, and randomized probability-integral-transform
  values are uniform under the generating layer.

Scoring, pre-registered here before any scored record exists:

- Ranked probability score, computed only from an explicit
  probability distribution over all five Rule 7 bands. A point or
  range forecast cannot enter this score by construction.
- Winkler interval score at one declared nominal level. The level
  is a required argument with no default in code; declaring it is
  Kevin's decision (see open decisions).
- Coverage and mean width reported jointly, always together, so
  width cannot buy coverage unseen.
- A hard width cap, if one is ever displayed, is a display choice
  scored separately. It is never a promotion gate: the promotion
  gate function has no width-cap input, and a test pins that.
- Promotion gate: out-of-sample RPS beats both the constant-band
  and persistence baselines with the paired interval excluding
  zero, and empirical coverage inside its binomial interval at the
  declared nominal level. Fail, and the uncalibrated label stays.
  Champion/challenger discipline (rules v3 clause 14) governs any
  promotion decision; shadow scoring against model-as-truth
  output is a divergence monitor, never a gate.

## 10. Water concentration challenger (harness)

Built under the frozen Rule 5 packet (rule5-packet-v1, frozen
2026-12-18). The dual gate recorded in packet section 8 is a
candidate promotion gate for this challenger only; it is not
adopted into Rule 5, whose bar is unchanged.

Design, pre-registered before any real fit:

- Era stratification is mandatory. The 2024-25 lab-specific
  greater-than-or-equal reporting regime and the 2026 lab/method
  turnover are separate strata with their own offsets, alongside
  station offsets with partial pooling. Pooling the tail across
  reporting regimes would bias it by convention confounded with
  station.
- Interval-censored log-concentration model: each sample
  contributes its exact censoring interval from its qualifier
  (below-limit, above-limit, greater-than-or-equal, exact,
  not-detected). No substituted values. Exceedance probability is
  read off the fitted distribution at the packet threshold of
  104 per 100 mL; rows whose censoring interval straddles the
  threshold have no identified binary label, are excluded from
  binary logloss, and are counted in the report.
- Validation is nested leave-one-water-year-out (water year
  Oct 1 to Sep 30): the outer fold holds out one water year, inner
  folds choose the pooling strength, and the full pipeline
  (standardization, era and station offsets) refits inside every
  fold. Live winters, when they come, are a prospective test of a
  historically fit frozen model and are labeled as such.
- Sampling-intensity weighting is supported, with routine-only and
  unweighted sensitivities reported beside the headline.
- Discharge features are allowed only for gauged systems, zeroed
  elsewhere, with a permutation placebo control in the harness.
  The antecedent catalog effect stays killed: it is not an allowed
  feature, and the harness refuses it.

Pass bar for the challenger (dual gate):

- All-row delta logloss at least 0.005 per sample against the
  baseline, paired cluster-bootstrap interval excluding zero.
- In addition, positive skill on routine non-rain-capped rows
  (storm total below 0.20 in), so skill cannot be earned only on
  days already capped by rain.
- Calibration slope inside 0.7 to 1.4. The harness operationalizes
  "both classes" as the slope holding under both unweighted and
  class-balanced weighting; that operationalization needs
  confirmation before any real run.
- Headline sign stable across the sampling sensitivities.

Data state: no local Enterococcus extract exists in private
staging as of 2026-12-18 (searched). The harness therefore runs on
synthetic fixtures with known structure (rain, tide, and solar
signal; a greater-than-or-equal reporting regime in 2024-25; a
2026 turnover offset; censoring at both ends). On those fixtures
the nested validation recovers the signal and the dual gate
passes; with the challenger signal removed the gate fails; and a
challenger that improves only on rain-capped rows is blocked by
the routine-row gate. These are harness checks, not evidence
about real water. The extract is the gap: sample-level fields
(concentration, qualifier, method, lab, station history) must be
pulled before any real fit, and no fitted parameters from any
future fit enter public files.

## Open decisions (Kevin)

- Headline statistic label for the face distribution.
- The one declared nominal coverage level for interval scoring.
- Sharpness display cap, if any (display only, never a gate).
- Confirmation of the calibration-slope "both classes"
  operationalization before a real water run.

Batch C recommends defaults for the first three; nothing here
pre-empts those recommendations or Kevin's call.
