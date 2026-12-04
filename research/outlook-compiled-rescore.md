# Runoff outlook: the compiled format, and the v2 re-score through it

Date: 2026-12-04. Research only. Follows research/OUTLOOK_COMPILED_FORMAT_BRIEF.md. No app or server code changed. The compiled parameter files and every per-break curve stay in Kevin's private staging. As in the spec and the calibration refit report, this document shows only counts, coast-wide aggregates and validation scores.

## 1. Verdict

**Fails the bar. The compiled v2 files do not ship.** They are named `outlook-parameters-v2-compiled-REJECTED.json` and `outlook-params-v2-runtime-REJECTED.json`, and their `_meta` says not to deploy them. Live parameters stay v1.

| Success bar (primary scoring, unchanged word for word) | v1 | v2, old format | v2 compiled | Pass? |
|---|---|---|---|---|
| Day 0-1 gap, observed minus predicted, within 0.05 | +0.092 | +0.088 | **+0.002** | yes |
| Post-storm skill vs persistence above 0 | +0.064 | +0.084 | +0.095 | yes |
| Post-storm miss rate no higher than 0.305 | 0.305 | 0.432 | **0.478** | **no** |

The format was the binding constraint on the day 0-1 gap, and only there. Serving the fit's own day-by-day risk closes the gap almost completely, from +0.088 to +0.002. It does not rescue the bar. The miss rate fails independently of the format, and the compiled curves make it worse, not better. So the format was not the binding constraint on the bar as a whole. The binding constraint is now the miss rate. That conflict sits between a calibrated curve and the fixed elevated line (section 4), and changing the representation cannot touch it.

The secondary scoring (22 de-duplicated sets) agrees on all three conditions: gap +0.008, skill vs persistence +0.099, miss 0.484 against v1's 0.283.

## 2. Method: a representation change only

This is a measurement fix, not a bar change. The Dec 4 calibration refit (research/outlook-calibration-refit.md, section 4) found that every statistical step of the v2 estimation was on target at days 0-1. The break's own IPW rate, shrinkage and PAVA gave a mean predicted r of 0.270 against 0.273 observed over 1,291 held-out samples. All of the loss came when the curve was written back into the component format. The server's formula, r = p*S + (1 - p*S)*b with S <= 1, cannot express a risk above p + (1 - p)*b. That ceiling sat below the shrunk day 0-1 estimate at 69% of day 0-1 samples, which dropped the served mean to 0.193 (0.186 with bucket p). Kevin's decision on Dec 4 was to split the formats: the components stay as the fit's record, and the server looks up a compiled curve of total risk per day.

What changed in this run: held-out predictions for fitted breaks come from each fold's compiled `risk_curve`, looked up the way `server/coast.py` does it (`_outlook_curve`, `_outlook_risk`), instead of from the component formula.

What did not change: the 18 leave-one-water-year-out folds, the day bins, inverse-propensity weighting, shrinkage toward the coast-wide curve (K = 10), PAVA, the thresholds (high at 0.30, elevated at max(0.10, b + 0.05)), post-storm days 0-14, the v1-protocol primary keying and the 22-set secondary keying, the calibrated rule and persistence competitors, the bootstrap seed, and the bar. Partial breaks carry no curve and are scored exactly as before.

**The compiler.** For each fitted break, the shrunk, monotone day-bin estimates (`r_mono`, the same estimates the v2 run produced) are expanded to days 0 through 21, with each bin's value applied to every day in the bin. A running minimum then guarantees the curve never rises. That is a no-op after PAVA, but it is enforced anyway. On the full data the overall curves match the private v2 estimates (`outlook-calibration-refit-private.json`) exactly at all 27 fitted breaks. The ">21" bin is not served, because the format holds days 0-21 and the server clamps t to the last value.

**Bucket curves.** At breaks where `p_exceed.use_buckets` is set, each storm-size bucket with at least 10 sampled storms (the bucket's `storms` count in `p_exceed.buckets`, the original bucketing's threshold) gets its own curve from the same day-bin method run inside the bucket. Two choices the brief left open were made as follows and are recorded here:

