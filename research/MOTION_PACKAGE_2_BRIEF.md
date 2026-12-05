# Motion package 2 build brief: everything left from the motion audit

Run this in a fresh Claude Code session in this repo, on a branch
named `claude/motion-2`. Source: `research/motion-audit-claude.md`
(findings 2, 4, 6 through 16), with `research/motion-audit.md`
converging where they overlap. Package 1 (findings 1, 3, 5) is
already live; do not redo it. One commit per item below, on the
branch, with the repo's version-bump habit per commit (surf.js ?v
and the sw.js cache name), as package 1 did. Do not push, do not
merge.

Standing rules: `CLAUDE.md` governs. Motion rides transform and
opacity, never layout properties. Where an item's fix would change
what a value says (it should not), stop and flag it instead.

## Item 1 (findings 2 and 10): the tide fill moves like the dot

Replace the fill's `height` transition and per-sync height writes
with a `transform: scaleY` fill (transform-origin at the bottom),
no transition, so the fill and the tide dot track the lever
together, in drags and during play. The gauge's readings and range
do not change.

## Item 2 (finding 4): the SplitText entrance becomes a beat

At the wiring in docs/index.html, pass explicit options so the
whole entrance lands in under about 700 ms (the port's defaults
take 2.9 to 3.85 s): per-character duration around 0.45 s, stagger
around 12 ms, and start it once the sheet has settled rather than
while it is still opening. Keep the play-once behavior, the
reduced-motion bypass, and the screen-reader handling exactly as
they are. If the rise still reads large at the shorter timing,
the fade effect is an acceptable swap; say which you chose.

## Item 3 (finding 6): finish the reduced-motion CSS coverage

Extend the prefers-reduced-motion rules in docs/glass.css to the
surfaces the audit lists as uncovered: the drawer slide, the
search overlay drop, the tabs and header button press transitions,
and the home strip and check-in card fades, so under Reduce Motion
every surface behaves the same way (the lever, strip, and card
currently disagree: one vanishes, the others still slide).

## Item 4 (finding 7): the flow loop rests under an open sheet

Pause the requestAnimationFrame flow loop while the spot sheet is
open and resume it when the sheet closes. Also cap the loop at
about 30 fps by skipping frames, per the audit's proposal; the
field's look (particle speeds, trail lengths) must not change,
only how often it repaints.

## Item 5 (finding 8): press feedback on the targets that lack it

Add the app's existing press pattern (a small scale on :active,
about 120 ms, transform only) to: the play button, the home strip
chips, the check-in buttons, the search result rows, and the sheet
close button. Pins: MapLibre owns the marker element's transform,
so do NOT put a transform on the marker itself; use the standalone
`scale` property on an inner element, or skip pins and say why.

## Item 6 (finding 9): the desktop chip rotation pauses under a sheet

The spot chip (desktop only now) must not rotate while a spot
sheet is open, and a click during its fade must open the spot the
user read, not the next one. Pause the rotation timer while a
sheet is open; guard the click during the fade window.

## Item 7 (finding 11): the check-in card and home strip glide

The check-in card currently appears and vanishes instantly, and
the home strip jumps about 60 px when it does. Give the card the
same entrance language as the strip (opacity and transform), and
make the strip glide to its raised position instead of jumping.
Do not animate the strip's `bottom` per frame; a transform-based
offset is the expected route.

## Item 8 (finding 12): one motion system

Adopt the audit's proposal: the sheet's curve,
cubic-bezier(.32,.72,.24,1), becomes the shared curve, with three
durations, 120, 240, and 340 ms. Define them as tokens in
docs/glass.css and swap the main surfaces onto them (sheet,
drawer, scrim, tabs and button presses, home strip, check-in card,
search overlay, star, card entrances). The skeleton shimmer keeps
its linear loop. List in your summary which surfaces moved to
which duration.

## Item 9 (finding 13): the sheet closes faster than it opens

Give the spot sheet a shorter exit than its 340 ms entrance
(about 240 ms, on the shared curve or a touch more accelerate).
Opening behavior must not change.

## Item 10 (finding 14): the Layers/Sources thumb slides

The segmented control's selected pill currently swaps in place.
Make the highlight a single element that slides between the two
segments on the shared curve (transform only). Colors, sizes, and
the control's track stay exactly as shipped.

## Item 11 (finding 15): the search entrance plays once per open

The search overlay's drop animation replays while results render.
Make it play once when the overlay opens and not again until it
has closed and reopened.

## Item 12 (finding 16): reduced-motion changes apply live

The REDUCED flag is read once at load. Make it live: a matchMedia
change listener updates it, and the behaviors it gates (flow loop
versus static frame, chip rotation, the step-per-press play)
follow the new setting without a reload. Keep the refactor
scoped; if a gate cannot follow safely, name it in the summary
instead of forcing it.

## Not in this package

- Finding 17 (the camera landing after the sheet, the spot parking
  behind it) needs a rendered-page check the Mac session cannot
  run. Leave the code alone; state your code-level read of it in
  the summary (durations and the offset) as a proposal only.
- Finding 18 is dormant (the retired Surf tab). No action.

## Verification

Playwright is not installed in this environment, so verify at the
code level: each item's call sites, a diff-read that unrelated
surfaces are untouched, and surf.js passing a syntax check. An
emulator pass from the other side will check the rendered behavior
after the branch is pushed. List every judgment call in your
summary, especially any item you had to scope down.
