# Brief: swell angle arrow glyph next to the Model read (frontend only)

Written 2026-12-06. Approved by Kevin the same day, scoped from the audit of the outside notes filed as research/WAVE_SHAPE_UX_EXTERNAL_NOTES.md. This is the only build that came out of those notes.

## Scope

Client only, docs/surf.js (plus the version bumps in docs/index.html and docs/sw.js). No API changes, no server changes, no /api/mop changes, no scoring changes, no new data, no new fetches. If the build seems to need any of those, stop and report instead.

Work on branch `claude/arrow-glyph` off main. Commit on the branch, do not push. CLAUDE.md is untouched and governs.

## What exists

Since merge 8592073 the spot sheet's CDIP MOP line carries a text Model read, built by `mopShape(m)` in docs/surf.js:

- Swell angle: the wrap-safe absolute difference between MOP dp_deg (a coming-from direction) and the break's shore normal from the MOP_NORMALS table, classified on the rounded whole degree: under 12 "Straight-on swell, closeout risk", 12 to 40 "Angled swell, peeling", over 40 "Steep angle, fast sections", rendered as e.g. "Angled swell, peeling (swell angle 19° off straight-on)".
- Breaker tendency from deep-water steepness S0, rendered as text.

## The build

Add one small inline SVG glyph at the start of the Model read line, before the text, visualizing the same angle. The text does not change in any way: same wording, same numbers, same conditions for appearing.

Geometry, a schematic, not a map:

- Fixed frame: shore at the bottom, straight-on at vertical. The glyph never rotates to compass bearings and carries no compass marks.
- Elements (viewBox "0 0 16 16"): a horizontal shore line along the bottom (y = 14, x from 1 to 15); a short vertical dashed reference tick at center (x = 8, y from 3 to 13) for straight-on; an arrow group rotated about (8, 8) whose unrotated form points straight down toward the shore line (shaft from (8, 2.5) to (8, 11.5), arrowhead polyline "5.2,8.8 8,12 10.8,8.8").
- Rotation: S = ((dp_deg − normal + 540) % 360) − 180, the signed offset in degrees, rounded to the nearest degree, applied as the arrow group's rotate transform. Do not "correct" this to a travel-direction formula: travel direction is dp + 180 and straight-on travel is normal + 180, so the signed difference is the same number in either framing.
- Render the glyph only when the angle text renders AND |S| ≤ 60. Beyond 60 the geometry reads poorly and the text alone carries it. (MOP dp at a break should not be landward in practice; this is a legibility guard, not a data claim.)
- Styling: arrow in currentColor so it inherits the .mop-shape text color; shore line and reference tick muted (reduced opacity of currentColor is fine). Stroke width about 1.4, round linecaps, no fills, no background, no glass. Fixed 16 px box, aligned to the Model read text baseline, and it must not change the line's height or wrapping at 390 px wide.
- The glyph is redundant decoration: `aria-hidden="true"`, no title, no tooltip, no new copy anywhere. No animation of any kind.

## Out of scope

- No steepness icon or badge; the tendency stays text.
- No spectra, no swell rose, no partition display.
- No changes to the crest ticks, the wave-fronts layer, or any map surface.
- No changes to MOP_NORMALS or the angle classification bands.

## Acceptance

- With live MOP data, the Blackies sheet shows the glyph immediately left of "Model read:", tilted by the same whole-degree amount the text prints, on the side the sign convention gives (Dec 6 reference: dp 241, OC427 normal 221.97, S = +19).
- Verify the other sign: find a break in the live /api/mop payload whose signed offset is negative and confirm its glyph tilts the opposite way by that amount.
- No glyph when dp or the normal is missing, and no glyph when |S| > 60; the text read is unchanged in all three cases.
- Sheet layout at 390 px: the MOP line and Model read line do not overflow or gain height.
- Bump the surf.js query version in docs/index.html and the CACHE string in docs/sw.js, per the repo's version discipline.
- Commit on claude/arrow-glyph and stop. Rendered verification happens from the other side after Kevin pushes and merges.
