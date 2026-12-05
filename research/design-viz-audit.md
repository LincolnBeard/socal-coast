# Data visualization and design audit: Waves web app

Run of `research/DESIGN_VIZ_AUDIT_BRIEF.md`, 2026-12-04, about 2:15 PM PT. Audit only: no app code, styles, or copy changed.

> **Status note (2026-12-04, evening).** This report is a historical
> record: it measures the live site as it was that afternoon, at
> `a4a8507` (surf.js?v=72). Two fix batches drawn from it shipped and
> were verified live the same day. Batch A (`55d8d13`, surf.js?v=73)
> covers the truth findings: one headline number (the scored total
> height) everywhere, the water word leading capped chips, no best
> window on a fully capped day, no "clean" in water copy at any
> break, the outlook never printing a clearing date earlier than the
> cap, buoy observation time on the card, and the forecast view
> following the lever. Batch B (`741585f`, surf.js?v=74) covers the
> legibility findings: verdict pill contrast in both themes, full
> timeline tap targets, the compass dial (buoy swell arrow restored,
> wind arrow neutral and dash-coded), pin glyphs as a second channel,
> swell scale boundary ticks, the legend ramp and grid note, the
> light-theme ramp, and 44px targets. Finding F-4 was also fixed
> later that day: the coastline the wash masks against is now CDIP's
> backbeach trace instead of the hand-drawn polyline. Parked, still
> open: F-3 (contour smoothing), P-2 (pin clustering at low zoom),
> H-5 (dock stack height). Nothing in the findings below was edited;
> they describe the site as measured, not as it stands now.

## Verdict

The data surfaces are well built underneath and badly let down at the top layer. Sourcing is labeled on every card, one size ramp drives the lever, the wash, the streaks, the dots, and the fronts (the lever swatches match the wash band colors to within 8 RGB and 0.05 alpha), and the dark-theme ramp steps up in lightness the way a size scale should. But the numbers a surfer reads first don't agree with each other, and several water-honesty rules hold in the logic and break in the presentation. **The worst problem: the card's headline number is not the number behind the verdict.** Every core card today read "2.3 ft swell" (San Clemente: "1.6 ft swell") while the why list on the same card said "Swell over 4.5 ft offshore, serious size". The headline is the buoy's swell component. The verdict and the why list score total height (NDBC 46222 WVHT 1.8 m = 5.9 ft, wind waves 5.2 ft). A surfer reading the big number sees a fun 2 ft day. The app's own call is a 6 ft wind-chop mess. Close behind it: on a day when the water cap covered every break, the timeline still highlighted a "Least bad window" and the home strip cut the "dirty water" reason off with an ellipsis. Findings: **9 high, 12 medium, 9 low.**

## Method and conditions

