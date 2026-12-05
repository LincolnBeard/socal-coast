# Motion package 1 build brief: the three correctness fixes

Run this in a fresh Claude Code session in this repo, on a branch
named `claude/motion-1`. Source: findings 1, 3, and 5 of
`research/motion-audit-claude.md` (the blind audit; the earlier
`research/motion-audit.md` converges where they overlap). Build only
these three fixes. One commit per fix, on the branch. Do not push,
do not merge, do not touch anything else.

Standing rules for all three: the repo's `CLAUDE.md` governs; the
non-reduced-motion experience must not change in any way; keep each
fix inside the surface it repairs.

## Fix 1: under Reduce Motion, the wave-size map must stay current

Finding 1 in the audit. Today, with prefers-reduced-motion set,
`startFlow` (docs/surf.js) draws one static frame of the flow canvas
and nothing ever redraws it: scrubbing the lever leaves the wash on
the load hour, and the first pan hard-clears the canvas on movestart
with no redraw on moveend (the moveend handler calls renderSwell,
which is only the lever's scale marker, not the canvas).

Required behavior, reduced motion only:
- After every lever change (range input, Now, day-tick jumps,
  day-timeline cell taps, the one-step-per-press play), the static
  frame redraws once, for the newly selected hour.
- After a map pan or zoom settles (moveend), the static frame
  redraws once for the new view.
- Layer toggles keep working exactly as they do now (syncFlow
  already routes them).
Extract the one-shot draw into a named helper and call it from the
places above. The animated path (requestAnimationFrame loop) must
be untouched.

## Fix 2: opening a sheet or the drawer stops playback

Finding 3 in the audit. The play interval keeps advancing under an
open spot sheet (rebuilding it every 650 ms, up to about 93 s) and
under the open drawer, with the play button covered in both cases.

Required behavior: opening the spot sheet (every path that opens
it: pin, chip, search, home strip, all-spots row, map tap) and
opening the drawer both call the existing stopPlay(). Closing
either does not resume; the user restarts play manually. No other
playback behavior changes.

## Fix 3: the weather must not turn raindrops on under Reduce Motion

Finding 5 in the audit. `autoDrops` in docs/surf.js turns the
upstream raindrops layer on when coastal gauges report rain, with
no reduced-motion check, and app.js animates up to about 2,600
streaks across the whole screen.

Required behavior: when prefers-reduced-motion is set, autoDrops
never enables the layer. A manual toggle in Layers still wins
exactly as it does today (a user who turns drops on themselves
gets them). Check the scope of the existing REDUCED constant
before reusing it; if it is not visible where autoDrops lives, read
the media query there instead of restructuring.

## Verification

Playwright is not installed in this environment, so verify at the
code level and say exactly what you checked: each fix's call sites,
that the non-reduced paths are unchanged (diff-read them), and that
the three commits are separate and scoped. An emulator pass from
the other side will check the rendered behavior after the branch
is pushed. In your summary, list any place where the required
behavior forced a judgment call.
