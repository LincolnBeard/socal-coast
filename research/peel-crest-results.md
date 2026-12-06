# Peel-crest build: results

Built 2026-12-06 on branch `claude/peel-crest` from `research/PEEL_CREST_BRIEF.md`.
This is a client-only build. Nothing under `server/` changed, and no endpoint or
served field changed.

## What was built

- **Phase 0.** `research/mop-shore-normals.md` lists the shore normals for all
  38 breaks (36 distinct MOP points). They come from the CDIP MOP v1.1 transect
  definitions, and I spot-checked one live against THREDDS `metaShoreNormal`.
- **Phase 1, swell angle.** In `docs/surf.js`, the `MOP_NORMALS` table is keyed
  by MOP point label and read through the `/api/mop` payload's `point` field.
  `angOff` is the wrap-safe difference `((a - b + 540) % 360) - 180`, then abs.
  `mopShape(m)` adds a second line inside the existing MOP model line
  (`mopLine`), and only when MOP data is present:
  "Model read: Angled swell, peeling (swell angle 19° off straight-on) ·
  Pitching tendency". Labels: under 12° is "Straight-on swell, closeout risk",
  12 to 40° is "Angled swell, peeling", and over 40° is "Steep angle, fast sections".
- **Phase 2, crest ticks.** The ticks are drawn in the existing wave-fronts block
  of `drawFlow`. They use the same toggle and the same zoom gate (z > 8.3), and
  they're drawn in the same canvas pass, so there's no new loop. Each break with
  MOP data gets one straight 200 m segment centered on its pin, at bearing
  `(dp_deg + 90) % 360`. The meters-to-degrees step is the flow code's: offsets
  are in degrees with a cos(lat) longitude correction, then `map.project`. The
  ticks are colored by the shared size ramp from the MOP Hs, with a faint dark
  underlay so they read against the streaks. `mopTicks()` builds the list from
  the cached payload once per payload. Breaks that share a point and a pin
  (Blackies / Blackies-Newport Pier, Huntington Pier / Huntington Beach Pier)
  collapse to one tick. REDUCED and the sheet pause work as they do for the
  fronts: the ticks show up in the static frame, and there's no motion.
- **Phase 3, breaker tendency.** S0 = hs_m / (1.56 · tp_s²). Under 0.010 shows
  "Pitching tendency", and 0.010 or more shows "Spilling tendency". It sits on the
  same "Model read" line, inside the MOP model context. The copy has no slope,
  sandbar or bathymetry language, and there's no graphic.
- **Legend.** The fronts row now reads "same swell, arriving · ticks: crest at
  breaks". My first wording ("ticks at breaks: CDIP MOP crest") overflowed the
  legend at 390 px, measured with the box's right edge at 443 px against a 390 px
  viewport. The final wording measures 380 px.
- **Versions.** `surf.js?v=95` became `v=96` in `docs/index.html`, and `CACHE
  socal-shell-v76` became `v77` in `docs/sw.js`. glass.css and app.js are
  unchanged.

## Worked checks (computed with node against the shipped `angOff`)

| Case | Inputs | Result |
|---|---|---|
| Blackies, brief example | dp 240, normal 222 | delta **18**, Angled |
| North wrap | dp 350, normal 10 | delta **20** |
| North wrap, reversed | dp 10, normal 350 | delta **20** |
| Blackies, live 2026-12-06 | dp 241, normal 221.97, Hs 0.478 m, Tp 6.2 s | delta **19**, Angled; S0 **0.0080**, Pitching |
| Steepness, groundswell | Hs 1.0 m, Tp 15 s | S0 **0.0028**, Pitching |
| Steepness, boundary | Hs 1.0 m, Tp 8 s | S0 **0.0100** (0.010016), Spilling |
| Steepness, windswell | Hs 1.154 m, Tp 6.25 s | S0 **0.0189**, Spilling |

## Rendered verification (390×844, DPR 2, headless Chromium, local docs/ server, live API)

- The spot sheet (Blackies / Newport Pier) showed: "Nearshore model (CDIP MOP
  OC427): 1.5 ft · 6 s at 10 m depth · model 2 h ago" with "Model read:
  Angled swell, peeling (swell angle 19° off straight-on) · Pitching tendency"
  on the line below. Font 12 px, color text-2, span box x 28 to 329 px, so it
  stays inside the card.
- The map at z12.5 (Newport) and z14.5 (Trestles) with fronts on: one tick per
  pin, oriented along the crest. At z14.5 a tick is about 35 css px.
- `/api/mop` served 38 breaks. The page logged no errors.

## Points left UNVERIFIED

None. All 36 points have a sourced normal.

## Notes and judgment calls

- **Rounding.** The angle is classified on the whole degree it displays,
  `Math.round(delta)`, so the label and the number can't disagree. Without
  this, a raw delta of 11.7 would show "12°" with the straight-on label. The
  only effect is at the 12° and 40° edges, within half a degree.
- **Tick visibility.** At the default coast-framing zooms (about z10 to 12.5), a
  fixed 200 m tick is 2 to 9 px and mostly sits under the pin circle. It shows
  from about z13 in. I kept the brief's fixed length. A minimum pixel length
  would be a one-line change if you want the ticks visible zoomed out.
- **Small short-period swell reads Pitching.** S0 keys on Hs as well as Tp, so
  the live 1.5 ft at 6 s at Blackies came out Pitching (S0 0.0080). That's the
  brief's rule applied as written. I'm noting it in case the copy reads oddly
  next to a 6 s period.
- **Deltas over 90°.** A swell coming from the land side of a break's normal
  would still fall in the "Steep angle, fast sections" band. At a 10 m-depth
  model point this should be rare. The brief doesn't cover it, so I didn't
  special-case it.
- **Poche's normal is 215.01 (OC077), not the brief's 221.5 (old OC087).** See
  the normals note.
- **Doheny.** The angle read uses OC113's normal on the harbor-mouth proxy. The
  existing "harbor-mouth proxy" label stays on the line.

## Conflicts with CLAUDE.md

None. No scoring, check-in, outlook or water copy changed. The new strings
don't contain "clean", "safe" or "beginner". Versions are bumped per the asset
rule. The untracked package.json and package-lock.json were left alone.
