# Face forecast archive brief (swarm review 1, ranked item 3)

Date: 2026-12-17. Status: built and live; genesis capture 2026-12-17 evening (see research/face-archive-results.md).
Source: research/swarm-review-1.md item 3. Governing rules:
research/scoring-rules.md Rule 7 (adopted 2026-12-06) and the
check-in privacy rules. CLAUDE.md lockdown applies throughout.

## Why

Rule 7 scores face-height forecasts against check-in size bands, but
no face forecast has ever been archived as issued, so zero check-ins
are matchable today (1 usable size band exists; 0 Rule 7-matched).
Every day without this archive is Rule 7 sample that can never be
recovered. This build makes Rule 7 computable in principle; volume
still has to arrive before anything publishes (30 matched records,
10 distinct target days, 5 distinct devices per cell).

## What to build

1. **Exact archive, private.** For each capture: issue time, engine
   version and code hash, and per break per target hour (leads
   0-72 h) the face range [F_lo, F_hi] in feet plus the engine's set
   height (recorded, not scored, per Rule 7). Stored under
   ~/workspace/socal-coast-private/face-archive/, one file per local
   day. Never committed to the public repo.
2. **Daily public hash commitment.** One append-only public file
   (data/face-archive/commitments.jsonl) carrying, per day: date,
   SHA-256 of that day's exact archive file, and the previous day's
   commitment hash (hash chain). This proves the private archive
   existed as issued and was not rewritten later, without revealing
   values.
3. **Delayed coarsened cluster archive, public.** After a declared
   delay, publish cluster-level coarsened ranges (the four Rule 7
   clusters: north OC beach breaks, Newport, Laguna, south OC) at a
   resolution that cannot invert to per-break fitted factors. The
   coarsening spec and delay length are design decisions the build
   must state in this file's successor note before first publication.
4. **Hole labeling.** A capture that fails or an engine that errors
   produces an explicit labeled hole in both the private archive and
   the commitment file. Silence is a failure mode, not a state.

## Why exact stays private

Public exact per-break ranges would let anyone invert the transform
and recover fitted per-break factors (C_spot / R_spot), which the
lockdown keeps private. Public reproducibility of exact values is
explicitly not claimed. What the public gets is the hash chain
(proof of as-issued existence), the delayed coarsened archive, and
above-floor cluster metrics under Rule 7.

## Boundaries

- No widening of /api/spots or any endpoint. That is a separate
  Kevin decision, not assumed by this brief.
- Fitted parameters never enter the public repo, including inside
  hash inputs that are published (hash the archive file, publish
  only the digest).
- Check-in privacy floors unchanged: no per-break or per-day counts
  published; sub-floor cells show "not enough reports yet" without
  the count.
- Face output labeling unchanged: "model estimate of face height
  (CDIP MOP model input, uncalibrated)" until a fit passes Rule 7
  out of sample.
- Engine versions are separate sources, never pooled. An engine
  change starts a new source identity in the archive.

## Design points the build must settle and document

- Capture cadence: collector-aligned daily capture (06:12 PT, with
  the verification archive) versus an hourly job. Rule 7 lead bins
  are 0-24, 24-48, 48-72 h from issue; daily capture covers all
  three. Hourly capture multiplies sample but also storage and
  failure surface. Recommendation to evaluate: daily first.
- Break coverage: all 38 MOP-mapped breaks versus the core five.
  Rule 7 clusters span the coast; core-five-only coverage starves
  the Laguna and south OC clusters. Cost of full coverage is small.
- Storage format: JSONL per day, one row per break-hour, fields
  named exactly as Rule 7 words them (F_lo, F_hi, set height,
  issue time, engine version, code hash).
- Hash chain format: commitment row = {date, archive_sha256,
  prev_commitment_sha256, engine_version, status}. Genesis row
  declares prev as null.

## Pass tests

1. A past Rule 7 cell (source, cluster, lead bin) reconstructs from
   the private archive alone, nothing recomputed, matching Rule 7's
   matching rules (break, local hour, daylight, edit window).
2. Hash chain verifies end to end; tampering with any private day
   file breaks verification at that day.
3. A simulated engine-failure day produces a labeled hole in both
   archive and commitments, and the chain continues past it.
4. Coarsened public archive cannot recover per-break ranges to
   better than the declared coarsening resolution (adversary check:
   attempt the inversion, report the residual uncertainty).
5. No fitted parameter value appears in any public file or commit.

Effort: small-medium. Sequencing: build before the statistic-
identity face model (item 6) needs matching; the archive is useful
even if that model is never built, because it also scores the
current engine honestly.
