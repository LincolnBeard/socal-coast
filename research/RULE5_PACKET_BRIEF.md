# Rule 5 packet freeze brief (swarm review 1, ranked item 4)

Date: 2026-12-17. Status: brief for build, not yet built.
Source: research/swarm-review-1.md item 4. Governing rules:
research/scoring-rules.md Rule 5 (pre-registered) and
research/outlook-model-spec.md section 5.2. CLAUDE.md lockdown
applies throughout. Highest-value water task per the swarm.

## Why

Rule 5 is the real water test: outlook versus BeachWatch samples on
post-storm days. It is pre-registered so it cannot be tuned later,
but it is not yet computable: the archive stores the outlook level,
not the risk probability r, and Brier scoring needs a probability.
The packet below must be frozen and dated before the first 2026-27
BeachWatch results are joined to the archive. A packet written
after seeing labels is tuning, whatever it calls itself. BeachWatch
publishes with a lag of at least 57 days, so the freeze window is
open now and closes on its own schedule.

## What to freeze

1. **Private probability mirror with hash commitment.** From freeze
   date forward, archive the outlook's risk r per break-day exactly
   as issued, privately (~/workspace/socal-coast-private/), with a
   daily public SHA-256 hash-chained commitment on the same pattern
   as the face archive brief. Fitted parameters stay private; r is
   a model output, archived privately because exact per-break r
   series plus known inputs could narrow the fitted parameter space.
2. **Public level-to-probability fallback.** For archive days before
   the mirror exists, a mapping from archived level to probability
   derived only from historical out-of-fold predictions, frozen in
   the packet with its derivation data named. No live label may
   influence this mapping.
3. **Storm definition.** Exact rule for what counts as a storm and
   which break-days enter scoring: Rule 5 words it as each break-day
   in the 14 days after rain. The packet pins the rain threshold,
   gauge source, and window edges to the archived fields, so two
   implementations cannot disagree.
4. **Join keys.** Break to BeachWatch station mapping (versioned
   table, shared with the county matcher audit, item 8), date
   alignment (sample date versus outlook issue date), and handling
   of stations with no break and breaks with no station.
5. **County-forced-day handling.** Days the county posted the beach
   regardless of outlook: declared in advance as included, excluded,
   or stratified, with the reason. Not decidable after labels land.
6. **Miss denominator.** Exact definition of miss rate (failing
   samples on days the outlook did not flag, over what base), and
   the flat 72-hour rule's calibrated form it is compared against.
7. **Multi-winter decision rule with alpha spending.** Rule 5's pass
   bar per winter: pooled Brier skill versus the calibrated rule at
   least +0.03 with storm-bootstrap interval lower bound above 0;
   miss rate at least 10 points under the rule's; skill versus
   persistence above 0. The packet declares how winters accumulate:
   how many winters before a verdict (swarm power read: likely 4-6
   to clear the guardrail), what interim looks are allowed, and the
   alpha-spending schedule so repeated peeking cannot manufacture a
   pass.

## Boundaries

- Until samples exist and the packet's rule fires, no water
  accuracy claim is made anywhere. This brief changes measurement,
  not claims.
- Threshold policy stays parked to the Jan 3, 2027 checkpoint. The
  packet measures the outlook as issued; it does not move cap
  keying, elevated-at-outlets, or the loss ratio.
- Fitted parameters never enter the public repo. The packet itself
  (definitions, join keys, decision rule) is public and dated; the
  r mirror is private with public hash commitments.
- Water copy rules unchanged: never clean, safe, or all-clear.

## Pass tests

1. Packet document is dated and committed before the first 2026-27
   BeachWatch join; the join script refuses to run against an
   undated or post-dated packet.
2. Scorer runs end to end on synthetic labels: Brier skill, miss
   rate, persistence skill, storm-bootstrap intervals, all computed
   from packet definitions alone.
3. Two independent implementations of the storm definition and join
   agree on every archived break-day to date.
4. Hash chain on the r mirror verifies; a missing day is a labeled
   hole, not a silent gap.
5. Level-to-probability fallback reproduces from its named
   historical out-of-fold data and nothing else.

Effort: half day to medium. Sequencing: freeze before the water
concentration challenger (item 7) is scored against the incumbent;
the challenger inherits this packet's join, storm definition, and
decision rule so the comparison is honest from day one.