- **Propensities** come from the set's whole storm record, not the bucket's. The sampling model conditions on the storm's latest result, and it describes how the county samples the set, not how big the storm was. Estimating it inside a bucket would only make it thinner.
- **The shrinkage target** is the coast-wide curve inside the same bucket, pooled over all 22 sets with the same weights. Shrinking a big-storm bucket toward the all-size coast curve would pull it toward small-storm behavior, which amounts to scaling between buckets, and the brief rules that out. No bin needed the fallback to an empty coast bin.

Bucket curves are emitted only when `use_buckets` is set, because the server matches `risk_curve.buckets` by storm size whether or not `p_exceed` uses buckets.

**Outputs** (private staging): `outlook-parameters-v2-compiled-REJECTED.json` is v1's full structure and values with `risk_curve` added at fitted breaks and the validation stored in `_meta`. `outlook-params-v2-runtime-REJECTED.json` is the compact projection: status, outlet, pin, `p_exceed` rate / use_buckets / buckets (lo, hi, p), `clearance.km_optimistic`, `dry_baseline.rate`, and `risk_curve`. The currently deployed runtime file is not in staging, so the trim follows the brief's field list. The round trip (section 6) shows the server reads the compact file the same as the full one. Scripts: `compiled_lib.py`, `10_compile_v2.py`, `11_rescore_compiled.py`, `12_roundtrip.py`.

## 3. Validation, three ways

Leave one water year out, 18 refits, with everything refit inside each fold. The interval is 95%, bootstrapped over water years, with the same seed for all three. The v1 and v2 rows were recomputed in this run through the same patched risk function, and they reproduce the refit report's numbers exactly. That confirms the patch changes nothing for entries without a curve.

**Primary: v1 protocol.**

| Scope | Model | Samples (fails) | Brier model / rule / persistence | Skill vs rule | Skill vs persistence | Miss: model / rule | False alarm: model / rule |
|---|---|---|---|---|---|---|---|
| Post-storm d0-14 | v1 | 7855 (784) | 0.0815 / 0.0856 / 0.0871 | +0.047 [-0.032, +0.090] | +0.064 [+0.036, +0.087] | 0.305 / 0.448 | 0.316 / 0.217 |
| Post-storm d0-14 | v2, old format | 7855 (784) | 0.0798 / 0.0856 / 0.0871 | +0.068 [+0.036, +0.089] | +0.084 [+0.046, +0.132] | 0.432 / 0.448 | 0.166 / 0.217 |
| Post-storm d0-14 | v2 compiled | 7855 (784) | 0.0788 / 0.0856 / 0.0871 | +0.079 [+0.059, +0.098] | +0.095 [+0.039, +0.169] | 0.478 / 0.448 | 0.163 / 0.217 |
| All days | v1 | 28381 (1591) | 0.0489 / 0.0510 / 0.0501 | +0.042 [-0.017, +0.078] | +0.023 [+0.007, +0.040] | 0.635 / 0.728 | 0.089 / 0.057 |
| All days | v2, old format | 28381 (1591) | 0.0484 / 0.0510 / 0.0501 | +0.052 [+0.017, +0.076] | +0.033 [+0.010, +0.064] | 0.711 / 0.728 | 0.046 / 0.057 |
| All days | v2 compiled | 28381 (1591) | 0.0482 / 0.0510 / 0.0501 | +0.056 [+0.031, +0.071] | +0.037 [+0.006, +0.080] | 0.743 / 0.728 | 0.043 / 0.057 |

**Secondary: 22 de-duplicated sets.**

