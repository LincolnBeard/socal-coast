# Brief: swell approach angle, MOP crest ticks, breaker tendency

Status: ready to run. Governed by `CLAUDE.md`, which this session must
not modify. Client-only build: everything below renders from the
`/api/mop` payload as served today (per break: point label, hs_m,
tp_s, dp_deg). No server changes, no new endpoints, no widening of
anything the server serves.

Why: three honest, computable reads on wave shape from data the
backend already serves, proposed 2026-12-06 and scoped to what the
data supports. No face heights (Rule 7 gates those), no bathymetry
drawings (no surveyed profiles exist), no interpolated contours
(F-3: never imply more spatial detail than the data holds).

## Conventions (pinned, do not re-derive)

- MOP directions are **coming-from** directions. Pinned by
  `server/engine/tests/test_partition.py::test_cdip_convention_sample`
  (atan2(b1, a1) reproduces the file's waveMeanDirection; the test's
  moments helper states the coming-from CDIP convention explicitly).
- A break's shore normal, as tabulated in
  `research/cdip-mop-access.md`, is the coming-from direction of a
  swell arriving straight-on at that break (Blackies 222, Doheny
  189.9, Poche 221.5). So delta = angular difference between dp_deg
  and the normal: 0 is straight-on, 90 is running along the beach.
- Angular difference must be the wrap-safe form already tested in
  `server/engine/partition.py` (`angdiff(10, 350) == 20`). In JS:
  `((a - b + 540) % 360) - 180`, then abs. Do NOT use
  `abs(((a - b + 180) % 360) - 180)`: JavaScript's `%` keeps the sign
  of the dividend, so differences below -180 (the north wrap case)
  come out wrong by 360.

## Phase 0: shore normals for all 38 mapped points

Extract the shore normal for every MOP point in `server/coast.py`'s
MOP_SPOTS (38 breaks) from CDIP MOP transect metadata, the same
source as the appendix tables in `research/cdip-mop-access.md`.
Write `research/mop-shore-normals.md`: the full table (break, point,
normal), the source, and the convention note above. If a point's
normal cannot be sourced, mark it UNVERIFIED in the note and ship
that break without the angle read (never guess a normal).

## Phase 1: swell approach angle (spot sheet)

In `docs/surf.js`: a `MOP_NORMALS` table keyed by MOP point label
(OC427, OC077, ...), looked up through the `/api/mop` response's
point field, so a future point remap carries its normal with it.

Display, in the spot sheet beside the existing MOP model line, only
when MOP data is present for the break:

- delta under 12: "Straight-on swell, closeout risk"
- delta 12 to 40: "Angled swell, peeling"
- delta over 40: "Steep angle, fast sections"

Wording notes: this delta is the angle off straight-on, the
complement of the classic peel angle; the UI calls it swell angle,
not peel angle. "Wrapped" is not used: wrap describes swell
refracting into a sheltered bay, not a steep approach angle.

Worked checks (assert in a comment or scratch test, do not ship
dead code): Blackies normal 222 with dp 240 gives delta 18, Angled.
dp 350 against normal 10 gives delta 20 (the wrap case).

## Phase 2: crest ticks (wave-fronts layer)

The fronts layer already exists (grid crest arcs from the flow
grid, toggle in Layers, drawn above z8.3). Add MOP crest ticks to
the same layer and toggle, no new layer:

- For each break with MOP data, a single straight segment centered
  on the break's pin, oriented along the crest: bearing
  `(dp_deg + 90) % 360`, fixed length 200 m (use the same
  meters-to-pixels scaling the flow code already uses).
- Ticks do not march, interpolate, or connect. One tick per modeled
  point, nothing between points. They redraw from the cached MOP
  payload in the same canvas pass as the fronts; no new animation
  loop, no added per-frame cost beyond the segment draws. Respect
  the existing REDUCED and pause behavior.
- Same zoom gate as the fronts. Legend line for fronts updated to
  mention the ticks at breaks if the existing line would otherwise
  misdescribe the layer.

## Phase 3: breaker tendency badge (spot sheet)

From the same MOP payload: deep-water steepness
`S0 = hs_m / (1.56 * tp_s^2)`.

- S0 under 0.010: "Pitching tendency"
- S0 at or above 0.010: "Spilling tendency"

Shown next to the swell angle, labeled as a model tendency (the
sheet's MOP line already carries the model label; keep the badge
inside that context). Strictly relative: no slope, sandbar, or
bathymetry language anywhere in the copy, and no cross-section
graphic. The physics: Iribarren scales as 1/sqrt(S0), so low
steepness (long groundswell) pitches and steep windswell spills;
with a uniform uncalibrated slope prior, steepness is the only
honest variable, which is why the badge keys on it alone.

## Hard constraints

- Branch `claude/peel-crest` only. Commit there, never push.
- Changes confined to `docs/` plus the two new research files.
  Nothing under `server/` changes.
- Version bumps per CLAUDE.md discipline (surf.js query version,
  sw.js CACHE) so the new code actually reaches phones.
- No changes to check-ins, scoring, the outlook, or any copy
  governed by the water rules. The words "clean" and "safe" do not
  appear in any new string.
- Leave the untracked package.json and package-lock.json alone.

## Deliverables

- The Phase 0 normals note, the surf.js implementation, version
  bumps, and `research/peel-crest-results.md`: what was built, the
  worked checks with their computed values, any point whose normal
  stayed UNVERIFIED, and any conflict with CLAUDE.md (expected:
  none). One commit on the branch.
