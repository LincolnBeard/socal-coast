# Brief: outlook calibration refit (v2 parameters)

Run this in a fresh Claude Code session on Kevin's Mac, from
`~/socal-coast`. The data and the original fit live in the sibling
private staging folder, `~/socal-coast-private-staging/`. Nothing in
this run touches app code, server code, or the public repo's data.
Nothing is committed or pushed without Kevin's explicit say in the
session.

## Why

The runoff outlook (spec: `research/outlook-model-spec.md`) shipped
with a known calibration defect, admitted in the spec's own section
3.5. In held-out validation, pooled across breaks:

- **Days 0 to 1 after a storm, the model under-calls.** Observed
  failure rate 0.27 against a mean predicted risk of 0.18.
- **Days 2 to 7, it over-calls.**

The spec prescribes the v1 fix, and this run implements exactly that
fix, no more: a per-break day-bin risk curve, shrunk toward the
coast-wide day-bin curve, with the resample-after-failure selection
effect handled explicitly instead of ignored.

## The model as it stands (do not re-derive this)

Per break, the parameters carry `p_exceed` (overall rate, or storm-size
buckets where the spec's tests passed), `clearance.km_optimistic` (the
survival curve S(t), day / probability pairs), and `dry_baseline.rate`
(b). The server computes, for t days since the storm:

```
r(t) = p * S(t) + (1 - p * S(t)) * b
```

Levels: high when r >= 0.30 or the county has the beach posted;
elevated when r >= max(0.10, b + 0.05); low otherwise. A county posting
always forces high. 27 breaks are fitted, 5 are partial (risk fitted,
clearing window from the flat 72-hour clock), 6 stay on the flat rule.

## The fix, in order

1. **Pre-register the method in the report first.** Before fitting
   anything, write the top of the report (see Deliverables) with: the
   day bins, the shrinkage form and its weight, and how
   resample-after-failure is handled. Then fit. The original run
   picked its final curve from three variants scored on the same test
   set and said so; this run does not repeat that. One method, written
   down first.
2. **Day bins.** Estimate, per break, the observed exceedance rate in
   each bin of days since storm end: 0, 1, 2, 3, 4, 5, 6, 7, 8 to 10,
   11 to 14, 15 to 21, over 21. Same exceedance definition as the
   original fit (enterococcus vs the CA single-sample standard,
   104 MPN/100 mL, BeachWatch samples, storms as originally defined).
3. **Resample-after-failure, handled explicitly.** Sampling is not
   random across days: cadence differs per break (median 1 day at the
   river mouth, 6 to 7 days at most breaks), and a failing sample
   triggers a sooner resample, so later bins are enriched for
   post-failure days. State the estimator's answer to this in the
   pre-registration (for example: at most one sample per storm per
   bin, the first in the bin; or an explicit sampling model). Whatever
   is chosen, apply it the same way to the per-break and coast-wide
   curves, and report what it does to the day 0 to 1 estimate.
4. **Shrinkage.** Each break's bin estimate is shrunk toward the
   coast-wide bin estimate, with the weight driven by the break's
   sampled-storm count in that bin (thin bins borrow more). The exact
   form is part of the pre-registration. Bins with no data at a break
   fall back to the coast-wide value, then to the current curve.
5. **Re-express in the existing schema.** The deliverable parameters
   keep today's shape exactly. Per break, convert the recalibrated
   risk curve r'(t) back into a corrected `km_optimistic` curve:

   ```
   S'(t) = clamp( (r'(t) - b) / (p * (1 - b)), 0, 1 )
   ```

   using that break's existing p (the bucketed rate for the storm
   size in question does not apply here; use the overall rate, and
   say so in the report) and b, enforced non-increasing in t.
   `p_exceed`, `dry_baseline`, `status`, `outlet`, and `pin` do not
   change. Partial breaks keep their flat clearing window; their
   risk level comes from p and b, which are unchanged, so partials
   are untouched. Insufficient-data breaks are untouched.
6. **Validate the way the original was validated.** Same
   leave-one-water-year-out protocol (18 refits). Report before and
   after, side by side: pooled Brier score, skill vs the calibrated
   72-hour rule and vs persistence, miss rate, false-alarm rate, and
   the calibration table by day bin (observed rate vs mean predicted
   r), pooled and for the five best-sampled breaks.
   **Success bar, fixed now:** the pooled day 0 to 1 calibration gap
   closes to within 0.05 (observed minus predicted), skill vs
   persistence stays positive, and the miss rate does not rise above
   the current model's 30 percent. If the fix fails the bar, the
   report says so plainly and the parameters do not ship. Do not shop
   for a variant that passes.
7. **Verify through the server code path.** Load the old and new
   parameter files through `server/coast.py`'s own loader
   (`SOCAL_OUTLOOK_PARAMS_FILE` + `all_outlooks()`) against a set of
   synthetic storm states (a few breaks at day 0, 1, 3, 7, 12 after
   storms of different sizes) and diff the levels and clearing
   windows. The new file must parse and serve identically in shape;
   only the numbers move.

## Deliverables

- `~/socal-coast-private-staging/outlook-parameters-v2.json`: the new
  parameters, same schema. The current file is preserved alongside as
  `outlook-parameters-v1.json` (copy it before overwriting anything;
  if a v1 copy already exists, leave it as is).
- `research/outlook-calibration-refit.md` in the public repo
  (uncommitted until Kevin says so): the pre-registered method, the
  validation tables before and after, the day-bin estimates (per
  break and coast-wide), the server-path diff summary, and a "where
  the record is thin" section in the same style as the other research
  reports.
- A short in-session summary for Kevin: did it pass the bar, by how
  much did the day 0 to 1 gap close, and what (if anything) got worse.

## Guardrails

- The level thresholds (0.30, max(0.10, b + 0.05)) do not change.
  This is a calibration fix to r(t), not a policy change.
- No probabilities or curves go on the wire; the API shape in spec
  section 6 is unchanged, and this run changes no code at all.
- If the joined dataset or the original fit code cannot be found in
  the staging folder, stop and report what is there instead of
  rebuilding the dataset from scratch.
- The report's numbers come from the validation run, not from the
  fit's own training years.