| Scope | Model | Samples (fails) | Brier model / rule / persistence | Skill vs rule | Skill vs persistence | Miss: model / rule | False alarm: model / rule |
|---|---|---|---|---|---|---|---|
| Post-storm d0-14 | v1 | 7089 (731) | 0.0837 / 0.0881 / 0.0897 | +0.049 [-0.038, +0.095] | +0.066 [+0.036, +0.087] | 0.283 / 0.458 | 0.338 / 0.214 |
| Post-storm d0-14 | v2, old format | 7089 (731) | 0.0817 / 0.0881 / 0.0897 | +0.072 [+0.036, +0.093] | +0.089 [+0.054, +0.131] | 0.424 / 0.458 | 0.167 / 0.214 |
| Post-storm d0-14 | v2 compiled | 7089 (731) | 0.0808 / 0.0881 / 0.0897 | +0.083 [+0.064, +0.098] | +0.099 [+0.048, +0.168] | 0.484 / 0.458 | 0.159 / 0.214 |
| All days | v1 | 25778 (1511) | 0.0510 / 0.0533 / 0.0522 | +0.042 [-0.019, +0.079] | +0.023 [+0.009, +0.039] | 0.629 / 0.738 | 0.094 / 0.056 |
| All days | v2, old format | 25778 (1511) | 0.0504 / 0.0533 / 0.0522 | +0.054 [+0.017, +0.078] | +0.035 [+0.014, +0.065] | 0.711 / 0.738 | 0.046 / 0.056 |
| All days | v2 compiled | 25778 (1511) | 0.0502 / 0.0533 / 0.0522 | +0.057 [+0.030, +0.073] | +0.038 [+0.008, +0.080] | 0.750 / 0.738 | 0.042 / 0.056 |

**Calibration by day bin, pooled** (primary; observed / mean predicted r, samples in brackets):

| Days | 0-1 (1291) | 2-3 (1303) | 4-5 (1250) | 6-7 (998) | 8-10 (1556) | 11-14 (1457) |
|---|---|---|---|---|---|---|
| v1 | 0.273 / 0.182 | 0.094 / 0.124 | 0.062 / 0.110 | 0.053 / 0.088 | 0.061 / 0.077 | 0.057 / 0.077 |
| v2, old format | 0.273 / 0.186 | 0.094 / 0.097 | 0.062 / 0.070 | 0.053 / 0.060 | 0.061 / 0.055 | 0.057 / 0.057 |
| v2 compiled | 0.273 / 0.271 | 0.094 / 0.091 | 0.062 / 0.064 | 0.053 / 0.056 | 0.061 / 0.051 | 0.057 / 0.052 |

Secondary calibration, compiled: 0.281 / 0.273, 0.094 / 0.091, 0.068 / 0.066, 0.058 / 0.057, 0.061 / 0.053, 0.061 / 0.054.

The compiled curve is now calibrated within 0.01 in every bin. Days 8-14 run slightly low, which is PAVA pooling the late resurgence into a flat tail (refit report, section 5).

## 4. Why the miss rate got worse

**Where the misses are** (primary, post-storm; failing samples called low):

| Days | 0-1 | 2-3 | 4-5 | 6-7 | 8-10 | 11-14 | Total |
|---|---|---|---|---|---|---|---|
| Fails | 353 | 122 | 78 | 53 | 95 | 83 | 784 |
| Called low, v1 | 65 | 33 | 24 | 15 | 56 | 46 | 239 |
| Called low, v2 old format | 44 | 59 | 50 | 35 | 81 | 70 | 339 |
| Called low, v2 compiled | 20 | 66 | 68 | 48 | 93 | 80 | 375 |

The compiled format fixes days 0-1: misses there fall from 65 (v1) to 20. From day 2 on, though, a calibrated curve sits at the coast's true rate of about 5-9%. That is under the elevated line, max(0.10, b + 0.05), at nearly every break. So almost every failing sample after day 3 is called low: 93 of 95 at days 8-10, and 80 of 83 at days 11-14. Those late failures are scattered. They run about one sample in sixteen, close to the dry baseline, and a calibrated probability cannot flag them without the threshold flagging the dry baseline too. Compiled predictions at days 2-7 also sit a little lower than the old format's (0.091 against 0.097 at days 2-3, and 0.064 against 0.070 at days 4-5). That is closer to the observed rate, and it pushes a few more failing samples under the line, which is why compiled misses at days 2-7 exceed v2's.

Under the bar as written, the miss rate and calibration pull against each other for every curve-shaped model at these thresholds. The miss rate measures the elevated line as much as the curve. Whether to keep the bar, the line, or both is Kevin's call. This run changes neither.

## 5. Bucket inheritance, per break

Every bucket at every bucketed break had at least 10 sampled storms, so **no bucket inherits the overall curve**. That holds in the full-data fit and in all 341 fold fits of fitted sets. The inheritance rule is structurally inert here, because `use_buckets` itself requires at least 10 storms in every bucket. A bucket under 10 means the break does not use buckets at all.

