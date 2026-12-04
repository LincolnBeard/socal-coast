# Brief: data visualization and design audit of the Waves web app

Run this exactly as written. It is an audit only: measure and report. Do
not change any app code, styles, or copy in this run. Fixes are a separate
ship, decided from your report.

## Context

Waves (repo LincolnBeard/socal-coast, live at
https://lincolnbeard.github.io/socal-coast/) is a surf conditions web app:
a map with animated swell and wind flow, a 5-day playable forecast lever,
spot cards with verdicts, a runoff water-quality engine with a per-break
outlook, and a private session check-in with a logbook. The owner is a
product designer; a previous audit (research/audit-findings.md) covered
correctness and code, and five fix batches shipped from it. This audit
covers the data surfaces: how the numbers are drawn.

Standing rules that bind the audit (from CLAUDE.md): verdict labels are
"Good to go", "Pick your window", "Skip it"; the word "beginner" never
appears in the UI; water copy never says clean, safe, or all-clear; the
outlook only ever adds warnings, never lifts them. A surface that
violates a standing rule is a finding at the highest severity.

## Surfaces in scope

1. The lever (bottom dock): the vertical tide gauge, the swell scale,
   the time label bubble, the day tick buttons, the play header.
2. The spot sheet day timeline (5 AM to 8 PM cells, the best 3-hour
   window highlight, night dimming) and its header line.
3. The compass dial on the spot card (wind and swell direction).
4. The spot card itself: the headline size number, the meta grid, the
   why list, the Water block (runoff state, outlook line, county line),
   the CDIP MOP nearshore line, source and distance labels.
5. The flow field and wave-size wash in all four modes (Smooth, Bands,
   Contours, Dots), plus Wave fronts when enabled: the shared size
   color ramp (SW_STOPS in surf.js) and its legend or lack of one.
6. Map pins: verdict dots at high and low zoom, the dim state for
   unsaved library spots, favorite rings.
7. The home strip chips (verdict dot, verdict word, size, water word)
   and the check-in card.
8. The logbook view and its private accuracy tally sentence.

Out of scope: the rain layers inherited from upstream except where the
surf surfaces overlap them; the settings drawer internals beyond text
size and target size; performance; the native iOS folder (deleted).

## Method

- Audit the live site at phone size, 390 x 844, in BOTH themes (dark
  and light). The owner uses the dark theme on an iPhone; the emulator
  view at desktop width is not evidence.
- Measure, do not eyeball. For every text element on an in-scope
  surface: computed font size, weight, and the contrast ratio of its
  actual foreground on its actual background (compute it from the
  rendered colors; Liquid Glass surfaces composite over the map, so
  sample the composited result, worst case over a bright map area and
  a dark one). For every tappable element: its rendered hit box.
- Floors, from the owner's earlier HIG pass: body text at or above
  11 pt, hit targets at or above 44 pt, contrast at or above 4.5:1 for
  text under 14 pt and 3:1 above it. Anything under a floor is a
  finding with the measured value, not an impression.
- Data honesty checks, per surface: does the visual encoding match the
  number it claims (scale ranges, rounding, units)? Is one color
  language used for wave size everywhere it appears (ramp, timeline,
  pins, chips), and does it read monotonically? Does any highlight rely
  on hue alone where a color-vision-deficient user would lose the
  distinction (best window, verdict dots)? Is any precision displayed
  that the source does not support? Is any stale or model value
  presented with the same visual weight as a live measured one (buoy
  vs MOP vs forecast)?
- For each surface, also state what is working and should not change.
  An audit that only lists defects is not usable for triage.

## Deliverable

Write research/design-viz-audit.md (leave it uncommitted) with:

- A one-paragraph verdict up top: the overall state of the data
  surfaces, and the single worst problem found.
- Findings grouped by surface, each with: severity (high, medium,
  low), the measured evidence (sizes, ratios, boxes, with the theme
  and spot and hour where observed), why it matters to a user making a
  go or no-go call, and a concrete proposed fix. Mark each fix as
  CSS-only, markup, or data/encoding change.
- A separate short section for data-encoding findings that cross
  surfaces (the size ramp, verdict color language, precision).
- A "do not change" list: surfaces or choices the audit confirms.
- An appendix table of every measured text element on the card, the
  lever, and the day timeline: element, size, weight, contrast in
  both themes.

End the session with an in-session summary: the verdict, the findings
count by severity, and the top five fixes in the order you would ship
them. Commit nothing, push nothing, deploy nothing.
