# Brief: runoff outlook model spec (research only, no app code)

Paste line for the session: Read research/OUTLOOK_SPEC_BRIEF.md and follow it exactly.

## Job

Design the per-break runoff outlook model and fit its parameters
from history. Another build is in flight in docs/ and server/: do
not edit anything outside research/. Deliverables below.

## Background, in the repo already

- research/beachwatch-backtest.md and
  research/beachwatch-backtest-storms.csv: the backtest that
  greenlit this model. Headline: clearance varies by break by days
  (Crystal Cove first pass ~day 3, Santa Ana River mouth ~day 6,
  Doheny ~day 10), the flat 72h rule fails at creek and river mouths,
  and Doheny carries a ~10% dry-weather exceedance baseline.
- The current engine (docs/surf.js runoffStatus, server/coast.py
  runoff_status) is the flat rule: dirty when the storm total is
  >= 0.20 in, clears 72h after the bounded rain end. The outlook
  replaces the flat clock at fitted breaks; it does not replace the
  threshold or the county's authority.

## What to fit, per break

For every spot in the app (the five core spots in server/coast.py
plus the library in docs/surf.js SPOT_LIBRARY), find the nearest
BeachWatch sampling stations (data.ca.gov CKAN datastore, dataset
"Surface Water - Fecal Indicator Bacteria Monitoring Results"; the
backtest's method section has the access pattern and the storm
definition: a run of wet days >= 0.02 in totaling >= 0.20 in, ASOS
SNA for north stations, NFG for south). Fit three parameters:

1. P(exceedance | storm), by storm-size bucket if the data supports
   buckets, else a single rate. Enterococcus vs the CA single-sample
   standard of 104 MPN/100 mL, worst-of-day for replicates.
2. Clearance distribution: last failing sample to first passing
   sample per storm, censored at the next storm, reported against
   the sampling cadence (the backtest's warning: sparse cadence
   biases last-fail down; state cadence next to every number).
3. Dry-weather baseline exceedance rate.

Breaks with too few storms or samples get labeled insufficient-data
and fall back to the flat rule in the design. Say which ones.

## The spec (research/outlook-model-spec.md)

- Model form: inputs are what the live engine actually has (storm
  total, hours since bounded rain end, the spot's fitted parameters,
  the county posting state). Output is a risk outlook: a level plus
  an expected clearing window expressed as a range, never a single
  promised time. Posture throughout: an outlook, not an advisory;
  OC Health is the official source and is linked.
- Worked examples: run the model by hand on three historical storms
  at three contrasting breaks (one clean-fast, one river mouth, one
  Doheny-class) and show what it would have said each day versus what
  the samples showed.
- Evaluation: how the live archive labels (daily county status plus
  BeachWatch results as they publish) score the model against the
  flat 72h rule and against persistence, and what margin counts as
  "beats the rule" after one winter.
- API and placement: server-side only (the fitted parameters are
  private material per the lockdown note in CLAUDE.md). Propose the
  response shape the client would consume: outlook level, window,
  and the one-line reason, nothing else.

## Parameters file (private, NOT in the repo)

Write the full fitted parameter table as JSON to
~/socal-coast-private-staging/outlook-parameters.json (create the
folder; it is outside the repo on purpose). The spec in the repo may
show aggregate summaries (medians, ranges, counts) but never the
per-break parameter table itself.

## Rules

- Every fitted number names its station set, storm count, and sample
  count. A parameter without an n is an opinion; label it as such.
- Reuse the backtest's storm and clearance definitions exactly, so
  the two studies are comparable. Where you must deviate, say so and
  say why.
- No edits outside research/outlook-model-spec.md. No app or server
  code.