| Break(s) (station set) | 0.20-0.49 in | 0.50-0.99 in | 1.00+ in | Curves |
|---|---|---|---|---|
| River Jetties (0/SAR-N) | 51 | 39 | 41 | 3 own |
| 56th Street, 54th Street (3S/6S) | 47 | 37 | 36 | 3 own |
| Newport low 30s, 40th Street, 36th Street (6S/9S) | 47 | 37 | 36 | 3 own |
| Blackies / Newport Pier, Blackies, Newport Pier, 15th Street (15S) | 46 | 37 | 36 | 3 own |
| The Wedge, Corona del Mar (27S/29S) | 46 | 37 | 36 | 3 own |
| Doheny State Beach (S-0/S-3) | 64 | 31 | 35 | 3 own |

(Counts are storms sampled on days 0-7 per bucket, full data.) In the folds, `use_buckets` flipped on in 9 fold fits and off in 4 relative to the full data. In those folds the compiled entry carries bucket curves exactly when the fold's own fit uses buckets, as production would.

## 6. Round-trip through the server

`outlook-parameters-v2-compiled-REJECTED.json` was loaded by `server/coast.py` on main (with the compiled-format reader from commit 8ffd4de), through `SOCAL_OUTLOOK_PARAMS_FILE` and `all_outlooks()`. Each state ran in a fresh process, with the gauge feed and county status stubbed and one synthetic gauge at each break's pin. There are 8 states: a 1.5 in storm and a 0.3 in storm, each on days 0, 1, 4 and 10. Day 0 is raining, and day 1 is dirty with a 24 h dry window. Days 4 and 10 have clean gauge windows, so the storm comes only from the ledger. A ledger file was seeded per state through `SOCAL_STORM_LEDGER_FILE`, in the ledger's own schema (`size_in`, `end_latest`, `last_obs`). The repo has no ledger test file to copy, so the seeding follows `_ledger_storm`. The expected level and window for every fitted break were computed separately, straight from the private day-bin estimates (overall `r_mono`, or the bucket's `r_mono`), with the same thresholds and window rule.

| File | Break-states | Mismatches |
|---|---|---|
| Full compiled file | 216 (27 fitted breaks × 8) | 0 |
| Compact runtime file | 216 | 0 |
| Test copy with River Jetties' 1.00+ bucket curve removed (inherited path) | 216 | 0 |

The big storm at a bucketed break is River Jetties on days 0, 1, 4 and 10. The small storm is the same break. Day 4 comes back "elevated" from the ledger rather than dropping to the dry level, so the ledger path is live. No real break has an inherited bucket (section 5), so the inherited path was exercised on a test copy. There the server's River Jetties windows changed to match the overall curve, as expected. The check can fail: the same direct computation run against the component-format v2 file gives 64 mismatches, so the server really is reading `risk_curve`.

No server mismatch was found and no server code was touched.

## 7. Where the record is thin

- **The day-0 estimate at thin breaks is mostly the coast's.** Five fitted sets have 15 or fewer storms with a day-0 sample (refit report, section 7). The compiled format serves their shrunk estimate directly, so with K = 10 at least 40% of their day-0 value is the coast-wide day-0 rate (about 0.32).
- **Bucket curves are thinner than the overall curve.** Bucket counts of 31-64 storms (section 5) are spread across twelve day bins. Per bin, n is often under 10, so a bucket's own day-0 and day-1 values lean heavily on the bucket's coast-wide curve. There is no held-out test of bucket curves separate from the pooled score.
- **The bucket shrinkage target and the propensity choice were judgment calls** (section 2), made before the re-score was run and not varied afterward.
- **Past day 21 the server holds the day-21 value.** At one break (Doheny State Beach, overall curve) the ">21" estimate would read low where the day 15-21 value reads elevated. That affects only clearing windows that run past day 21, and the ledger forgets storms after 21 days anyway.
- **The miss rate is scored with a fixed elevated line.** Section 4 shows that line, not the curve's shape, decides the late-day misses.
- **The deployed runtime file was not in staging.** CLAUDE.md says the compact runtime file lives in private staging, but it was not there in this session. The compact projection here follows the brief's field list. Whatever is deployed now should be checked against it before any future deploy.
- **The PAVA flat tail** still erases the river mouth's two-week resurgence, as in v2.
