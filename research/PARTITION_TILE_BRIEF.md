# Partition Tile Brief (2026-12-18)

Governing brief: serve per-break wave partitions and build the superposition
mesh tile in the spot sheet. Kevin approved widening the API for this on
2026-12-18 (option 1). Prototype reference:
prototypes/wave-mesh-tile/ (single-component version; partitions were not
served, which is the gap this brief closes).

## Why

The mesh tile only reads as an ocean surface when real components superpose:
long groundswell under short wind chop. Today /api/mop serves bulk parameters
only and /api/spots serves partial buoy splits. The engine already partitions
MOP spectra offline (server/engine/partition.py, peak-valley partitioning;
QC: 4*sqrt(m0) reproduces waveHs to relative error at most 1e-7). This brief
moves that computation behind an endpoint and renders it.

## Server: /api/partitions

- New endpoint server/api/partitions.py on socal-coast-api, same patterns as
  /api/mop: bulk values exactly as computed, meters, labeled model with age,
  CDN cache headers consistent with existing read endpoints.
- Source: CDIP MOP nowcast spectra per mapped break (38 breaks, 36 distinct
  MOP points, mapping from coast.MOP_SPOTS). Nowcast files carry 20 frequency
  bands to 0.40 Hz. Fetch sliced per point; the face archive verified this
  path at about 11 s for all points, so cache aggressively and serve stale
  with age rather than blocking on a slow upstream.
- Partition each spectrum with engine partition logic. Response shape:
  {"updated": ..., "breaks": [{"name": ..., "t": ..., "components":
  [{"hs_m": ..., "tp_s": ..., "dp_deg": ..., "kind": "swell"|"wind_sea"}]}]}
  At most three components per break, ordered by energy descending. A
  component that does not exist is absent, never zero-filled or invented.
- Fallback honesty: if spectra fetch or partitioning fails for a break,
  return the MOP bulk as a single component with kind "bulk" so the client
  labels it as combined, exactly as the prototype did. Failure is recorded
  in the response per break, not silently smoothed over.
- Verification before deploy: for sampled breaks, quadrature sum of
  component heights sqrt(sum hs_i^2) must match bulk hs_m within a stated
  tolerance, and component directions must be coming-from consistent with
  dp_deg convention (atan2(b1, a1) reproduces waveMeanDirection). Report the
  numbers; do not deploy on a mismatch.
- Deploy rule, binding: every Vercel redeploy includes outlook_params.json
  or the outlook silently disappears. Re-verify /api/spots, /api/mop,
  /api/outlooks, and /api/partitions after deploy.
- Lockdown: partitions are derived from public CDIP model output, no fitted
  parameters, no private data. Nothing from socal-coast-private is served.

## Client: mesh tile in the spot sheet

- Tile inside the spot sheet for the selected break, tray frame, matte
  content surface, mesh in swell color language, no glass. Camera oblique
  about 40 degrees elevation, shore edge front, direction true relative to
  shore normal (MOP_NORMALS).
- Superposition of served components only. Each component: wavelength
  1.56 * Tp^2 m, phase speed 1.56 * Tp m/s, amplitude from hs_m at a stated
  exaggeration with height gauge. Time scale labeled; default slower than
  the prototype 20x (20x made 7 s crests pass every 0.36 s, period-true but
  frantic). Pick a scale where both regimes read calm, state it on the tile.
- Legend: per component height, period, direction, kind. Bulk fallback
  labeled "combined model" when kind is bulk. Model age shown.
- Reduced motion freezes the mesh. Tile renders only when the sheet is open
  for that break; no background repaint loop. Frame rate on Kevin phone is
  the performance pass test.
- No scoring, verdict, or water logic changes. No clean, safe, or all-clear
  wording. No set implication: superposition texture is components, not sets,
  and copy must not suggest set timing.
- Version bumps per discipline (surf.js, glass.css if changed, sw.js cache,
  index.html query strings). Sync shared files from remote main before
  editing; local copies go stale.

## Pass tests

1. Endpoint: sampled breaks quadrature check within tolerance, directions
   convention-checked, fallback path exercised with a forced failure,
   cache headers present, age labeled.
2. Tile screenshots 390x844: a multi-component day at two breaks with
   visibly different regimes, legend and gauge legible, bulk fallback state
   shown and labeled.
3. Sheet behavior unchanged otherwise; spot view still works; flat layers
   unchanged; reduced motion static.
4. Post-deploy verification of all four endpoints including outlooks
   non-empty.
5. Kevin phone frame-rate and taste check is the final gate.

## Out of scope

Forecast partitions (nowcast only in this build), Swift implementation,
scoring changes, check-in changes, any fitted correction to component values.
