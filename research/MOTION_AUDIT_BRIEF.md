# Motion audit brief: Waves web app

Run this in a fresh Claude Code session in this repo, on a branch
named `claude/motion-audit`. Audit only: no app code, styles, or
copy changes. The report is committed on the branch; do not push.

## Guidance sources, in priority order

1. This repo's `CLAUDE.md` and the app code itself. Where the repo's
   standing rules and the skill disagree, the repo wins.
2. The globally installed motion-design skill
   (`~/.claude/skills/motion-design`). Invoke it and use its timing,
   easing, choreography, and animation-principle guidance as the
   review standard. (Its Creator MCP material was removed on
   purpose; do not go looking for it.)

## Independence

An earlier audit exists at `research/motion-audit.md`. Do NOT read
it, or `research/design-viz-audit.md`, before or during your run.
This pass is a blind second opinion; the two will be compared after.

## Scope: every moving thing in the app

Inventory all of it, from the code, with file and line citations:

- Every `transition`, `animation`, and `@keyframes` in
  `docs/glass.css` and `docs/style.css`.
- JS-driven motion in `docs/surf.js` and `docs/app.js`: the lever
  and its play loop, the tide gauge (fill and dot), the time bubble,
  the flow canvas loop, map camera moves, the spot chip rotation,
  timers that re-render.
- The SplitText entrance (`docs/bits/split-text.js`,
  `docs/bits/split-text.css`, and its wiring in `docs/index.html`).
- Surfaces: the spot sheet and its scrim, the drawer and its
  Layers/Sources control, the lever (slider, ticks, gauges), the
  search overlay, the home strip, the check-in card and form, the
  pins, press states everywhere, the loading skeleton.

## What to judge

- Animated properties: anything animating a layout property (width,
  height, top, left, bottom, margins, padding) instead of transform
  or opacity gets flagged, with the surface and the cost named.
- Timing and easing: durations against micro-interaction norms
  (state changes and entrances roughly 100 to 400 ms), stock `ease`
  keywords versus deliberate curves, total entrance time for
  sequenced or staggered motion (compute it, do not eyeball it).
- Agreement: elements that describe the same value must move
  together (for example a gauge's fill and its marker).
- prefers-reduced-motion: what is covered, what is not, in CSS and
  in JS separately.
- Loops and playback: what runs when nothing is interacting, what
  runs under an open sheet, what steps versus what interpolates.
- Anything that moves and should not, and anything that should give
  feedback and does not.

## Deliverable

Write `research/motion-audit-claude.md`, commit it on the
`claude/motion-audit` branch, and give the same content as your
in-session summary:

- Findings ranked most serious first. Each one: severity, the
  surface, the evidence (file:line, and the measured or computed
  numbers where timing is the issue), the rule or principle it
  breaks, and a proposed fix in one or two sentences.
- A separate short "passes, do not change" list, so correct motion
  is on record as deliberate.
- No fixes applied. No code touched.
