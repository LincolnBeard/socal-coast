# Runoff outlook: calibration refit (v2 parameters)

Date: 2026-12-04. Research only. Follows research/OUTLOOK_CALIBRATION_BRIEF.md and fixes the calibration defect in research/outlook-model-spec.md section 3.5. No app or server code changes. The v2 parameter file and each break's fitted curve stay private (Kevin's private staging). Like the spec, this document shows only counts, coast-wide aggregates, and validation scores.

## 0. Pre-registration (written 2026-12-04 12:38 PST, before any v2 fit was run)

This section was written after the rebuilt pipeline reproduced v1 (section 1) and before any day-bin estimate was computed. Nothing below was changed after fitting. Any deviation found later is listed in section 7 and does not replace this text.

**Estimand.** For a fitted break and storm day t (days since the storm's last wet day, as in spec 1.2), r'(t) is the probability that the break's station set fails on day t (worst of day, Enterococcus > 104 per 100 mL, spec 1.1). This applies after a catalog storm (>= 0.20 in) and before the next catalog storm starts. It is what r(t) is supposed to mean and what the section 3.5 calibration table measures.

**Day bins.** 0, 1, 2, 3, 4, 5, 6, 7, 8-10, 11-14, 15-21, over 21. A sample enters at most one storm: the most recent catalog storm whose end is on or before the sample date, and only if the next storm has not started.

**Resample-after-failure: an explicit sampling model (inverse-propensity weighting).** The county resamples sooner after a failing result, so later days are over-represented for storms that already failed. Each storm day t at a set is given a state s(t), the result of that storm's most recent earlier set sample: *none* (no earlier sample in this storm), *pass*, or *fail*. For each set, the propensity pi(set, s) is the fraction of storm days in state s on which the set was sampled. It is estimated over days 0 to 21 of every storm window (spec 1.3 window: censored the day before the next storm starts), using the training years only. Each sample is weighted w = 1 / pi(set, s(t)), with the weight capped at 20. Bin rates are weighted rates, sum(w * y) / sum(w). This targets the fail rate per storm day, as if every storm day had been sampled, assuming sampling depends on the storm's latest result and nothing else unobserved. The per-break and coast-wide curves use the same weights. Section 3 reports the unweighted day 0-1 estimate beside the weighted one, as a description of what the weighting does. It is not a variant to choose between.

**Coast-wide curve.** For each bin, the weighted rate pooled over every sample in that bin at all 22 distinct station sets that are fitted or partial (each set counted once, even when several breaks share it).

**Shrinkage.** For break k and bin j, let n_kj be the number of distinct storms with at least one sample in the bin at that break. Then

```
r'_kj = (n_kj * rhat_kj + K * rcoast_j) / (n_kj + K),   K = 10 storms
```

A break with 10 sampled storms in a bin gets half its own rate and half the coast's. With 40 storms it keeps 80% of its own. When n_kj = 0, r'_kj = rcoast_j. When the coast-wide bin is empty too, r'_kj is the v1 curve's r(t), using the overall p, at the bin's first day. K is fixed here and is not tuned.

**Monotonicity and re-expression.** For each break, r' over the twelve bins is made non-increasing by weighted pool-adjacent-violators (weights n_kj + K). Each bin's value applies to every day in it. Then, per spec brief step 5,

```
S'(t) = clamp( (r'(t) - b) / (p * (1 - b)), 0, 1 )
```

uses the break's overall p (`p_exceed.rate`, not the storm-size bucket p, even at the 6 bucketed sets) and its baseline b. A final running minimum guarantees S' never increases. S' is written to `clearance.km_optimistic` as [day, value] pairs for days 0 to 22, with day 22 standing for "over 21". `p_exceed`, `dry_baseline`, `status`, `outlet`, `pin`, the pessimistic curve, and every other field are copied from v1 unchanged. Partial and insufficient-data breaks are not touched.

**Validation.** Leave one water year out (18 refits), the same protocol that reproduced v1 in section 1. In each fold the whole procedure (propensities, coast-wide curve, shrinkage, PAVA, conversion, and v1's own p and b refit) uses only the training years. The primary scoring is the v1 protocol exactly, so before and after are on the basis of the published figures: post-storm days 0-14, calibrated rule and persistence out of fold, and v1's set keying. A secondary scoring uses the 22 de-duplicated sets (section 1 explains the duplication). Both are reported.

**Success bar** (from the brief, fixed): on the primary scoring, (1) the pooled day 0-1 calibration gap, observed minus mean predicted r, is within 0.05 in absolute value; (2) post-storm Brier skill against persistence stays above 0 (point estimate); and (3) the post-storm miss rate (failing samples called low) is no higher than v1's 0.305. If any one fails, the v2 parameters do not ship, and no other variant is tried.

## 1. Rebuilding the pipeline, and the reproduction gate

The original scripts and joined dataset were not saved (spec section 7). They were rebuilt per section 7 and now live in private staging: `scripts/01`-`05`, `outlook_lib.py`, `eval_lib.py`, and `data/`.

- **Pull.** CKAN SQL via curl, both resources, `Program = 'BeachWatch'`, Orange County project, Enterococcus: 133,256 rows across 221 stations, 2010-01-04 to 2026-10-21. Both counts match spec 1.1 exactly.
- **Rain.** IEM ASOS hourly `p01i` for SNA and NFG, routine and special reports, taking the max per clock hour and summing to Pacific days.
- **Storm starts** (used only for censoring) come from the IEM storm (>= 0.20 in) ending within 2 days of the catalog end. When no IEM storm qualifies (7 SNA and 12 NFG catalog storms, where IEM totals run a few hundredths low), the start is found by walking back from the catalog end over consecutive wet days. This tiered rule is the only one that reproduced v1. Matching against any wet run, or always walking back, missed 1 and 27 breaks respectively.

**Gate 1, the fit:** all 32 fitted and partial breaks reproduce every field in the v1 file exactly. That covers 256 field groups: sample and storm counts, bucket counts, trend p, use_buckets, every (L, F) interval, both KM curves, medians and quantiles, dry-baseline counts, and cadence.

**Gate 2, held-out evaluation, post-storm days 0-14 (the scope of every success-bar metric):**

| | v1 file | Rebuilt |
|---|---|---|
| Samples (fails) | 7855 (784) | 7855 (784) |
| Brier model / rule / persistence | 0.081532 / 0.085573 / 0.087128 | 0.081532 / 0.085574 / 0.087129 |
| Skill vs rule, vs persistence (point) | +0.0472 / +0.0642 | +0.0472 / +0.0642 |
| Miss: rule / model | 0.4477 / 0.3048 | 0.4477 / 0.3048 |
| False alarm: rule / model | 0.2168 / 0.3161 | 0.2168 / 0.3161 |
| Calibration table (spec 3.5), all six bins | as published | identical to two decimals, same bin counts |

The bootstrap intervals differ in the second decimal because the resampling draws differ (v1's seed was not recorded). The all-days scope reproduces to 28,381 samples (1,591 fails) against v1's 28,359 (1,592). Its Brier scores agree to within 0.0001. I could not identify the rule that removed the other 22 samples (0.08%). No success-bar metric uses that scope.

Getting to an exact reproduction turned up three facts about the v1 evaluation that the spec does not state:

1. **Two station sets were counted twice.** v1 keyed sets by station list order, so 6S/9S and 9S/6S, and 27S/29S and 29S/27S, were scored as four sets rather than two. The published 7,855 post-storm samples include 766 duplicates (388 + 378), so 7,089 are distinct. The secondary scoring below removes them.
2. **"Post-storm" means days 0-14 and before the next storm starts.** The competitors were calibrated out of fold, on the other 17 water years, pooled over all samples not inside a storm already under way.
3. **Partial breaks were scored with their KM curves**, while the server uses the flat 72 h clock at partials. This affects 3 sets (OLB05, OLB05/HEISLRZ, S-19). The v1 protocol is kept for comparability, and partials are identical before and after.

## 2. Verdict

**Fails the bar. The v2 parameters do not ship.** Two of the three pre-registered conditions fail:

| Success bar (primary scoring) | v1 | v2 | Pass? |
|---|---|---|---|
| Day 0-1 gap, observed minus predicted, within 0.05 | +0.092 | +0.088 | **no** |
| Post-storm skill vs persistence above 0 | +0.064 | +0.084 | yes |
| Post-storm miss rate no higher than 0.305 | 0.305 | 0.432 | **no** |

The day 0-1 gap closed by 0.004 of the 0.042 needed. The cause is structural, not statistical (section 4). The day-bin estimator recovers the day 0-1 rate almost exactly (0.270 predicted against 0.273 observed), but the existing schema, `r = p*S + (1 - p*S)*b` with S capped at 1, cannot express a day-0 risk above p + (1 - p)*b. At 69% of day 0-1 samples, the break's overall p is below its observed day-0 fail rate. The brief requires p to stay unchanged, so within this schema the under-call at days 0-1 cannot be fixed.

What got better: days 2-14 are now calibrated (the over-call is gone), Brier improves, skill against both competitors rises, and false alarms halve. What got worse: misses. Once r at days 2-14 is calibrated, it sits at 0.03-0.07, under the fixed elevated line of 0.10, so the scattered late failures (5-6% of samples) are now called low.

## 3. Day-bin estimates

**Coast-wide** (22 sets, all years, full data). Storm-set pairs means distinct storms with a sample in the bin, summed over sets.

| Day | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8-10 | 11-14 | 15-21 | >21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Storm-set pairs | 507 | 647 | 601 | 564 | 635 | 508 | 446 | 454 | 1049 | 988 | 1367 | 1174 |
| Samples | 507 | 647 | 601 | 564 | 635 | 508 | 446 | 454 | 1401 | 1326 | 2109 | 16391 |
| Fail rate, unweighted | 0.331 | 0.241 | 0.120 | 0.067 | 0.072 | 0.063 | 0.065 | 0.051 | 0.061 | 0.061 | 0.050 | 0.038 |
| Fail rate, IPW (as fitted) | 0.322 | 0.236 | 0.110 | 0.055 | 0.067 | 0.060 | 0.070 | 0.062 | 0.062 | 0.061 | 0.050 | 0.037 |

The real curve is a cliff, not the slow decay v1 assumed. A third of day-0 samples fail and a quarter on day 1. By day 3 the rate is back to about 6%, and it stays there through day 21, just above the dry baseline.

**What the resample weighting did** (pre-registered report item). It moved day 0 from 0.331 to 0.322 and day 1 from 0.241 to 0.236, lowering the day 0-1 estimate by about 0.01. The effect is small because propensity barely depends on the last result in these windows. Median sampling propensity across sets is 0.23 per storm day with no earlier sample in the storm, 0.18 after a pass, and 0.25 after a fail. After a failure the county samples the set about 1.4 times as often as after a pass, which is real, but small next to the cliff itself. Inside the held-out folds, the break's own weighted day 0-1 rate averaged 0.273 against 0.275 unweighted.

**Per break.** Each break's fitted rates and curves are private model parameters under the lockdown. They are in `outlook-calibration-refit-private.json` in private staging and not here. The counts behind them are below: distinct storms sampled per bin, which is n in the shrinkage formula. Bins where the shrunk, monotone r' hit the S' = 1 ceiling are marked.

| Break (station set) | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8-10 | 11-14 | 15-21 | >21 | Hit ceiling |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Seal Beach Pier (OSB04/05) | 9 | 25 | 21 | 16 | 18 | 18 | 13 | 8 | 43 | 36 | 61 | 54 | d0, d1 |
| Bolsa Chica (39N) | 27 | 45 | 39 | 28 | 32 | 29 | 20 | 23 | 53 | 40 | 63 | 55 | d0, d1 |
| Huntington Cliffs (27N) | 27 | 45 | 38 | 28 | 32 | 29 | 20 | 23 | 54 | 40 | 63 | 55 | d0 |
| Huntington Pier / HB Pier (15N) | 27 | 45 | 38 | 28 | 32 | 29 | 20 | 23 | 53 | 40 | 63 | 56 | d0, d1 |
| Magnolia Street (3N/6N) | 43 | 54 | 54 | 42 | 45 | 43 | 35 | 31 | 59 | 49 | 65 | 56 | none |
| River Jetties (0/SAR-N) | 42 | 54 | 54 | 42 | 44 | 40 | 32 | 31 | 59 | 47 | 65 | 56 | d0 |
| 56th / 54th Street (3S/6S) | 35 | 34 | 37 | 32 | 30 | 23 | 24 | 25 | 53 | 45 | 65 | 56 | d0, d1 |
| Newport low 30s, 40th, 36th (6S/9S) | 35 | 34 | 37 | 32 | 31 | 23 | 24 | 25 | 53 | 46 | 65 | 56 | d0, d1 |
| Blackies / Newport Pier / 15th (15S) | 34 | 34 | 37 | 32 | 30 | 23 | 24 | 25 | 53 | 44 | 65 | 56 | d0 |
| The Wedge / Corona del Mar (27S/29S) | 34 | 34 | 37 | 32 | 30 | 23 | 24 | 25 | 53 | 43 | 65 | 56 | d0 |
| Crystal Cove (39S/ONB39) | 33 | 34 | 37 | 32 | 30 | 23 | 24 | 25 | 53 | 43 | 65 | 56 | d0 |
| Thalia Street (S16/VICTRAZ) | 13 | 23 | 15 | 27 | 28 | 15 | 22 | 18 | 47 | 38 | 61 | 53 | d0, d1 |
| Agate Street (S15/PEARLZ) | 11 | 20 | 16 | 23 | 21 | 9 | 18 | 13 | 34 | 35 | 51 | 48 | d0, d1 |
| Brooks Street (S7/S9) | 17 | 34 | 27 | 28 | 25 | 14 | 20 | 17 | 41 | 51 | 62 | 53 | d0, d1 |
| Aliso Beach (S9/S10) | 17 | 34 | 27 | 28 | 25 | 14 | 20 | 16 | 41 | 51 | 62 | 53 | d0, d1 |
| Salt Creek (S2/OSL25) | 18 | 22 | 21 | 30 | 35 | 24 | 26 | 25 | 52 | 60 | 70 | 51 | d0 |
| Doheny State Beach (S-0/S-3) | 25 | 23 | 22 | 13 | 32 | 23 | 18 | 19 | 45 | 59 | 62 | 53 | none |
| Poche Beach (S-15) | 15 | 14 | 10 | 13 | 24 | 27 | 12 | 17 | 45 | 53 | 60 | 49 | none |
| San Clemente State Beach (S-21/S-23) | 16 | 14 | 10 | 17 | 21 | 26 | 10 | 16 | 44 | 52 | 58 | 49 | d0, d1 |

16 of 19 fitted sets hit the ceiling on day 0, and 10 also on day 1. The three that never do are the chronic, high-p sets (Magnolia, Doheny, Poche).

## 4. Why days 0-1 did not move

Pooled over the 1,291 held-out day 0-1 samples (primary scoring), here is the mean predicted risk after each step of the pre-registered method:

| Step | Mean predicted r, days 0-1 |
|---|---|
| Observed fail rate | 0.273 |
| Break's own rate, unweighted | 0.275 |
| Break's own rate, IPW | 0.273 |
| After shrinkage toward the coast (K = 10) | 0.270 |
| After PAVA (non-increasing) | 0.270 |
| After the S' clamp, with overall p | 0.193 |
| As served (bucket p at the 6 bucketed sets) | 0.186 |

Every statistical step is on target. All of the loss happens where the curve is re-expressed in the existing schema. p is the share of storms with any failure in days 0-7, among storms sampled at all in that week. Storms sampled on day 0 are much dirtier than that average (coast-wide, 33% of day-0 samples fail, while the median open-coast p is 0.12). So the ceiling p + (1 - p)*b sits well under the real day-0 rate. At the bucketed sets, the server then multiplies the curve by the bucket p, which takes another 0.007 off the pooled day 0-1 mean.

Any fix needs a schema or server change, which this brief ruled out. The options are a day-0 risk that is not bounded by p, a stored r'(t) served directly, or a re-derived p. That decision is Kevin's.

## 5. Validation, before and after

Leave one water year out, 18 refits, with everything refit inside each fold. The interval is 95%, bootstrapped over water years, with the same seed for v1 and v2.

**Primary: v1 protocol (the published basis).**

| Scope | Model | Samples (fails) | Brier model / rule / persistence | Skill vs rule | Skill vs persistence | Miss: model / rule | False alarm: model / rule |
|---|---|---|---|---|---|---|---|
| Post-storm d0-14 | v1 | 7855 (784) | 0.0815 / 0.0856 / 0.0871 | +0.047 [-0.032, +0.090] | +0.064 [+0.036, +0.087] | 0.305 / 0.448 | 0.316 / 0.217 |
| Post-storm d0-14 | v2 | 7855 (784) | 0.0798 / 0.0856 / 0.0871 | +0.068 [+0.036, +0.089] | +0.084 [+0.046, +0.132] | 0.432 / 0.448 | 0.166 / 0.217 |
| All days | v1 | 28381 (1591) | 0.0489 / 0.0510 / 0.0501 | +0.042 [-0.017, +0.078] | +0.023 [+0.007, +0.040] | 0.635 / 0.728 | 0.089 / 0.057 |
| All days | v2 | 28381 (1591) | 0.0484 / 0.0510 / 0.0501 | +0.052 [+0.017, +0.076] | +0.033 [+0.010, +0.064] | 0.711 / 0.728 | 0.046 / 0.057 |

**Secondary: 22 de-duplicated sets.**

| Scope | Model | Samples (fails) | Brier model / rule / persistence | Skill vs rule | Skill vs persistence | Miss: model / rule | False alarm: model / rule |
|---|---|---|---|---|---|---|---|
| Post-storm d0-14 | v1 | 7089 (731) | 0.0837 / 0.0881 / 0.0897 | +0.049 [-0.038, +0.095] | +0.066 [+0.036, +0.087] | 0.283 / 0.458 | 0.338 / 0.214 |
| Post-storm d0-14 | v2 | 7089 (731) | 0.0817 / 0.0881 / 0.0897 | +0.072 [+0.036, +0.093] | +0.089 [+0.054, +0.131] | 0.424 / 0.458 | 0.167 / 0.214 |
| All days | v1 | 25778 (1511) | 0.0510 / 0.0533 / 0.0522 | +0.042 [-0.019, +0.079] | +0.023 [+0.009, +0.039] | 0.629 / 0.738 | 0.094 / 0.056 |
| All days | v2 | 25778 (1511) | 0.0504 / 0.0533 / 0.0522 | +0.054 [+0.017, +0.078] | +0.035 [+0.014, +0.065] | 0.711 / 0.738 | 0.046 / 0.056 |

The secondary scoring agrees with the primary on every bar condition: gap +0.089, skill vs persistence +0.089, miss 0.424 against v1's 0.283.

**Calibration by day bin, pooled** (primary; observed / mean predicted r, samples in brackets):

| Days | 0-1 (1291) | 2-3 (1303) | 4-5 (1250) | 6-7 (998) | 8-10 (1556) | 11-14 (1457) |
|---|---|---|---|---|---|---|
| v1 | 0.273 / 0.182 | 0.094 / 0.124 | 0.062 / 0.110 | 0.053 / 0.088 | 0.061 / 0.077 | 0.057 / 0.077 |
| v2 | 0.273 / 0.186 | 0.094 / 0.097 | 0.062 / 0.070 | 0.053 / 0.060 | 0.061 / 0.055 | 0.057 / 0.057 |

**The five best-sampled breaks** (secondary scoring, so each set appears once; observed / predicted):

| Break (set, post-storm samples) | Model | 0-1 | 2-3 | 4-5 | 6-7 | 8-10 | 11-14 |
|---|---|---|---|---|---|---|---|
| Magnolia Street (3N/6N, 551) | v1 | 0.26 / 0.33 | 0.12 / 0.27 | 0.11 / 0.23 | 0.05 / 0.17 | 0.09 / 0.15 | 0.09 / 0.15 |
| | v2 | 0.26 / 0.25 | 0.12 / 0.12 | 0.11 / 0.11 | 0.05 / 0.11 | 0.09 / 0.11 | 0.09 / 0.10 |
| River Jetties (0/SAR-N, 538) | v1 | 0.45 / 0.35 | 0.27 / 0.26 | 0.13 / 0.21 | 0.03 / 0.17 | 0.10 / 0.17 | 0.11 / 0.16 |
| | v2 | 0.45 / 0.35 | 0.27 / 0.21 | 0.13 / 0.11 | 0.03 / 0.07 | 0.10 / 0.07 | 0.11 / 0.07 |
| Newport low 30s, 40th, 36th (6S/9S, 388) | v1 | 0.23 / 0.13 | 0.13 / 0.09 | 0.00 / 0.05 | 0.00 / 0.05 | 0.06 / 0.05 | 0.03 / 0.05 |
| | v2 | 0.23 / 0.15 | 0.13 / 0.11 | 0.00 / 0.03 | 0.00 / 0.03 | 0.06 / 0.03 | 0.03 / 0.03 |
| 56th / 54th Street (3S/6S, 385) | v1 | 0.32 / 0.20 | 0.17 / 0.15 | 0.02 / 0.13 | 0.02 / 0.10 | 0.06 / 0.10 | 0.04 / 0.09 |
| | v2 | 0.32 / 0.23 | 0.17 / 0.15 | 0.02 / 0.04 | 0.02 / 0.04 | 0.06 / 0.04 | 0.04 / 0.04 |
| Huntington Cliffs (27N, 384) | v1 | 0.17 / 0.12 | 0.05 / 0.09 | 0.05 / 0.06 | 0.02 / 0.07 | 0.05 / 0.05 | 0.05 / 0.05 |
| | v2 | 0.17 / 0.13 | 0.05 / 0.06 | 0.05 / 0.05 | 0.02 / 0.07 | 0.05 / 0.05 | 0.05 / 0.05 |

Magnolia is the one break that reached its day-0 rate, because its p is high enough that the ceiling does not bind. River Jetties fell from 0.17 to 0.07 at days 8-14, below its observed 0.10-0.11. The PAVA step pools the river mouth's late resurgence (a second failure run about two weeks out, spec 3.4) into a flat tail.

**Where the misses moved** (primary, post-storm; failing samples called low):

| Days | 0-1 | 2-3 | 4-5 | 6-7 | 8-10 | 11-14 |
|---|---|---|---|---|---|---|
| Fails | 353 | 122 | 78 | 53 | 95 | 83 |
| Called low, v1 | 65 | 33 | 24 | 15 | 56 | 46 |
| Called low, v2 | 44 | 59 | 50 | 35 | 81 | 70 |

## 6. Server-path check (step 7)

The v1 and v2 files were each loaded by `server/coast.py`'s own loader (`SOCAL_OUTLOOK_PARAMS_FILE`, a fresh process per file). They were run through `all_outlooks()` with the gauge feed and county stubbed: one synthetic gauge, no postings, storms of 0.3, 0.75 and 1.5 in, and five rain states each (raining, dry 6 h, 24 h, 48 h, 72 h+).

- **Shape:** identical. Both parse. 15 states × 32 breaks, each with exactly `level`, `window`, `reason`. Partial and insufficient-data breaks are unchanged.
- **all_outlooks():** of 480 break-states, the level changed in 61 and the clearing window in 189. Windows shorten sharply at the creek and drain breaks. For a 0.3 in storm on day 0, River Jetties goes from day 0-15 to day 0-5, Seal Beach from day 0-8 to day 0-3, and Aliso and Brooks from day 1-11 to day 2-2. Doheny's window opens 10 days earlier (still "past day 21, the county decides"). Poche drops from high to elevated.
- **Levels at storm day t, direct calls to coast.py's `_outlook_risk` / `_outlook_level`** (t = 0, 1, 3, 7, 12; 480 cases, 88 changed): on day 0, 3 cases go high → elevated. On day 1, 18 go low → elevated, 8 go elevated → high, and 6 go high → elevated. On days 3, 7 and 12, 47 go elevated → low and 6 go high → elevated.

**Found along the way: the live server can't reach day 3 or later.** `outlook_for()` takes its storm total from the flat engine's 72 h gauge window and its day from the dry-window clock. From hour 72 on, the 72 h total falls under 0.20 in, so the engine says "clean", `storm_in < 0.20`, and r = b. In production, then, the outlook returns to its dry-weather level on day 3 at every break, for v1 and v2 alike. Days 3-21 of the curve reach users only through the clearing-window dates computed on days 0-2. Spec 4's worked examples, with Doheny high through day 10, are not what the server serves. This is outside the brief (no code changes) and is reported for Kevin to decide.

## 7. Where the record is thin

- **Day 0 is the least sampled day that matters most.** Five fitted sets have 15 or fewer storms with a day-0 sample: Seal Beach 9, Agate 11, Thalia 13, Poche 15, San Clemente SB 16. Their day-0 rate is mostly the coast's.
- **The storm-day propensity model is coarse.** It conditions only on the storm's last result. If the county also samples on news the data does not hold (a sewage spill, a lifeguard report), the weighting cannot see it. The weighting moved estimates by about 0.01, so the conclusions do not depend on it.
- **One pooled K.** K = 10 was fixed in advance, not fitted. A different K would shift thin breaks, but it cannot lift the S' = 1 ceiling, which is what decided the result.
- **The PAVA step erases the river mouth's two-week resurgence.** That is a real feature (spec 3.4), and a monotone curve cannot hold it.
- **All-days reproduction is 22 samples short of exact** (section 1). The success bar does not use that scope.
- **Deviations from the brief:** (1) The v2 file is named `outlook-parameters-v2-REJECTED.json` and its `_meta` says not to deploy it, because the run failed. `outlook-parameters.json` and `outlook-parameters-v1.json` are untouched. (2) The brief asked for per-break day-bin estimates in this public report. The fitted values stay in private staging under the CLAUDE.md lockdown, and this report gives per-break counts and coast-wide values, as the v1 spec did. (3) A factual correction to section 1 (the duplicate count) was made after the pre-registration was written and before fitting. Section 0 is unchanged.
