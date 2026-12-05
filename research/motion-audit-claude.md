# Motion audit (Claude Code, blind second opinion)

Date: 2026-12-04. Branch: `claude/motion-audit`. Brief: `research/MOTION_AUDIT_BRIEF.md`.
Standard: this repo's `CLAUDE.md` and code first, then the motion-design skill
(`~/.claude/skills/motion-design`). Audit only: no app code, styles or copy changed.
`research/motion-audit.md` and `research/design-viz-audit.md` were not opened.

**Method note.** Everything here comes from reading the code. The rendered 390x844
check that CLAUDE.md asks for could not run in this session: Playwright isn't
installed, and the Chrome extension wasn't connected. Timing numbers are worked
out from the declared values in the code, and the arithmetic is shown each time.
Items marked *verify* need a device or browser pass before anyone acts on them.

Severity: **High** means a wrong value is on screen, an accessibility setting is
ignored, or a timing rule is broken by a wide margin. **Medium** means real cost or
missing feedback. **Low** means polish or consistency.

---

## Inventory (every moving thing)

### CSS transitions
| Surface | Property · duration · easing | Where |
|---|---|---|
| Mode capsule buttons | background/color .18s ease, transform .12s ease; :active scale(.96) | glass.css:80-82, 161 |
| Header buttons, drawer tabs | transform .12s ease, background/color .18s ease; :active scale(.94) | glass.css:161-162 |
| Star (favorite) | transform/color .15s ease; :active scale(1.35) | glass.css:138-141 |
| Drawer `#panel` | transform/opacity .25s ease; hidden = translateY(102%) on phone (opacity 0 also applies, from style.css:75) | style.css:73-75, glass.css:219 |
| Old `#lever` | transform/opacity .25s ease (element is `display:none !important`, dormant) | glass.css:193, 220, 352 |
| Old `#track .handle` | transform .1s (dormant with #lever) | style.css:164-166 |
| Check-in card `#cicard` | opacity/transform .3s (ease by default); sheet-open = translate(-50%,18px) + fade; phone drawer-open = fade only | glass.css:337-340 |
| Lever `#scrub` | opacity/transform .3s; same exits as #cicard | glass.css:519-523 |
| Home strip `#homestrip` | opacity/transform .3s; same exits | glass.css:527-530 |
| Sheet scrim | opacity .28s, visibility delayed .28s on close | glass.css:466-468 |
| Spot sheet `#sheet` | transform .34s cubic-bezier(.32,.72,.24,1), 106% → 0, both directions | glass.css:472, 477 |
| Desktop spot chip `#bestchip` | opacity .36s ease (`.fade`) | glass.css:506-507 |
| Tide gauge fill `.td-fillv` | **height** .25s ease | glass.css:591 |

### CSS keyframes
| Name | What | Where | Live? |
|---|---|---|---|
| `shimmer` | skeleton background-position, 1.2s linear infinite | glass.css:154-156 | Dormant: `.skel` is in `#tab-surf`, which is never shown (index.html:79, surf.js:2265) |
| `rise` | `.spot-wrap` 7px rise + fade, .32s ease, 45ms stagger | glass.css:157-158, surf.js:1663 | Dormant: same hidden tab |
| `tabin` | `.tab.active` 3px rise + fade, .18s ease | glass.css:159-160 | Live (Layers/Sources) |
| `so-drop` | search overlay 6px drop + fade, .18s ease | glass.css:491-492 | Live |
| `pulse` | live-dot box-shadow ring, 2s infinite | style.css:59-61 | Dormant: `#live-dot` hidden (glass.css:353) |
| `blink` | CHP flood marker box-shadow, 1.6s infinite | style.css:213-215 | Dormant: CHP is off in the surf preset (surf.js:145) |
| `split-text-*` | per-character entrance (rise is the one used) | bits/split-text.css:50-77 | Live, once per page load |

### JS-driven motion
| What | Mechanism | Where |
|---|---|---|
| Lever play | `setInterval` 650ms, +1 hour per tick, up to index 143 | surf.js:767-782 |
| Lever drag / day ticks / Now | `input` → `syncScrub` → `paintSpots` (direct, stepped) | surf.js:799-808 |
| Time bubble `#sc-label` | `style.left` set on every sync, no transition | surf.js:690-705 |
| Tide gauge | fill `style.height` (CSS-tweened) + dot `style.bottom` (not tweened) | surf.js:733-736 |
| Swell marker | `style.left`, not tweened, refreshed on lever sync and map `moveend` | surf.js:744-760, 1075 |
| Pins | every `paintSpots` removes and rebuilds every marker (verdict class steps) | surf.js:1645-1666, 830-850 |
| Flow canvas | rAF loop, unthrottled, streaks + wave-size wash, trail fade by destination-out | surf.js:1081-1104, 1125-1140 |
| Map camera | cold open `fitBounds` duration 0; sheet open `easeTo` 700ms, offset -110px | surf.js:1335-1337, 1846, 1856 |
| Desktop spot chip rotation | `setInterval` 4200ms; fade out .36s, swap text at 360ms, fade in .36s | surf.js:1830-1834 |
| Data refresh | `setInterval` 30 min → `loadSurf` re-render (no animation) | surf.js:1737 |
| Raindrops (upstream) | rAF forever; draws about every 30ms when the drops layer is on; surf.js turns the layer on automatically when gauges record rain | app.js:1330-1352, 1669; surf.js:174-193 |
| SplitText | MutationObserver on `#glance`, splits the first "Quick check" `.g-v`, IntersectionObserver plays it | index.html:162-181, bits/split-text.js |

### Reduced motion: what is covered
- **CSS:** `.spot-wrap`, `.tab.active`, `.skel` animations (glass.css:163-165); `#sheet`, `#scrub`, `#bestchip`, `.star` transitions (glass.css:626-629); split-text characters (split-text.css:81-83).
- **JS:** `REDUCED` read once at load (surf.js:681). It gates lever auto-play (one step per press, surf.js:768-772), chip rotation (surf.js:1831), and the flow loop (a single static frame, surf.js:1083-1090). SplitText doesn't split at all under reduce (split-text.js:138-142).
- **Not covered:** listed in finding 6 (CSS) and findings 1, 5 and 16 (JS).

### Layout-property animation
There's exactly one: `.td-fillv` animates `height` (finding 2). Every other transition and keyframe moves transform, opacity, color, background, background-position or box-shadow.

---

## Findings, most serious first

### 1. HIGH · Flow / wave-size wash · With Reduce Motion on, the map shows the wrong hour and then disappears
- **Evidence:** Under `REDUCED`, `startFlow` draws one frame after 350ms and returns without a loop (surf.js:1083-1090). The wash is painted inside `drawFlow` for `idx = selIdx` (surf.js:1141, 1157). Nothing redraws after that:
  - `syncScrub` (surf.js:690-712) never calls `drawFlow`.
  - `syncFlow` only runs on layer toggles (surf.js:2188-2190).
  - `movestart` clears the canvas (surf.js:1076), and `moveend` only refreshes the swell marker (surf.js:1075).
- **Result:** a Reduce Motion user who scrubs the lever sees the lever, pins and swell marker move to Thursday while the wave-size wash still shows load time. The first pan or zoom then wipes the wash and streaks for good.
- **Rule:** reduced motion means "remove movement, keep the information" (skill, context-adaptation). Elements that describe the same value must agree (brief).
- **Fix:** under `REDUCED`, call `drawFlow()` once after `syncScrub` and on `moveend`. Clear the trail first so the static frame never smears.

### 2. HIGH · Lever tide gauge · The fill and the dot describe one value but move separately
- **Evidence:** The fill gets `style.height = pct%` and tweens with `transition: height .25s ease` (surf.js:735, glass.css:591). The dot gets `style.bottom = pct%` with no transition (surf.js:736, glass.css:644).
- **Result:** on every lever change the dot jumps to the new level and the fill catches up 250ms later. During play (one step per 650ms) the two disagree for 250/650 = 38% of every step. During a fast drag the fill trails the dot continuously.
- **Rule:** agreement. One value, one motion.
- **Fix:** move both pieces with the same transform and transition (fill `transform: scaleY(p)` from the bottom, dot `translateY`). Or drop the fill's transition so both step together, like every other lever readout (see finding 10).

### 3. HIGH · Lever play under the spot sheet and the drawer · Playback keeps running with its control hidden
- **Evidence:** `openSpotSheet`, `openPreviewSheet`, `openLogbook` and the drawer toggle never call `stopPlay` (surf.js:1837-1857, 2010-2016; app.js:1648). Sheet-open and phone drawer-open both set `#scrub` to opacity 0 and pointer-events none (glass.css:522-523). The 650ms timer goes on calling `paintSpots`, which calls `renderSheet` (surf.js:1662).
- **Result:** the open sheet's card, verdict and Quick check rebuild every 650ms for up to about 93s (143 steps × 650ms), while the play/pause button that would stop it is hidden. Pins also rebuild every tick under the scrim.
- **Rule:** auto-playing motion longer than 5s needs a reachable pause (skill, accessibility; WCAG 2.2.2). Nothing should move under a modal surface unless it's the subject.
- **Fix:** call `stopPlay()` when any sheet opens and when the phone drawer opens. That's the minimum. Optionally, show a small "Paused at Thu 7 AM" state when the lever comes back.

### 4. HIGH · SplitText on the Quick check verdict line · A 3 to 4 second entrance on the line the sheet exists to answer
- **Evidence:** The wiring passes only `textAlign` and `onComplete` (index.html:178), so the defaults apply: 50ms per character, 1.25s per character, `rise` = translateY(40px) with a clip (split-text.js:35, 114-115; split-text.css:30, 51). The line is `Best now: <spot>, <ft> ft @ <s>s · <verdict>` (surf.js:1683). Characters are counted per grapheme, spaces excluded:
  - "Best now: Crystal Cove, 2 ft @ 12s · Skip it" has 34 characters. The last one starts at 33 × 50 = 1650ms and settles at 2900ms.
  - "Best now: Blackies / Newport Pier, 3.5 ft @ 14s · Pick your window" has 53 characters. The last one starts at 2600ms and settles at 3850ms.
  - Characters are clipped until they're inside the line box. With power3.out, a glyph about 17px tall becomes visible about 310ms after its start (1 − (1−t)³ > 0.575 gives t ≈ 0.248 of 1250ms). So the verdict words, which come last, can't be read until about 1.9 to 2.9s after the play starts.
- **Context:** it plays as the sheet opens, alongside the sheet slide (340ms), the scrim (280ms), the camera `easeTo` (700ms), the lever/strip/card exits (300ms) and the flow streaks. That's at least six things moving at once.
- **Rules broken:**
  - The stagger alone is 1.6 to 2.6s against the skill's <500ms stagger budget.
  - Each character runs 1250ms against the 200 to 400ms entrance band.
  - The travel is 40px on about 14.5px text, close to 3× the glyph height.
  - It breaks the 1/3 rule for simultaneous elements.
  - The verdict, the hero, lands last.
- **Fix:** if the entrance stays, pass `{ delay: 12, duration: 0.32 }` and a rise of about 0.4em, and start it after the sheet settles (340ms). The stagger then fits the micro-cascade budget: 52 × 12 = 624ms, still long, so a word-level split or a single whole-line fade is better. Either way the verdict should be readable the moment the sheet lands.

### 5. HIGH · Raindrops (upstream, app.js) · Full-screen particle rain plays under Reduce Motion, and the weather turns it on
- **Evidence:** `animateDrops` has no reduced-motion check (app.js:1330-1352). It moves up to 2,600 streaks across the whole viewport (app.js:1308). surf.js turns the drops layer on whenever gauges record rain (surf.js:174-193, timers at 2.5s and 25s).
- **Result:** on a rainy day, a user who asked for less motion gets full-screen moving rain they never chose. The rAF also wakes about 60 times a second forever and runs `layerOn("drops")`, a `querySelector`, even with the layer off (app.js:1331-1332).
- **Rule:** never auto-play loops under reduced motion. Full-screen motion is a vestibular trigger (skill, context-adaptation).
- **Fix:** in surf.js's auto-on (`autoDrops`), skip the auto-enable when `REDUCED`. The manual toggle still works. Separately, a marked app.js patch could return early under reduce, and stop the rAF while the layer is off.

### 6. MEDIUM · Reduced-motion coverage gaps in CSS
- **Evidence:** the two reduce blocks (glass.css:163-165, 626-629) miss these live surfaces:
  - **Drawer `#panel`:** slides about 506px (60dvh of 844; glass.css:406 overrides the 54dvh at glass.css:215) over 250ms (style.css:73; glass.css:219). It's the largest moving surface and not covered.
  - **`#homestrip` and `#cicard`:** the 18px exit slide (glass.css:337, 527).
  - **Search overlay `so-drop`:** the 6px drop (glass.css:491).
  - **`.td-fillv`:** the height tween (glass.css:591).
- **Visible failure:** under reduce, opening a sheet makes `#scrub` vanish instantly (it's covered) while the home strip and check-in card above it still slide 18px over 300ms. The stack splits apart.
- **Rule:** under reduce, keep opacity, drop spatial movement (skill).
- **Fix:** add `#panel, #homestrip, #cicard, .td-fillv` to the reduce block. Keep their opacity fades and drop the transforms, as the `#scrub` rule does. `so-drop` can become a plain fade. The dormant `pulse` and `blink` keyframes could join for safety.

### 7. MEDIUM · Flow canvas loop · Runs at full frame rate under an open sheet and drawer
- **Evidence:** `step` re-queues rAF with no throttle and no pause condition (surf.js:1099). Each frame does a full-canvas `destination-out` fill (surf.js:1136-1138): at dpr 2 on 390x844 that's a 780×1688 px fill, plus up to 450 streaks (240 swell + 210 wind on phone) and the wash draw. That's 60 times a second while the sheet covers up to 84dvh and the scrim dims the rest. The upstream drops loop caps itself to about 33fps (`ts - lastFrame < 30`, app.js:1332).
- **Rule:** ambient motion can run at 30fps (skill, performance budgets). Don't spend frames on content behind a modal.
- **Fix:** skip `drawFlow` while `body.sheet-open` is set (keep the last frame), and throttle the loop to about 30fps. The loop running while the map is idle is deliberate and stays (see Passes).

### 8. MEDIUM · Press states · Most tap targets give no press feedback
- **Evidence:** only four selectors have `:active`: `#modes button`, `.tabs button`, `.hdr-buttons button`, `.star` (glass.css:82, 141, 162). The fifth, `#track` (style.css:166), is dormant. These have none:
  - `#sc-play` (the primary play button) and `#sc-now`
  - `.lv-tick`, `.hs-chip` (the home strip, the cold-open answer)
  - `.cic-b`, `.ci-b`, `.ci-save`, `.ci-open`
  - `.save-btn`, `.arow`, `.so-results button`
  - `.sheet-x`, `.wash-seg button`, `.lb-open`
  - pins and `#bestchip`
- **Rule:** press feedback within 100 to 150ms, consistent per interaction (skill, interactive feedback).
- **Fix:** one shared rule for these buttons, `:active { transform: scale(.96) }` with `transition: transform .12s`. Pins get the press on `::before`, since MapLibre owns the marker's transform (glass.css:168).

### 9. MEDIUM · Desktop spot chip (≥1250px) · Auto-rotation with no pause, and the target changes under the pointer
- **Evidence:** rotates every 4200ms, forever (surf.js:1831-1834), including under an open sheet (the chip is z 25, the scrim z 34). The text swaps at 360ms, mid-fade (surf.js:1833). A click opens whatever spot is showing at that instant (surf.js:1829). So a click during the 720ms fade-out and fade-in can open the next spot, not the one the user read.
- **Rule:** auto-updating content over 5s needs pause, stop or hide (WCAG 2.2.2; skill, accessibility).
- **Fix:** pause the rotation on hover and focus and while the sheet is open, and resume after a beat.

### 10. MEDIUM · Lever readouts · One element tweens, the rest step
- **Evidence:** on each hour change these step instantly: pins (rebuilt, surf.js:1665), the wash (re-rendered per `idx`, surf.js:1157), the tide dot, the swell marker (surf.js:757), the bubble and the title text. Only the tide fill tweens. Also, the fill tweens `height`, a layout property, inside a backdrop-filter glass card. That's small (the fill is absolutely positioned and 12px wide), but each frame of the 250ms re-lays-out and repaints over a blurred backdrop.
- **Rule:** consistency, same interaction = same motion. Prefer transform over layout properties (brief; skill, performance tier).
- **Fix:** decide on one behavior. Stepping is honest for hourly data and matches 9 of the 10 readouts, so the cheapest consistent fix is to remove the fill's transition (this also settles finding 2). If tweening is wanted, use transform on both fill and dot.

### 11. LOW · Check-in card and home strip · They appear, vanish and jump with no transition
- **Evidence:** the card shows and hides by `style.display` (surf.js:2063, 2081), which can't transition. When it hides, `positionHomeStrip` moves the strip's `bottom` by card height + 8px in one frame (surf.js:1350-1358, 2064). The home strip itself first appears by `display = ""` (surf.js:1397).
- **Result:** tapping "Didn't surf" removes the card and snaps the strip down about 60px with nothing to connect the two states.
- **Rule:** entrances and exits should have spatial continuity, about 200 to 300ms for card-weight elements (skill, duration table).
- **Fix:** fade and slide the card out (opacity + translateY, about 200ms) before `display:none`. Move the strip with a transform transition, not a `bottom` jump.

### 12. LOW · No motion system · Ten durations and stock `ease` almost everywhere
- **Evidence:** UI transitions use 120, 150, 180, 250, 280, 300, 320, 340 and 360ms, plus 1.2s and 1.25s. Every transition except the sheet uses the stock `ease` keyword or the default. The two bottom surfaces disagree: the drawer is 250ms `ease`, the sheet 340ms `cubic-bezier(.32,.72,.24,1)`.
- **Rule:** one signature easing for about 80% of motion and a three-step duration palette (skill, brand motion identity). Same interaction, same motion.
- **Fix:** adopt the sheet's curve as the signature, with a palette of 120ms (press), 240ms (fades, small exits) and 340ms (surfaces). Put them in custom properties beside the tokens. Hand-written, since the token files are generated.

### 13. LOW · Spot sheet exit · Reuses the entrance's duration and decelerate curve
- **Evidence:** a single `transition: transform .34s cubic-bezier(.32,.72,.24,1)` covers open and close (glass.css:472).
- **Rule:** exits should be 30 to 50% shorter than entrances and accelerate (skill, enter > exit).
- **Fix:** on close, use about 240ms with an accelerate-leaning curve, for example `cubic-bezier(.3,0,.8,.15)`, via a `:not(.open)` transition rule.

### 14. LOW · Layers/Sources segmented control · No sliding thumb
- **Evidence:** the selected pill crossfades between two buttons (background .18s, glass.css:161) and the panel content rises 3px (glass.css:159). The control is styled as an Apple segmented control (glass.css:705-725), whose thumb slides.
- **Fix:** one absolutely positioned thumb behind the buttons, moved with `translateX` over about 240ms. Optional.

### 15. LOW · Search overlay · The drop entrance replays while typing
- **Evidence:** `ov.hidden` toggles each time results go empty and then come back (surf.js:2129). Each show restarts `so-drop` (glass.css:491).
- **Fix:** keep the overlay shown while search is open and hide only the empty results list, so the drop plays once per open.

### 16. LOW · `REDUCED` is read once
- **Evidence:** `matchMedia(...).matches` at load, with no change listener (surf.js:681). The CSS reduce rules respond live; the JS gates (play, chip, flow, and finding 5's fix) don't until reload.
- **Fix:** keep a `MediaQueryList` and update a live flag on `change`.

### 17. LOW · Camera on sheet open · Lands 360ms after the sheet *(verify)*
- **Evidence:** `easeTo` runs 700ms (surf.js:1846, 1856) against the sheet's 340ms. The map is still sliding under the scrim after the sheet has settled.
- **Reduced motion:** the code doesn't gate this. MapLibre's camera methods skip animation under `prefers-reduced-motion` unless `essential: true`. Confirm on the pinned 5.24.1.
- **Placement:** the -110px offset puts the spot at about 312px from the top on an 844px screen, which a tall sheet (up to 84dvh, top edge about 135px) covers.
- **Fix:** match the camera to the sheet (about 400ms), and set the offset from the sheet's measured height.

### 18. LOW (dormant) · Retired Surf tab · Motion that would replay on every tick if the tab returned
- **Evidence:** `paintSpots` rewrites `#spots` with staggered `.spot-wrap` rises (5 cards: 4 × 45 + 320 = 500ms) on every play tick and drag input (surf.js:1663). The skeleton shimmer lives there too (index.html:79). `#tab-surf` is never shown (surf.js:2265), so none of it runs today.
- **Fix:** none needed now. If the tab returns, play the rise on first render only.

---

## Passes, do not change

- **Sheet entrance:** transform only, 340ms, with a deliberate iOS-style decelerate curve (glass.css:472). It's right for a heavy surface traveling up to 709px.
- **Scrim close pattern:** opacity fades and then `visibility` flips after it (glass.css:466-468), so the scrim never blocks taps mid-fade and never pops.
- **Sheet-open exits for lever, strip and card:** transform + opacity, 18px, 300ms. Short travel, GPU properties. (Only the curve and the reduce coverage are noted above.)
- **Press scale on capsule, header and tabs:** .94 to .96 at 120ms (glass.css:82, 162). It's within the <150ms press norm.
- **Star pop:** the scale(1.35) on press is a deliberate "favorited" accent, and the reduce block removes the tween.
- **Time bubble tracks the thumb 1:1:** no transition on `#sc-label` (surf.js:704). Direct manipulation must not lag.
- **Hourly data steps during play and drag:** pins, wash, swell marker and verdicts change per hour without tweening. That's honest for hourly forecasts. (Finding 10 only asks the tide fill to match.)
- **Play cadence:** 650ms per hour reads as a sequence, not a blur. Reduce Motion turns play into one step per press (surf.js:768-772). That's a thoughtful alternative and should be kept.
- **Cold-open framing:** `fitBounds` with `duration: 0` (surf.js:1335-1337). There's no camera fly on load.
- **Flow trails cleared on `movestart`:** this stops screen-space trails from smearing during pan and zoom (surf.js:1076).
- **The flow loop running while idle:** the moving current is the product's main visual, and running it while nobody is touching the map is deliberate. (Only the pause under modal surfaces and the 30fps cap are asked for, finding 7.)
- **Chip rotation gated by `REDUCED`** (surf.js:1831), and removed below desktop width entirely.
- **SplitText's accessibility plumbing:** an sr-only full string, an aria-hidden visual copy, no split under reduce, a CSS backstop if the preference flips, and `will-change` dropped on completion (split-text.js:138-178; split-text.css:40, 81-83). The plumbing is right even though the timing isn't (finding 4).
- **No layout-property animation anywhere except `.td-fillv`.** Every other surface animates transform, opacity or color.