- Live site (`surf.js?v=72`, `glass.css?v=66`, the same as the repo at `a4a8507`). Playwright 1.x driving Chromium's headless shell with iPhone emulation: 390 x 844 CSS px at 3x, touch, iOS user agent, America/Los_Angeles, geolocation at Huntington Pier. Dark (`?theme=dark`) and light (`?theme=light`). The harness lives in the session scratchpad and is not committed.
- Caveat: this is Chromium, not WebKit. Backdrop blur, font rasterizing, and range-input hit testing can differ a little on a real iPhone. Sizes are CSS px, and 1 CSS px equals 1 pt on iOS.
- Seeded state: favorites Huntington Pier, Crystal Cove, Lower Trestles (a library break). Six logbook records with instruments, so the tally renders. No check-in today, so the check-in card shows.
- Contrast on matte surfaces (sheet, card) comes from the computed colors, composited through every ancestor background and opacity. Contrast on glass surfaces (lever, home strip, check-in card, legend, best chip) comes from the rendered pixels: each screenshot is taken with all text made transparent, each glyph box is sampled, the text color is composited onto every pixel, and the result is reported as the 5th-percentile ratio ("worst") and the median ("typ"). Three frames per backdrop, because the flow layer animates. Four backdrops per theme: as loaded, ocean-heavy (wash plus wind streaks behind the dock), land-heavy, and coast.
- Conditions on the day: after rain, every break was capped "Skip it" for water, with outlooks at low, elevated, and high. So the green and amber verdict colors were never on screen. Their contrast and color-vision numbers below are computed from the CSS and tokens, using the same compositing math that reproduced the measured red values exactly (3.56 dark, 2.58 light).
- Floors (owner's HIG pass): text at least 11 pt; hit targets at least 44 pt; contrast at least 4.5:1 under 14 pt and 3:1 at 14 pt and up. For non-text marks (bars, dots, arrows) I applied the WCAG 1.4.11 3:1 floor.

---

## Findings by surface

### 1. Lever (bottom dock)

**L-1. Swell scale labels collide and sit under the wrong colors.** *Medium.*
Evidence, both themes, 390 px: the ramp runs x 189 to 361 (172 px). The five labels are nowrap flex items that grow to their text width, so they sit edge to edge with 0 px gaps ("under 1½1½-33-4½4½-6½6½+ ft") and drift right of their swatches. "under 1½" spans 189 to 238 while its swatch ends at 221 (17 px overrun). "4½-6½" spans 294 to 333 against a swatch at 286 to 329. The last label runs 7.4 px past the end of the bar.
Why it matters: this is the only size key in the app, and at the owner's width it can't be read, and where it can, each label points at the wrong color.
Fix: drop the per-band labels and put the four boundary values (1½, 3, 4½, 6½) at the band edges as ticks, with "ft" once. Or shorten them to "<1½ / 3 / 4½ / 6½+" and set `min-width:0; overflow:visible` on the flex spans. *CSS-only (tick version: markup).*

**L-2. The "Swell size" readout is an unlabeled map-center model value, and it disagrees with every card.** *Medium.*
Evidence: live, the lever read "3.0 ft" while every chip and card read "2.3 ft". At Sat 7 AM the lever read "2.9 ft" while the strip chips read "4.2 ft" and "3.8 ft". `renderSwell` (surf.js:727) samples the Open-Meteo grid swell at the map center, falling back to offsets out to sea when the center is on land (it was over Costa Mesa).
Why it matters: the number sits under a heading that sounds universal and above the key. A user reconciling it with their spot's card finds three different sizes.
Fix: label it ("Offshore model, map center 3.0 ft"), or tie the marker to the open or favorite spot, using the same total-height number as the card (see X-1). *Data/encoding change.*

**L-3. Lever hit targets under 44 pt.** *Medium.*
Evidence: the day ticks measure 27.8 to 37.7 x 25 (Fri through +5d). The time bubble `#sc-label`, which is the mobile way back to Now, is 40.1 x 19. The `#sc-range` track is 328 x 5 with a 20 px thumb. Play (46 x 46) and Now (55 x 40) are close to the floor.
Fix: pad the ticks to 44 tall (`padding: 14px 7px` with a negative top margin), pad the bubble with a transparent `::after` hit area, and wrap the range in a 44-tall touch zone. *CSS-only.*

**L-4. `#sc-sub` contrast under 4.5 in light.** *Low.*
Evidence: "Live buoys + offshore model", 12 px/400 at opacity .62, measured 4.33 worst and 4.55 typical on light (coast backdrop), and 4.60 worst on dark (ocean).
Fix: opacity .62 to .75, or use `--text-2` with no opacity. *CSS-only.*

What works and should stay: the tide gauge (5-day high and low ticks, a fill, and a dot, with the text carrying ft, direction, and the next high), whose contrast is 7.3 or better on dark and 8.6 on light. The play header type (title 9.5 or better worst on dark, 12.9 on light). The time bubble at 19.2:1 in both themes. Day ticks that jump to 7 AM.

### 2. Spot sheet day timeline

**T-1. A "Least bad window" is highlighted on days the water cap covers completely.** *High.*
Evidence, dark and light, every core spot plus Salt Creek, Lower Trestles, and Doheny: with the cap running to Sat 2 PM or later, the header read "Least bad window 12 PM to 3 PM · tide rising". Three red cells were raised to full opacity. Salt Creek's card showed this directly above "Stay out of the water at this break."
Why it matters: the highlight and the word "window" invite a session. The water reason is the reason for the Skip, and no hour of the day escapes it.
Fix: when every daylight hour is under the cap, show no window. The header reads "No window today: water" (or names the cap reason), and no cells get the `win` class. *Data/encoding change (client only, so no runoff parity impact).*

**T-2. Timeline cells are untappable, and in light the bars almost vanish.** *High.*
Evidence: 16 cells at 19 x 3 to 19 x 6 px today. Height is score x 0.3 px, so a capped day is all 3 to 6 px. Non-text contrast against the card: dark red at the .35 rest opacity is 1.53:1 and at the .16 night opacity 1.19:1. Light green and amber at full strength are 1.62:1 and 1.60:1, at .35 about 1.2:1. Window against non-window in light is 1.33 to 2.18 (green/amber to red).
Why it matters: tap-to-hour was a persona-panel fix, and at 3 px it can't be hit. In light, a "Good to go" bar is close to invisible.
Fix: make each cell a full 32 px tall button (the strip height) with the bar drawn inside it as a child or `::before`. That gives a 19 x 32 visual cell, and you can widen the hit area with negative margins, or accept 19 px wide with a 44 px tall strip. Set a 3:1 floor for bars: darker hues in light (for example green `#1f9d45`, amber `#b86e00`) and a rest opacity of at least .55. *CSS-only (bar-as-child: markup).*

**T-3. Hour labels at 9.5 pt.** Counted with C-4 (sub-floor text); see X-4.

What works and should stay: bar height encodes score alongside hue, so the timeline doesn't rely on hue alone. The best window is marked by luminance (opacity), not hue, which survives color-vision deficiency in dark (window against rest is 3.5:1 for green and amber). Night dimming follows real NOAA sunrise and sunset. The `sel` dot follows the lever.

### 3. Compass dial

**D-1. The dial misencodes: no swell arrow on live buoy cards, verdict hues reused for wind, an unreachable color, and to/from conventions mixed.** *Medium.*
Evidence:
- On all five core cards live, the dial drew only the wind arrow. `loadSpot` nulls `swellDir` when the buoy is used (surf.js:501), so `dialS` is null, even though the text right beside it says "@ 11s W". Library and forecast cards draw both arrows.
- Wind arrows reuse the verdict palette (green offshore, red onshore, amber "Sideshore") with a different meaning, on the same card as a red "Skip it" pill.
- The amber branch tests `label === "Sideshore"`, but `windClass` returns "Cross-shore" (surf.js:224 vs 1514). Amber never renders, and cross-shore falls through to the same gray as "Light".
- The arrows point where water and air go (deg + 180) while the text gives the from-direction ("NW", "W"), and the dial has no key.
- Size and contrast: N is 7 pt. The ring is 1.73:1 (dark) and 1.31:1 (light). In light, the arrows are 1.6:1 (offshore green), 2.06:1 (swell blue), and 2.28:1 (gray).
- Arrow lengths clip at 4.5 ft and 16 mph, so a 5 ft and a 10 ft swell draw the same arrow.
Why it matters: offshore versus onshore is half of a go/no-go call. Here it's color-only, the colors collide with the verdict, and cross-shore can't be told from calm.
Fix: map the buoy's `swell_dir` label to degrees for the arrow (`compass` in reverse). Give wind its own encoding, for example arrow color neutral `--text` with a small text tag ("OFF", "ON", "X") at the tail. Fix the label test to "Cross-shore". Put the convention in the aria-label and a one-time tooltip ("arrows show where it's heading"). N at 11 pt. Ring at 3:1. Dark arrow hues for light. *Markup plus CSS; the label test is a one-word data fix.*

What works and should stay: one glyph combining two vectors at 46 px, arrow length growing with magnitude, and an aria-label present.

### 4. Spot card

**C-1. The headline number contradicts the verdict and the why list.** *High.*
Evidence, dark and light, 2:15 PM, all five core spots: the headline read "2.3 ft swell @ 11s W" (San Clemente "1.6 ft swell @ 13s SSW"). The why list read "Swell over 4.5 ft offshore, serious size. Wind waves 5 ft stacked on the swell". `/api/spots`: `swell_ft 2.3, wvht_ft 5.9, windwave_ft 5.2`. The NDBC 46222 realtime file confirms WVHT 1.8 m and SwH 0.7 m at 21:26Z. The card prints `swellFt` (surf.js:1519), and `scoreSpot` scores `sizeFt` = WVHT (surf.js:502, 510). The why text also calls total height "Swell" (surf.js:231 to 234). The same 2.3 shows on the home strip, the best chip, "All spots", "Quick check", and the check-in's "We said: Skip it, 2.3 ft."
Why it matters: this is the go/no-go number, and it understates the scored size by 2.5 to 3.7 times on a wind-chop day.
Fix: make the headline the scored number ("5.9 ft total"), with "2.3 ft swell @ 11s W · 5.2 ft wind waves" as the subline. Change the why text to "Waves over 4.5 ft offshore". Carry the same number to the strip, the chip, and All spots. **Do not silently change `call.swell_ft` in check-in records**: add a new field (for example `call.total_ft`) so the logbook, the archive, and any scoring stay comparable (scoring-rules.md). *Data/encoding change.*

**C-2. The model nearshore line outweighs the measured source, and the buoy's observation time is never shown.** *Medium.*
Evidence: "Nearshore model (CDIP MOP OC515): **4.2 ft**" is 13 pt with a 700-weight value. "Source **Buoy 46222 (NDBC), 17 mi away**" is in the 12 pt grid. `mop.t` (20:00Z) is in the payload and never rendered. No buoy timestamp reaches the client at all (`/api/spots` serves no obs time).
Why it matters: the model line reads as the authoritative size, and a stale buoy (one that stopped reporting) would display identically to a live one.
Fix: set the MOP line to the grid's 12 pt with a 600-weight value, and append its age ("model, 20 min ago"). Serve the buoy's obs time (a CORS-safe field the app renders) and show "measured 25 min ago". Grey the value past 3 hours. *Markup (plus one server field: needs Kevin's approval under the lockdown's "only the buoy fields the app renders" rule).*

**C-3. The verdict pill fails contrast in both themes.** *High.*
Evidence: 11 pt/750 uppercase. Measured "SKIP IT" is 3.56 on dark and 2.58 on light. Computed with the same math: "GOOD TO GO" 5.40 dark and **1.65** light, "PICK YOUR WINDOW" 7.01 dark and **1.25** light (yellow `#ffcc00` on a yellow tint over `#f2f2f7`).
Why it matters: it's the verdict.
Fix: use a solid fill with dark or white text (for example light `#1f7a35` with white, `#8a5a00` with white, `#c8102e` with white; in dark keep the tint and move bad to `#ff6b6b`), or keep the tints and use darker text hues in light. Set the pill at 12 pt or larger. *CSS-only.*

**C-4. Sub-floor text and links.** *Medium* (see X-4 and X-5): timeline hour labels are 9.5 pt and the dial N is 7 pt. Section heads "Water" and "Quick check" are 10.5 pt. In light, the "Check OC Health beach status" link is 3.70:1 at 12 pt, and the favorite star is 1.63:1. The inline links "CDIP" (30 x 16) and "Check OC Health beach status" (173 x 15) are below 44 tall. The star is 36 x 36.

**C-5. "All spots" rows show a bare score.** *Low.*
Evidence: "1.6 ft · 20", "2.3 ft · 5", with no unit or label. Screen readers get "surf score 5 of 100" but sighted users don't.
Fix: "Skip it · 2.3 ft" (the verdict word) or "score 5/100". *Markup.*

**C-6. Precision beyond the instrument.** *Low.*
Evidence: NDBC reports heights to 0.1 m (0.33 ft), and the card prints 0.1 ft ("2.3 ft"). Open-Meteo heights are also 0.1 m.
Fix: round to the nearest half foot for model and buoy heights, and keep 0.1 only for tide. *Data/encoding.*

What works and should stay: the source line on every card ("Buoy 46222 (NDBC), 17 mi away", "Offshore model", "Offshore model (forecast)"). The MOP labeled "model" with a CDIP credit and a "harbor-mouth proxy" flag. The water reason leading the why list under a cap. The outlet Water block order (county line, then "Stay out of the water at this break", then the clock framed as "a floor, not an all-clear"). Body text contrast of 6.59 (dark) and 5.20 (light), primary values 13.9 and 15.8. Distance labels.

### 4a. Water block

**W-1. "Runoff: clean." copy path at non-outlet breaks.** *High (standing rule in the brief).*
Evidence: surf.js:1544 renders `clean. 0.xx in over the last 72 hours is under the 0.20 in county advisory threshold.` for every non-outlet break with a storm total under 0.20 in. It wasn't on screen today (every break was dirty), but it is the default dry-day copy at Blackies, Newport, Huntington, Crystal Cove, San Clemente, and every non-outlet library break.
Note the rule conflict: the brief says water copy never says clean. CLAUDE.md says "Do not extend the flat 'clean' wording to outlet spots", which implies it was accepted at non-outlets. Kevin's ruling is needed.
Fix: "No runoff flag. 0.xx in over 72 h is under the 0.20 in county advisory threshold." *Copy (markup).*

**W-2. The outlook shows an earlier clearing date than the cap enforces.** *High (outlook-never-lifts rule, at the presentation layer).*
Evidence: Crystal Cove (dark and light) showed "Runoff: dirty water, clears around Mon 2 AM" and then "Water outlook: Possibly dirty. Clearing window Dec 4 to Dec 5." Salt Creek showed the same pair under "Stay out of the water at this break." The logic is right (`cap = max(outlook, flat)`, surf.js:516), but the card hands the reader a date two days earlier than the cap.
Fix: when the flat clock or the county outlasts the outlook window, don't print the window. Write "Outlook: possibly dirty; the 72-hour rule runs longer here (Mon 2 AM)." Or clamp the shown window's end to at least the cap's `until`. Mirror any server-side text the same way. *Copy/encoding (client; server text if `reason` changes).*

**W-3. "Typical for this break." reads as reassurance under a dirty call.** *Low.*
Evidence: Huntington Pier: "Runoff: dirty water…" then "Water outlook: Typical for this break."
Fix: "Outlook: nothing beyond the 72-hour rule." *Copy.*

**W-4. Negated "all-clear" and "clean" in outlet copy.** *Low.*
Evidence: "That is not an all-clear", "before you call it clean", "a floor, not an all-clear". These honor the intent, but a literal reading of the brief's rule bans the words.
Kevin's call: keep (I would; the negation is the point) or reword. *Copy.*

### 5. Flow field and wave-size wash

**F-1. No size key on the map.** *Medium.*
Evidence: the map legend says "Swell: dash, color = size" with one solid swatch. The only key is the lever scale (L-1), and it hides whenever the sheet is open (`body.sheet-open #scrub { opacity: 0 }`). All four wash modes and Wave fronts show the same legend.
Fix: put a 5-step mini ramp (the same SW_STOPS swatches, with 1½/3/4½/6½ ticks) in the legend's swell row. *Markup.*

**F-2. The light-theme ramp loses lightness order across the whole surfable range.** *Medium.*
Evidence: SW_STOPS composited at the Bands alpha (.9 x .55) over the positron water `rgb(194,200,202)` gives L* 72.2, 71.5, 72.9, 77.1, 85.1 for bands under 1½, 1½ to 3, 3 to 4½, 4½ to 6½, and 6½+. The first three are within 1.4 L* and non-monotonic. Streak colors in light: L* 68.0, 65.3, 64.6, 65.9 for 0 to 3 ft (dipping). Dark is clean: 17.5, 23.5, 31.3, 41.1, 53.6.
Why it matters: in light, 1 ft and 4 ft water read the same in grayscale, and to low-vision users, apart from a saturation shift.
Fix: a light-theme ramp that darkens with size (pale to deep navy) and stays monotonic in L*. Keep the dark ramp. *Data/encoding (a per-theme stop table).*

**F-3. Contours and bands imply more spatial detail than the 9 x 6 grid has.** *Medium.*
Evidence: the field is bilinear over 54 Open-Meteo points (0.16° x 0.14°, about 15 km cells) painted into a 120 x 76 canvas and stretched. Contours draws long straight and stair-stepped band edges (a horizontal contour near lat 33.2 in both themes) that read as real fronts or as roads, and Bands shows visible pixel steps at the coast.
Fix: smooth the band field before thresholding at a coarser scale (or render Smooth by default), and add "model, ~15 km grid" to the legend row. Consider retiring Contours. *Data/encoding.*

**F-4. The wash stops short of the beach.** *Low.*
Evidence: from Newport to Laguna a 1 to 3 km strip of water inside the crude `COAST` polyline gets no wash. In light it shows as the gray positron water, so it reads as "flat or no data" exactly where people surf.
Fix: tighten `COAST` points along the Newport to Laguna stretch, or extend the wash to the basemap water mask. *Data/encoding.*

What works and should stay: one ramp shared by wash, streaks, dots, and fronts. The lever swatches match the wash band colors (measured within 8 RGB and 0.05 alpha). The dark-theme ramp is monotonic. Swell and wind are visually distinct (solid blue dashes against white streaks). The legend row swaps correctly for Wave fronts. The zoom fade. Reduced-motion static frames.

### 6. Map pins

**P-1. Verdict dots are hue-only, and red and green collapse for deuteranopes.** *High.*
Evidence: dot colors are the tokens: dark green `#30d158`, orange `#ff9230`, red `#ff4245`; light `#34c759`, `#ff8d28`, `#ff383c`. ΔE76 after Machado deuteranopia simulation: good/bad **11** (dark) and 15 (light). Protanopia good/ok 12. Lightness alone: L* 74, 71, 58. The pin has no shape, glyph, or label, and its aria-label is the only other channel.
Why it matters: about 1 in 12 men can't tell a "Good to go" pin from a "Skip it" pin at a glance.
Fix: give the verdict a second channel. A glyph in the dot (✓ / – / ✕ at 9 px on the 15 px dot), or shape (circle / rounded square / diamond), or a ring weight. Then move good and bad apart in lightness. *CSS (glyph via `::after` content keyed on class).*

**P-2. Pin hit boxes overlap at low zoom, and library pins are 30 pt.** *Low.*
Evidence: at z 8.4 the Blackies and "Newport, low 30s" 44 x 44 boxes sit 8 x 6 px apart (nearly fully overlapping) and Huntington is 36 px away. At z 10.2 the Newport pair still overlaps by 9 px. `.lpin` is 30 x 30. At z-low its dot is 7 px at .55 opacity.
Fix: collision-aware placement or a cluster at z below 9.5, and `.lpin` to 44. *CSS (size), data (clustering).*

What works and should stay: 44 x 44 core-pin buttons with a 15 px dot. The gold favorite ring. The dim state (11 px at .72) for unsaved, unrecommended core spots. Pale library dots that read as a coastline of breaks. Pins following the lever hour.

### 7. Home strip and check-in card

**H-1. The water reason is cut off by the ellipsis.** *High.*
Evidence: with two or more favorites, each chip is 150 px. Line 2 "Skip it · 2.3 ft · dirty water" has scrollWidth 336 against the visible width and renders "Skip it · 2.3 ft · …" (both themes, both favorite chips). The cap reason, which CLAUDE.md says must lead, is exactly the clipped part.
Fix: put the water word first when capped ("Dirty water · Skip it"), drop the size from line 2 when space runs short, or allow two lines. *Markup.*

**H-2. Live values leak into the forecast view.** *High.*
Evidence: lever at Sat Dec 5, 7 AM. The best chip still read "Blackies / Newport Pier · 2.3 ft" (live; `updateChip` always uses `d.swellFt`, surf.js:1762). The strip read "4.2 ft" (forecast) and the lever "2.9 ft". On the forecast card the MOP line still showed the current "4.2 ft · 7 s" with no time, under "Source Offshore model (forecast)".
Why it matters: three sizes for "Saturday 7 AM", one of which is really "now", all at the same visual weight.
Fix: the best chip follows `selIdx` (or hides while scrubbing). The MOP line hides on forecast hours or is labeled "now". *Data/encoding.*

**H-3. Strip line 2 contrast in light.** *Medium* (part of X-5).
Evidence: `.hs-l2` 13 pt/400 `--text-2` on light glass over the wash: 4.11 worst and 4.26 typical (ocean backdrop, re-measured with the glyph boxes clipped to the visible chip). Dark is 4.34 worst (coast).
Fix: `--text` at .75 opacity, or a denser light glass behind the chips. *CSS-only.*

**H-4. Check-in card and dock hit targets.** *Medium* (in X-6).
Evidence: "Log it", "Somewhere else", and "Didn't surf" are 36 tall. In dark, "Log it" is white on `#0091ff` at 3.23:1 (13 pt/550).

**H-5. The dock stack takes half the screen.** *Low.*
Evidence: home strip, check-in card, and lever cover y 425 to 830 of 844 with the check-in card up (48%), and 513 to 830 (38%) without it.
Fix: fold the check-in card into the strip as a chip, or collapse the lever's data row until it's tapped. *Markup.*

What works and should stay: the strip answers with no tap, the verdict word carries the dot's meaning, "★" marks favorites, "Tap to load" fills in for library favorites, and line 1 contrast is 8.5 or better (dark) and 12.3 or better (light).

### 8. Logbook and tally

**B-1. The tally grades a face-height call against offshore Hs on mismatched bands.** *Medium.*
Evidence: the check-in bands are under 1, 1 to 3, 3 to 4, 4 to 6, and 6+ ft, labeled in body terms ("Knee to waist"). The swell scale uses 1½, 3, 4½, 6½. `ciTally` scores the user's band against MOP Hs or buoy WVHT (surf.js:1929). The seeded six sessions produced "So far, 1 of your 6 size calls landed in the same band as the instruments."
Why it matters: the sentence implies the surfer misjudges, when it's partly a units gap (face height against significant wave height) and a band-edge gap.
Fix: one set of band edges everywhere (pick the scale's or the check-in's), and reword to "matched the instruments' band" with a one-line note that instruments read significant height, not faces. Or hold the tally until it's calibrated. *Data/encoding (private surface; no archive impact unless bands change in stored records: version them).*

What works and should stay: the logbook is private and on-device, phrased "Buoy read 2.4 ft at 11 s at check-in. Nearshore model 1.9 ft.", with body text 13 pt at 17:1 and instruments 12 pt at 7.6 (dark) or 5.8 (light). The check-in size buttons carry both a body label and feet. Contrast passes in light. The receipt copy is good.

---

## Cross-surface data-encoding findings

**X-1. Four size numbers, no shared meaning.** *(C-1, L-2, H-2.)* On one screen today: the card and strip at 2.3 ft (buoy swell), the lever at 3.0 ft (grid swell, map center), the MOP at 3.3 to 5.3 ft (nearshore model), and an unseen 5.9 ft (buoy total) driving the verdict. Pick one primary quantity (total height at the break, which is what the score uses) for every headline (card, strip, best chip, All spots, lever marker, check-in "We said"), and show the others only as labeled secondaries.

**X-2. One verdict, three color sets.** "Pick your window" is yellow on the card pill (`--apple-accents-yellow`), orange on pins and All-spots dots (`--apple-accents-orange`), and hard-coded amber `#ffb340` on the timeline and strip dots. Good and bad are also hard-coded (`#3ddc68`, `#e5534b`) on the timeline and strip but tokens on pins. Define three verdict tokens per theme (fill, text-on-tint, mark) and use them everywhere. *CSS-only.*

**X-3. Hue-only verdict marks** (P-1). Pins and strip dots: deuteranopia ΔE 11 to 16 between good and bad. The timeline gets away with it because of bar height, and the pill and chips because of the word.

**X-4. Text under 11 pt** (both themes): timeline hour labels 9.5 pt, dial N 7 pt, card section heads "Water" and "Quick check" 10.5 pt. *CSS-only.*

**X-5. Small-text contrast under 4.5**:
- Verdict pill (C-3).
- Dark accent fills (white on `#0091ff`, 3.23): check-in "Log it", the selected rating, "Save check-in", the selected wash mode.
- Legend descriptors ("dash, color = size") at opacity .55: 3.53 worst (light), 4.61 (dark).
- `#sc-sub` 4.33 (light).
- `.hs-l2` 4.11 (light).
- OC Health link 3.70 (light).
- Non-text: the light star (1.63), the dial ring (1.31 to 1.73), timeline bars (T-2), light dial arrows (1.6 to 2.3).

**X-6. Hit targets under 44**:
- Day ticks 28 to 38 x 25; time bubble 40 x 19; range track 328 x 5.
- Timeline cells 19 x 3 to 6; star 36 x 36; inline links 15 to 16 tall.
- Best chip 34 tall; check-in card buttons 36; library pins 30.
- Check-in form buttons, "Back", logbook "Close", "View logbook", and `ci-open`, all 40 tall.
- Wash-mode segments 35 tall; layer toggles 41 tall.
- Header buttons 40 x 40 (outside scope, noted).

**X-7. Precision** (C-6): 0.1 ft display of 0.1 m sources.

**X-8. No text-size control exists.** *Low.* The brief mentions text size in the settings drawer, but there is none. Type is set in rem/px from a 16 px root, so iOS Dynamic Type doesn't reach it. Out of scope beyond noting it. If wanted: `font: -apple-system-body` on `html` lets the rem tree follow Dynamic Type.

---

## Do not change

- Source labels on every card, and "(forecast)" on forecast hours.
- Exact verdict strings ("Good to go", "Pick your window", "Skip it"). No "beginner" anywhere in `docs/` (grep clean).
- The water reason leading the why list under a cap. The outlet Water block order and its "floor, not an all-clear" framing.
- One size ramp (SW_STOPS) shared by wash, streaks, dots, fronts, and lever swatches. The dark-theme ramp's lightness order.
- Swell (solid blue dash) against wind (white streak) as unlike marks. Zoom fade. Reduced-motion single frame.
- Timeline: bar height equals score, the best window by opacity rather than hue, night by real sun times, tap-to-hour behavior (once the targets are big enough), the `sel` dot.
- Tide gauge design and copy.
- The time bubble (19:1 both themes) and the day ticks jumping to 7 AM.
- 44 x 44 core pin buttons with a 15 px dot, the gold favorite ring, and the dim state.
- Home strip concept (an answer with no tap, favorites first, best spot otherwise) and its line 1 type.
- Logbook privacy and phrasing, with instruments shown as readings at check-in time.
- Check-in form: 13 pt type, body-term plus feet labels, light-theme contrast.
- Card body contrast (6.6 dark, 5.2 light, primary values 13.9 and 15.8) and the 26 pt headline weight. Only what it shows changes (C-1).

---

## Appendix: measured text elements (card, lever, day timeline, plus the dock surfaces)

Sizes are computed CSS px (= iOS pt). Opacity is the product of ancestor opacities. Glass rows: "worst" is the 5th-percentile ratio over three frames on each of four backdrops, labeled with the backdrop where it was worst; "typ" is the median on the coast backdrop. Matte rows: exact compositing of computed colors. Bold marks values under the floor. Verdict pill colors not on screen today: GOOD TO GO 5.40 dark / 1.65 light, PICK YOUR WINDOW 7.01 / 1.25 (computed).

### Lever (glass; contrast sampled from the rendered pixels, worst = 5th percentile across ocean / land / coast backdrops)

| Element | Sample text | Size (px = pt) | Weight | Opacity | Contrast dark | Contrast light |
|---|---|---|---|---|---|---|
| `#sc-title` | Surf right now | 16.5 | 600 | 1 | 9.53 worst (ocean) / 15.74 typ | 12.89 worst (coast) / 14.50 typ |
| `#sc-sub` | Live buoys + offshore model | 12 | 400 | 0.62 | 4.60 worst (ocean) / 6.48 typ | **4.33** worst (coast) / 4.55 typ |
| `#sc-now` | Now | 12.5 | 600 | 1 | 7.62 worst (ocean) / 14.20 typ | 13.46 worst (ocean) / 16.40 typ |
| `#sc-label` | Now | 11 | 600 | 1 | 19.17 | 19.17 |
| `button.lv-tick` | Fri … +5d (seven ticks) | 11 | 500 | 0.8 | 6.54 worst (coast) / 7.94 typ | 7.00 worst (coast) / 7.57 typ |
| `.lv-h span` | Tide · Newport | 11 | 600 | 0.85 | 7.27 worst (ocean) / 8.75 typ | 8.62 worst (coast) / 8.74 typ |
| `#td-text` | 0.7 ft, rising · High 3.6 ft at 6:54 PM | 12 | 400 | 0.85 | 7.29 worst (ocean) / 8.75 typ | 8.61 worst (coast) / 8.73 typ |
| `.lv-h span` | Swell size | 11 | 600 | 0.85 | 6.97 worst (coast) / 7.27 typ | 8.79 worst (coast) / 8.92 typ |
| `#sw-text` | 3.0 ft | 11.5 | 500 | 0.85 | 7.37 worst (ocean) / 11.17 typ | 8.90 worst (ocean) / 9.46 typ |
| `.lv-slabels span` | under 1½ … 6½+ ft (five labels) | 11 | 500 | 0.8 | 6.16 worst (coast) / 6.65 typ | 7.51 worst (coast) / 7.68 typ |

### Home strip, check-in card, map legend, best chip (glass, sampled)

| Element | Sample text | Size (px = pt) | Weight | Opacity | Contrast dark | Contrast light |
|---|---|---|---|---|---|---|
| `div.lg-row` | Swell / Wind | 12 | 500 | 1 | 10.28 worst (ocean) / 17.77 typ | 12.62 worst (ocean) / 16.39 typ |
| `.lg-row em` | dash, color = size | 12 | 500 | 0.55 | 4.45 worst (ocean) / 6.08 typ | **3.53** worst (ocean) / 3.83 typ |
| `#bestchip` | Newport, low 30s · 2.3 ft | 13 | 500 | 1 | 17.79 typ (the 3.70 p5 is the 4.2 s crossfade caught mid-fade) | 13.32 worst (ocean) / 15.98 typ |
| `span.cic-q` | Log today at Huntington Pier? | 14 | 600 | 1 | 8.58 worst / 17.74 typ | 12.34 worst (ocean) / 16.09 typ |
| `button.cic-b.go` | Log it | 13 | 550 | 1 | **3.23** | 5.81 |
| `button.cic-b` | Somewhere else / Didn't surf | 13 | 550 | 1 | 8.04 worst / 17.62 typ | 12.45 worst (ocean) / 16.23 typ |
| `span.hs-l1` | ★ Huntington Pier | 15 | 600 | 1 | 8.57 worst / 17.74 typ | 12.25 worst (ocean) / 15.80 typ |
| `span.hs-l2` | Skip it · 2.3 ft · dirty water (truncated) | 13 | 400 | 1 | **4.34** worst (coast) / 7.80 typ | **4.11** worst (ocean) / 5.31 typ |

### Spot sheet and card (matte; contrast from composited computed colors)

| Element | Sample text | Size (px = pt) | Weight | Opacity | Contrast dark | Contrast light |
|---|---|---|---|---|---|---|
| `button.sheet-x` | × | 17 | 400 | 1 | 17.01 | 17.58 |
| `.glance-card .g-k` | Quick check / NWS · Orange County coast | **10.5** | 650 | 1 | 6.59 | 5.20 |
| `.glance-card .g-v` | Best now: San Clemente Pier, 1.6 ft @ 13s · Skip it | 15.5 | 700 | 1 | 13.94 | 15.76 |
| `.glance-card .g-s` | Nearest: Huntington Pier, 0.0 mi away… | 12 | 400 | 1 | 6.59 | 5.20 |
| `#nws .g-v` | Rip current risk Moderate · Surf 2 to 4 feet… | 13.5 | 700 | 1 | 13.94 | 15.76 |
| `span.name` | Huntington Pier | 14.5 | 700 | 1 | 13.94 | 15.76 |
| `button.star.on` | ★ (non-text, 3:1 floor) | 17 | 400 | 1 | 7.67 | **1.63** |
| `span.verdict.bad` | SKIP IT | 11 | 750 | 1 | **3.56** | **2.58** |
| `div.big` | 2.3 ft | 26 | 700 | 1 | 13.94 | 15.76 |
| `div.big small` | swell @ 11s W | 13 | 550 | 1 | 6.59 | 5.20 |
| `svg.dial text.dial-n` | N | **7** | 700 | 1 | 6.59 | 5.20 |
| `.grid span` | Wind / Next tide (Newport) / Source / From you | 12 | 400 | 1 | 6.59 | 5.20 |
| `.grid b` | 16 mph NW (onshore) / Buoy 46222 (NDBC), 17 mi away | 12 | 600 | 1 | 13.94 | 15.76 |
| `div.src-line` | Nearshore model (CDIP MOP OC515): 4.2 ft · 7 s at 10 m depth | 13 | 400 (value 700) | 1 | 6.59 | 5.20 |
| `div.why` | Water: dirty from rain. Swell over 4.5 ft offshore… | 11.5 | 400 | 1 | 6.59 | 5.20 |
| `div.w-k` | Water | **10.5** | 650 | 1 | 6.59 | 5.20 |
| `div.w-line` | Runoff: dirty water, clears around Sat 2 PM… | 12 | 400 | 1 | 6.59 | 5.20 |
| `div.w-line a` | Check OC Health beach status | 12 | 400 | 1 | 6.78 | **3.70** |
| `div.w-line.outlook` | Water outlook: Typical for this break. | 12 | 400 | 1 | 6.59 | 5.20 |
| `button.ci-open` | Surfing here? Check in when you get out | 13 | 600 | 1 | 13.94 | 15.76 |
| `div.all-k` | All spots | 11 | 400 | 1 | 7.62 | 5.80 |
| `span.a-name` | San Clemente Pier | 13.5 | 500 | 1 | 17.01 | 17.58 |
| `span.a-v` | 1.6 ft · 20 | 12.5 | 500 | 1 | 7.62 | 5.80 |

### Day timeline

| Element | Sample text | Size (px = pt) | Weight | Opacity | Contrast dark | Contrast light |
|---|---|---|---|---|---|---|
| `.dl-head span` | Today, hour by hour | 11 | 400 | 1 | 6.59 | 5.20 |
| `span.dl-best` | Least bad window 12 PM to 3 PM · tide rising | 11 | 650 | 1 | 13.94 | 15.76 |
| `.dl-hours span` | 5 AM, 8 AM, 11 AM, 2 PM, 5 PM, 8 PM | **9.5** | 400 | 1 | 6.59 | 5.20 |
| `.dl-c` bars (non-text, vs card) | good / ok / bad at win (1.0), rest (.35), night (.16) | n/a | n/a | n/a | 7.72/2.16/1.40 · 7.81/2.21/1.42 · 3.76/1.53/1.19 | **1.62/1.21/1.09 · 1.60/1.19/1.08 · 3.32/1.52/1.21** |

### Check-in form and logbook (matte)

| Element | Size | Weight | Contrast dark | Contrast light |
|---|---|---|---|---|
| `.ci-h` Quick session check / Your logbook | 17 | 700 | 17.01 | 17.58 |
| `.ci-call` We said: Skip it, 2.3 ft. | 14 | 400 | 7.62 | 5.80 |
| `.ci-q` How was it? | 13 | 650 | 17.01 | 17.58 |
| `.ci-b` (unselected) | 13 | 550 | 17.01 | 17.58 |
| `.ci-b.on` / `.ci-save` (white on accent) | 13 / 15 | 550 / 650 | **3.23** | 5.81 |
| `.ci-b small` feet line | 11 | 400 | 9.99 | 7.75 |
| `.lb-tally` | 14 | 400 | 17.01 | 17.58 |
| `.lb-what` | 13 | 400 | 17.01 | 17.58 |
| `.lb-inst` | 12 | 400 | 7.62 | 5.80 |
