# Brief: compiled outlook format, and the v2 re-score through it

Run this in a fresh Claude Code session on Kevin's Mac, from
`~/socal-coast`, after a `git pull` (the server half of the format
change is already in `server/coast.py` on main). Data and prior work
live in `~/socal-coast-private-staging/`. Nothing is committed,
pushed, or deployed without Kevin's explicit say in the session. The
deploy, if the re-score earns one, is done from the main chat, not
from this session.

## Why

The Dec 4 calibration refit (report:
`research/outlook-calibration-refit.md`) failed its pre-registered
bar as served, but its own diagnosis was precise: the fitted day-bin
curve predicts days 0 to 1 almost exactly (0.270 vs 0.273 observed),
and all of the day 0 to 1 loss happens when the curve is written back
into the component format, because the server's formula,
r = p * S + (1 - p * S) * b, cannot express a risk above
p + (1 - p) * b, which sits below the true day-0 failure rate at 69
percent of day 0 to 1 samples.

Kevin's decision, Dec 4: split the formats. The components (p, the
Kaplan-Meier clearance curve, the dry baseline) stay as the fit's
internal record. The served format becomes a compiled risk curve:
the fit writes out total exceedance risk per day, and the server
looks it up. This run builds the compiler and then re-scores the
same v2 estimation through the new format, against the same bar.

## The compiled format (already implemented server-side)

A fitted break's entry may carry:

```
"risk_curve": {
  "curve":   [r0, r1, ..., r21],            // total risk per day since storm end
  "buckets": [{"lo": 0.2, "hi": 1.0, "curve": [...]}, ...]   // optional
}
```

- 22 values, days 0 through 21. Total risk, dry baseline already
  blended in (the day-bin estimates are of observed exceedance, which
  is total risk). The server clamps t to the last value beyond 21.
- Bucket boundaries mirror the entry's `p_exceed.buckets`. A bucket
  with no curve of its own falls back to the overall curve; an entry
  with no `risk_curve` at all falls back to the component formula,
  unchanged. Partial and insufficient-data breaks never carry one.
- `p_exceed`, `clearance`, and `dry_baseline` stay in the file. The
  server prefers `risk_curve` when present; the components remain
  the fit's record and the fallback.

## The compiler

Inputs, all in staging: the rebuilt dataset and the refit scripts
(saved during the Dec 4 rebuild), the private day-bin estimates
(`outlook-calibration-refit-private.json`), and the v1 parameters.

1. Per fitted break, take the refit's shrunk day-bin risk estimates
   (the same estimates the v2 run produced) and emit them as the
   overall `curve`, days 0 to 21, monotone non-increasing (enforce
   it; day-bin noise may wiggle, risk after a storm does not rise).
2. For breaks whose `p_exceed` uses storm-size buckets, estimate a
   curve per bucket from the same day-bin method applied within the
   bucket, but only where the bucket has at least 10 sampled storms
   in the fit data (the original bucketing's own threshold). A
   thinner bucket inherits the overall curve; record the inheritance
   per break in the report. No scaling, no interpolation between
   buckets, no invented curves.
3. Outputs, both in staging:
   - `outlook-parameters-v2-compiled.json`: the full parameter file,
     v1's structure and values, with `risk_curve` added to fitted
     breaks.
   - `outlook-params-v2-runtime.json`: the compact runtime
     projection, trimmed exactly the way the current deployed runtime
     file is trimmed (status, outlet, pin, p_exceed rate / use_buckets
     / buckets, clearance km_optimistic, dry_baseline rate), plus
     `risk_curve`.

## The re-score

The v2 run's validation, with exactly one change: predictions for
held-out storm-days are produced the way production will produce
them, by compiling each fold's estimates into curves and looking up
r(t), instead of through the component formula.

- Same leave-one-water-year-out folds (18), same day-bin estimation
  and shrinkage inside each fold, same thresholds (high at 0.30,
  elevated at max(0.10, b + 0.05)), same post-storm days 0 to 14
  scope, same de-duplicated station sets the rebuild established.
- **The bar is unchanged, word for word:** pooled day 0 to 1
  calibration gap within 0.05; skill vs persistence above 0; miss
  rate no higher than 0.305.
- Report the full table three ways: v1, v2 as served through the old
  format, v2 compiled. Brier, skill vs the calibrated 72-hour rule
  and vs persistence, miss rate, false-alarm rate, and the
  calibration table by day bin.
- This is a measurement fix, not a bar change, and the report says
  so in those terms, with the cap evidence cited. If the compiled
  re-score still fails, the compiled files are marked REJECTED in
  their filenames and inside, the same way v2 was, and the report
  says plainly that the format was not the binding constraint after
  all.

## Round-trip verification

Load `outlook-parameters-v2-compiled.json` through the repo's
`server/coast.py` (the version on main after the pull) using
`SOCAL_OUTLOOK_PARAMS_FILE` and `all_outlooks()`, on synthetic storm
states covering: a big storm at a bucketed break on days 0, 1, 4, and
10 (the day 4 and 10 states exercise the storm ledger path, so seed
the ledger file the way the ledger tests do, via
`SOCAL_STORM_LEDGER_FILE`), a small storm at the same break, and one
break with an inherited bucket curve. The levels and windows from the
server must match a direct computation from the private day-bin
estimates on the same states. Report any mismatch; do not patch
server code from this session.

## Deliverables

- The two compiled files in staging (or their REJECTED-named
  equivalents).
- `research/outlook-compiled-rescore.md` in the public repo,
  uncommitted until Kevin says so: the method note (representation
  change only, bar untouched), the three-way validation table, the
  per-break bucket inheritance list, the round-trip result, and a
  thin-record section.
- A dated note appended to `research/scoring-rules.md` recording
  that from this date, outlook validation scores predictions through
  the compiled representation production serves. Uncommitted, same
  as the report.
- A short in-session summary for Kevin: pass or fail on each bar
  measure, and the day 0 to 1 gap before and after.

## Guardrails

- Thresholds, folds, estimation, shrinkage, and the bar do not
  change. The only moving part is the representation predictions
  pass through.
- No probabilities or curves go on the wire; this run changes no
  code and no API shape.
- If the staging artifacts cannot support per-bucket estimation,
  follow the inheritance rule. If they cannot support the re-score
  at all, stop and report what is missing rather than rebuilding
  anything.
