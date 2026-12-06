# ENGINE_UPGRADE_BRIEF.md

**Date:** 2026-12-06
**Status:** Brief for a Claude Code session. This brief is governed by the repo's
`CLAUDE.md`. Do not modify `CLAUDE.md`. If anything here conflicts with
`CLAUDE.md`, `CLAUDE.md` wins and the conflict gets noted in the results report.

## Input document

`research/UPGRADE_ARCHITECTURE.md` is an external research draft (filed
2026-12-06, not adopted). Treat it as the design input for this job: its
corrections C1 to C12 are largely sound and its module designs are the
starting point, but every item it marks UNVERIFIED must be verified by you
before code depends on it, and two of its claims are already known wrong:

- The breaker formula is Komar & **Gaughan** (1972), not "Komar-Gaudette."
- The project does have a scheduler: a daily verification archive
  (`server/collect_archive.py`, currently v4) runs off-repo and commits its
  output. The repo alone does not show it.

## What already exists (do not rebuild)

- CDIP MOP nowcast is live in the app at 38 breaks; the five core spots are
  archived daily; the MOP hindcast climatology (2000-2025 medians) is built
  (`server/build_climatology.py`, `data/climatology/`).
- The verification archive (collector v4) and scorer v2 implement
  `research/scoring-rules.md` Rules v2 and Rule 6. Archived days are never
  rewritten; scoring changes get a new dated version.
- A fitted runoff outlook is live server-side (parameters private, never
  committed). Check-in v1 is live; check-ins land in
  `data/checkins/checkins.jsonl` and their Q2 size bands are the calibration
  truth for face height.
- MOP is a model. It is labeled model-as-truth everywhere and is never
  described as observations or ground truth.
- `waveDm`, `waveSxy`, `waveSxx` are populated only at shore-type-1 MOP
  points. Blackies (OC427) is shore-type 2. Any design that needs radiation
  stress must state which spots actually have it.
- Verified CDIP access patterns are in `research/cdip-mop-access.md`.

## The job

Work on branch `claude/engine-upgrade`. Commit on the branch. Do not push.

### Phase 1: verify the load-bearing unknowns

1. **USGS OGC API.** The legacy WaterServices API retires Q1 2027 and the
   runoff engine's gauge data arrives via upstream `api.larain.info`, which
   depends on it. Verify live: the correct OGC collections path at
   `https://api.waterdata.usgs.gov/ogcapi/` for continuous data, whether an
   API key is required for basic reads, and the exact query for discharge
   (parameter 00060). Verify these four gauges exist and report discharge:
   11078000 (Santa Ana River), 11103500 (Ballona Creek), 11103010 (LA River),
   11013500 (Tijuana River). Record verified names and latest readings.
2. **MOP spectral access.** Verify the aggregate files
   (`socal_alongshore_nowcast.nc`, `socal_alongshore_ecmwf_fc.nc`,
   `socal_alongshore_forecast.nc`) can supply `waveEnergyDensity`,
   `waveA1Value`, `waveB1Value`, `waveA2Value`, `waveB2Value` per band for a
   chosen site, and read the `waveFlagPrimary` flag meanings from the file
   metadata rather than assuming them.
3. **Landmark MOP join.** Cross-check the existing `MOP_SPOTS` table in
   `server/coast.py` against the aggregate files' `meta*` arrays (nearest
   site whose `metaShoreNormal` agrees with the break). Report any mismatch;
   do not silently change production mappings in this pass.

### Phase 2: build the offline surf engine prototype

New code under `server/engine/` (offline tooling; nothing here wires into the
live Vercel functions or the client in this pass):

1. Ingest: pull MOP spectra for the five core spots from the aggregate
   nowcast, stitched to the per-site hindcast where a longer series is
   needed. Cache downloads outside the repo.
2. Partitioning: implement the architecture doc's Module 1.2 (1D peak-valley
   split, per-partition Hs/Tp/direction/spread), with the QC gate that
   reconstructed Hs must land within 5% of `waveHs`. Ship tests for the QC.
3. Transform: implement Module 1.3 (dispersion, shoaling and refraction
   coefficients, Komar & Gaughan breaker height, Battjes breaker-index cap
   with tide-adjusted depth, energy combination, `C_spot` default 1.2,
   face_min/face_max/face_set in feet). Tide from CO-OPS predictions; run
   one variant with the 9410660 observed-minus-predicted offset applied and
   report the difference it makes.
4. Wind-sea gap: MOP omits locally generated seas below 8 s. Follow the
   doc's blend approach and label any blended partition `estimated: true`.

### Phase 3: score honestly, propose the rule

1. Count the check-ins and how many carry a Q2 size band, with dates. If the
   count cannot support fitting `C_spot`, say so in the report and stop at
   the default; do not manufacture a fit.
2. Compare face ranges against the archived NWS SRF zone text
   descriptively only (ratio and coverage, never an error against Hs),
   consistent with Rule 6.
3. Draft a Rule 7 for `research/scoring-rules.md` covering face-height
   scoring (truth source, metrics, minimum sample, labeling) and save it as
   `research/RULE7_PROPOSAL.md`. Do not edit `scoring-rules.md`. Adoption is
   the owner's decision.

### Phase 4: USGS client prototype

A stdlib-only OGC client under `server/engine/` that fetches latest
discharge for a list of gauge ids, plus a written patch plan (in the results
report) for a future `usgs` section in `server/collect_archive.py` and an
own-gauge path in `server/coast.py`. Do not change the live gauge path in
this pass.

## Hard constraints

- Branch `claude/engine-upgrade` only; commit there; never push.
- Do not modify `CLAUDE.md`, `research/scoring-rules.md`, the live client
  (`docs/`), or the live Vercel functions (`server/coast.py`,
  `server/api/`). This pass is engine research and offline prototypes.
- Fitted parameters, joined BeachWatch data, and any calibration output stay
  out of the public repo. Write them to `~/socal-coast-private-staging/` on
  this machine.
- Water copy rules and verdict labels from `CLAUDE.md` apply to any sample
  output: never "clean," "safe," or "all-clear."
- Leave the untracked `package.json` and `package-lock.json` in the working
  tree untouched.
- Anything you could not verify is marked UNVERIFIED in the report, with
  what you tried. A failed verification is a result, not a gap to paper over.

## Deliverables

- `server/engine/` code with tests (partition QC at minimum).
- `research/engine-upgrade-results.md`: verified facts (with the exact URLs
  or file metadata that establish them), per-phase results, the check-in
  count and what it gates, sample face-height output for Blackies and
  Huntington Pier next to the SRF text for the same window, and the USGS
  patch plan.
- `research/RULE7_PROPOSAL.md`.
- One commit on `claude/engine-upgrade` containing all of it.
