# Motion audit: Waves web app

Run 2026-12-04 (evening), at Kevin's request, mirroring the Hearth
motion review the same day. Method: full inventory of every
`transition`, `animation`, and `@keyframes` in docs/glass.css and
docs/style.css, every JS-driven animation in docs/surf.js, docs/app.js,
and docs/bits/split-text.js, checked against the standing rule (never
animate layout properties; motion rides transform and opacity) and
against micro-interaction timing norms (state changes and entrances
land in roughly 100 to 400 ms). Audit only: no code changed.

## Findings, most serious first

### 1. The tide gauge fill animates `height` (layout property)

`docs/glass.css` `.td-fillv { transition: height .25s ease; }`, and
`docs/surf.js` sets `fill.style.height` on every scrub sync. Height is
a layout property: during a lever drag the fill reflows continuously
and the transition makes it lag behind the pointer, while the tide dot
beside it (positioned by `bottom`, no transition) tracks instantly, so
fill and dot disagree mid-gesture. During playback it smears between
the 650 ms steps. Fix: drive the fill with `transform: scaleY`
(transform-origin at the bottom) and drop the transition, so fill and
dot move together, the way the dot already does.

### 2. The SplitText entrance is far too slow and too large for the verdict line

The Quick check verdict line runs the port's defaults: 1.25 s per
character, 50 ms stagger, rise from 40 px. A 10 to 20 character line
takes about 1.7 to 2.2 s to finish landing, and the 40 px travel is
over twice the line's font size. This is the app's most-read line, the
one-glance answer; its entrance should be a beat (a few hundred ms
total), not a sequence. Fix: pass explicit options at the wiring
(duration about 0.45 s, stagger about 12 ms, or the fade effect),
keeping the play-once behavior. The port's own housekeeping is good:
prefers-reduced-motion leaves the text unsplit (JS check plus a CSS
media rule), an sr-only copy serves assistive tech, and `will-change`
is dropped when the animation completes.

### 3. No shared easing standard

Exactly one cubic-bezier exists in the app's CSS, the sheet's
.34 s curve (which is good). Every other transition uses the stock
`ease` keyword, and durations are ad hoc: .12, .15, .18, .25, .28,
.30, .34, .36 s. Nothing is broken individually; there is no system,
so each new surface re-rolls the dice. Fix: two tokens in glass.css
(a glide curve for entrances and sheets, a standard curve for state
changes) and the main surfaces swapped onto them.

### 4. Reduced-motion coverage is partial

Covered today: the sheet, the scrubber, the spot chip, the star, the
card entrances, the skeleton, and (in JS) autoplay, the flow loop, and
the chip rotation. Not covered: the drawer slide (style.css #panel
transition), the search overlay drop (so-drop), the tide fill
transition (finding 1), the tabs and header button press transitions,
and the home strip and check-in card fades. Fix: extend the
prefers-reduced-motion block in glass.css to the remaining surfaces.
(Upstream's pulse and blink keyframes are also unguarded, but those
elements are not rendered in surf mode.)

### 5. Playback steps at 650 ms, and one element was smoothed to hide it

The play loop advances one forecast hour per 650 ms tick with a full
re-render. Pins, timeline, and label step together, which reads fine
for a forecast scrubber; the tide fill's height transition was the
only smoothed piece, which is why it looked off. Fixing finding 1
makes playback motion consistent. Interpolating the playhead is
possible but not recommended: the steps are the data's resolution.

### 6. The flow loop keeps running under the open spot sheet

The requestAnimationFrame particle loop stops on layer toggles, but
with the sheet covering the map it keeps drawing its 450 to 600
particles. Background tabs are throttled by the browser and
reduced-motion gets a static frame, so this is battery polish, not a
bug. Fix when convenient: pause while the sheet is open.

## Passes (do not change)

- The spot sheet: .34 s cubic-bezier(.32,.72,.24,1) on transform and
  opacity, with the scrim fading at .28 s.
- The drawer: transform and opacity only.
- Press states: scale .94 at .12 s on tabs and header buttons.
- Card entrances: rise and tabin keyframes, transform and opacity,
  .32 s and .18 s.
- The skeleton shimmer: background-position at 1.2 s linear (linear
  is correct for a loop).
- Map camera: MapLibre easeTo at 700 ms on spot open; the cold-open
  frame is instant (duration 0), which is right for a load state.
- surf.js gates autoplay (step per press), the flow loop (static
  frame), and chip rotation on prefers-reduced-motion.
