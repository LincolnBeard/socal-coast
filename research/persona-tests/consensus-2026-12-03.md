# Persona panel consensus, 2026-12-03

Reports: [milo](milo-2026-12-03.md), [dana](dana-2026-12-03.md), [marcus](marcus-2026-12-03.md), [ray](ray-2026-12-03.md). Task numbers below (T1–T5) refer to each persona's own task list.

**Method notes.** Live site, 390x844, headless Chrome 158 driven over DevTools protocol with touch emulation (the Chrome extension wasn't connected). Storage, service worker and caches were cleared between personas. Live clock was Thursday Dec 3, roughly 3:30–5:00 PM PT, two days after a storm (2.89 in at Alamitos Yard, 3.15 in at Silverado Canyon). Three caveats:
- **Lever drag imprecision** (Milo T1, Dana T3) may be partly an artifact of synthetic touch. **Tapping a day label** landing 2–3 h early is not: tapping "Sat" gave Fri 10 PM (value 46 vs tick 48), and tapping "Fri" gave "Today 9 PM" (21 vs 24).
- Synthetic touch/wheel would not scroll `#sheet`. The sheet does scroll programmatically and hit-testing is correct, so I scrolled it by script and this is **not** reported as a defect.
- No persona tapped Better/Right/Worse, so no records were posted to `/api/feedback`.

## Found by all four, or three of four

**Universal defects**

1. **The water call doesn't feed the verdict.** (4/4) Badges say Good to go / Pick your window on cards whose Water block says dirty.
   - Milo T3: "the best window is in the dirty water?"
   - Dana T3: Cliffs Sat 6 AM "Good to go" over "dirty water, clears around Sat 3 PM"; T2, Salt Creek Pick your window over "Treat the clock as a floor."
   - Marcus T2/T5: San Onofre Sat Good to go over dirty-until-Sun; "it hides it under a green badge."
   - Ray T2: "Good to go into dirty water?"
2. **Best windows land in darkness, or after they've passed.** (4/4)
   - Milo T3: "5 AM in December is pitch black."
   - Dana T1/T3/T5: Fri 6–9 PM; Sat 5–8 AM; "best window today 9 AM to 12 PM" shown at 3:40 PM.
   - Marcus T1/T3: 5–8 AM "starts in the dark."
   - Ray T3: "Best window 6 PM to 9 PM… That's dark."
3. **Cold open shows an inland map: no verdict, and often not your spot.** (4/4)
   - Milo T1: "Why is half my screen Anaheim."
   - Dana T1: "no rating anywhere until I tap a pin."
   - Marcus T1: "Where's San Onofre? It's not on the screen."
   - Ray T1: "No Doheny. No Dana Point." This blocked his whole test. Measured: the Doheny and San Onofre pins sit at x≈486–561, off the 390 px screen.
4. **Favorites don't come back.** (4/4)
   - Milo T4: "It's not a favorite if I have to search for it."
   - Dana T4: "the favorite does almost nothing."
   - Marcus T4: "The star did nothing I could use."
   - Ray T4: read the star as a rating and couldn't reach his beach to save it at all.
   - Measured: on reload, nothing anywhere lists favorites; the only trace is a gold ring on a pin, and San Onofre's pin is off-screen.
5. **The lever lands on the wrong time.** (4/4; drag part caveated above)
   - Milo T1: "kept sitting at 2–3 AM."
   - Dana T3: "kept landing two or three hours off."
   - Marcus T1: "I tapped Saturday and it gave me Friday night."
   - Ray T1: "I pressed tomorrow and got tonight."
6. **Signals contradict each other in one view.** (3/4)
   - Milo T1: "2.3 ft @ 11s" vs "3.8 ft @ 7s" in the same sheet; map dots and pill don't change with the lever.
   - Dana T1: header "Best then: Blackies… Skip it" above Cliffs "Pick your window"; T5: "2.3 ft… Swell over 3 ft and building."
   - Ray T1: "the dot was red and the card was green." Measured: markers at forecast 9 PM carried class `bad`, score 20, while the list showed 100 and the sheet said Good to go.
7. **Dense pin clusters open the wrong spot.** (3/4, plus a Dana variant)
   - Milo T1: tapped Newport, got 36th Street.
   - Marcus T1: tapped San Onofre, got Lower Trestles. Measured: 8 pins within 41 px.
   - Ray T1: tapped the big dot, got 15th Street.
   - Dana T1 variant: a missed pin opened an "Add this spot" form on open ocean.
8. **The sheet header isn't about your spot, or is stale.** (3/4)
   - Milo T1: "Best now: Blackies" persisted while viewing Friday.
   - Marcus T1: "Not my beach, every time."
   - Dana T5: "Best window today: San Clemente Pier, 1 PM to 4 PM" shown at 3:40 PM.
9. **Search is a world geocoder.** (3/4)
   - Milo T4: "Why is my surf app searching Iran."
   - Dana T4: Colorado, Illinois and Ohio results.
   - Marcus T1: Colombia, Mexico and Venezuela results.
   - Ray never reached search: unlabeled icon, see 16.
10. **Hour bars carry no detail and do nothing on tap.** (3/4)
    - Milo (mid list): "Hour bars don't tell you anything when you tap them."
    - Dana T3: "I tapped the 7 AM bar: nothing happened." Scores live only in `title` tooltips.
    - Ray T3: "I tapped one. Nothing happened."
11. **"Check OC Health beach status" is unlinked text.** (3/4)
    - Milo T2: "It's not a link. I tapped it. Nothing."
    - Dana T2: "an instruction with no way to act on it."
    - Ray T2: "How? Where? It's not a button."
12. **"Rain at Alamitos Yard" is a gauge name nobody can place.** (3/4)
    - Milo T2: "Sounds like Long Beach."
    - Dana T2: "doesn't tell me how close it is."
    - Ray T2: "Where is Alamitos Yard?"

**Universal wins**

- **Free, no account, no paywall.** (4/4) Milo (slaps list), Dana ("Where it beats" #4), Marcus (usable list), Ray ("didn't ask me for an account").
- **The outlet water language is trusted.** (3/4)
  - Dana T2: "would have kept me out in winter 2024."
  - Ray T2: "'dirty water'… I understood that."
  - Marcus T5: "the app wins that argument easily" *if* it drove the badge.
- **The badge plus colored hour bars is a one-glance answer.** (3/4) Milo T1: "The red bars do the work." Marcus: "the one-glance answer I came for." Ray: "if they were for the right beach and the right morning."
- **Starring is one tap.** (3/4) Milo, Dana, Marcus T4.

## Found by two

- **"No county posting for this beach right now" reads as an all-clear.** Dana T2 ("reads like a mild all-clear before the warning") and Marcus T2 ("no warnings, we're fine"). This hits both the data reader and the skimmer, so it isn't segment-specific. It's a wording defect at the top of the most important block.
- **The outlet water paragraph is too long to land.** Marcus T2 ("buried in the third sentence of a paragraph") and Ray T2 (understood only "dirty water… Saturday"). Segment: low-attention and low-literacy-in-jargon readers.
- **"Was it? Better / Right / Worse" makes no sense on a forecast.** Milo (mid list: "It hasn't happened yet") and Ray (stuck #11: "was *what*?"). Segment: the extremes of tech fluency both hit it.

## Found by one

- **Dana: the explanation line is boilerplate that contradicts the number.** "Swell over 3 ft and building" appeared on 2.3, 2.4, 2.6, 2.7 and 2.9 ft cards (also seen in Marcus's San Onofre scan). Credibility defect.
- **Dana: NWS "Water 70 to 72 degrees" in December** is implausible for OC; possibly a surf zone forecast parse error. Credibility.
- **Dana: no breaking-surf height, swell components, cams, or per-hour wind and tide.** Depth.
- **Dana: buoy distance is unstated** (46222 San Pedro presented as Huntington Pier). Credibility.
- **Dana: the "1 to 3 ft sweet spot" defines Good to go too narrowly for her.** Depth/credibility for the avid segment.
- **Ray: small type.** Measured: first-screen text is almost all 11–12 px; the largest is "Surf right now" at 16.5 px. Legibility.
- **Ray: unlabeled top icons** (🔍 ◐ ☰). He never pressed them, so search was unreachable for him. Legibility.
- **Ray: auto-moving elements** (rotating pill, animated wind streaks) read as "I broke it." Legibility.
- **Ray: unexplained vocabulary.** "swell," "buoys," "offshore model," "runoff," "sweet spot," "@ 8s W." Legibility.
- **Marcus: tide shown as a number with no consequence** ("Is a 5.9 ft high tide good or bad at San O?"). Legibility.
- **Marcus: no "when to leave."** The window is given; travel isn't. Depth (minor).
- **Milo: every list row read "2.3 ft · 70" under "ALL SPOTS · FRI, DEC 4 2 AM"**, identical to live values; the score on the dots also went 70 → 55 between visits. Credibility. (Ray's later list did show forecast values, so this may be a refresh-timing bug rather than wiring.)
- **Milo: swell-size legend labels collide** ("under 1½1½-33-4½…") once the tide text loads. Legibility.
- **Marcus T5: couldn't run as written.** San Onofre never showed Skip it at any sampled hour, Thursday through Tuesday. Recorded as a result.

## Productive disagreements

- **Density: Dana vs Marcus and Ray.** Dana wants an hourly table, swell components and cams (T3); Marcus and Ray want one sentence. Side with Marcus and Ray on what's visible first, and give Dana the table behind a tap on the hour bars. The core promise is the one-line call, and Dana already said she'd keep Surfline for depth.
- **The map as home: Milo vs Ray and Marcus.** Milo enjoys scrubbing the flow map ("feels like scrubbing a video"); Ray thinks the moving lines mean he broke something, and Marcus "never used it for anything." Side with Ray and Marcus: the map is a second screen, not the front door. Milo's scrubbing survives fine one tap in.
- **The water warning's length: Dana vs Marcus.** Dana prizes the full outlet paragraph ("exactly the sentence I needed"); Marcus won't read it. Keep every word Dana praised, but lead with one consequence line and let it set the badge. Honesty that changes the decision serves both of them.
- **Who Good to go is for: Dana vs Marcus and Ray.** The 1–3 ft sweet spot reads as under-tuned to Dana but suits the two longboarders. Side with the median (CLAUDE.md: scoring thresholds aren't retuned casually). If anything, say on screen what the call assumes, without the word "beginner".
- **Speed vs show-your-work: Milo vs Dana.** Not actually in conflict. The "why" line ("choppy and weak") satisfied Milo and partly satisfied Dana; it only failed her where it contradicted the number (#16 below). Fix the line, don't remove it.

## Ranked fix list

| # | What's broken | Evidence | Smallest change | Type |
|---|---|---|---|---|
| 1 | Verdict ignores the water call; Good to go over "dirty water" | All 4: Milo T3, Dana T2/T3, Marcus T2/T5, Ray T2 | While runoff state is dirty (or an outlet's county status is posted), cap the badge at Skip it for those hours and show "Water: dirty from rain" as the reason line. **Must be mirrored in coast.py** per the parity rule. | credibility |
| 2 | Best windows in darkness, or already past | All 4: Milo T3, Dana T1/T3/T5, Marcus T1/T3, Ray T3 | Restrict best-window search to civil daylight and to hours ≥ now; dim night hours on the bars. | credibility |
| 3 | Cold open is an inland map; no verdict; spot off-screen | All 4: T1 each (blocked Ray outright) | Frame the initial map to the coastline, Seal Beach to Trestles, and show a favorite's (or the best spot's) one-line verdict without a tap. | legibility / speed |
| 4 | Favorites never resurface | All 4: T4 each | On load, list favorites (name + badge + water line) in the empty search state or above the lever; pan to the favorite. | speed |
| 5 | Day-label taps land 2–3 h early; drag is hard to aim | All 4: Milo T1, Dana T3, Marcus T1, Ray T1 | Make the day labels buttons that jump to that day at a fixed morning hour (e.g. 6 AM); correct the tick offset for thumb width. | legibility |
| 6 | Contradictory numbers and colors in one view (map dot vs card, header "best" Skip it vs spot PYW, 2.3 @ 11s vs 3.8 @ 7s) | 3: Milo T1, Dana T1/T5, Ray T1 | Drive marker color and the header pick from the same forecast-hour score as the sheet; label the header's buoy figure "buoy now". | credibility |
| 7 | Pin clusters open the wrong spot | 3 + variant: Milo T1, Marcus T1, Ray T1, Dana T1 | On a tap that hits several pins, show a small chooser list (or zoom in) instead of opening the top pin. | legibility |
| 8 | Sheet header is about another spot, or stale | 3: Milo T1, Marcus T1, Dana T5 | When opened from a spot, lead with that spot; move the coast-wide "Best now" below it, or drop past windows. | speed |
| 9 | Search returns Tehran, Colorado, Ohio | 3: Milo T4, Dana T4, Marcus T1 | Bound geocoder results to SoCal (viewbox/countrycodes) and show named spots first, alone, when they match. | credibility |
| 10 | Hour bars inert; no per-hour detail | 3: Milo, Dana T3, Ray T3 | Tapping a bar shows that hour's height/period/wind/tide in one line (and moves the lever there). | depth |
| 11 | "Check OC Health beach status" unlinked | 3: Milo T2, Dana T2, Ray T2 | Link it to ocbeachinfo.com, as the outlet block already does. | legibility |
| 12 | "Alamitos Yard" means nothing to anyone | 3: Milo T2, Dana T2, Ray T2 | Append the gauge's distance from the spot, e.g. "Alamitos Yard (8 mi N)". | credibility |
| 13 | "No county posting" reads as an all-clear | 2: Dana T2, Marcus T2 | Reword: "County hasn't posted for this beach. That's not an all-clear." | credibility |
| 14 | Outlet water paragraph too long to land | 2: Marcus T2, Ray T2 | Bold a leading line: "Stay out until at least Sun 2 PM." Keep the paragraph below it. | legibility |
| 15 | "Was it?" shown on future hours | 2: Milo, Ray | Show feedback only when the lever is at or near now. | legibility |
| 16 | "Swell over 3 ft and building" on sub-3 ft cards | 1: Dana T5 (also seen in Marcus's scan) | Derive that sentence from the displayed number, or remove it. | credibility |
| 17 | NWS water temp 70–72 °F in December | 1: Dana T5 | Check the surf zone forecast parser against the raw NWS text. | credibility |
| 18 | Small type on the first screen (11–12 px) | 1: Ray | Raise the lever labels, tide and legend to ≥ 15 px at phone width. | legibility |
| 19 | Unlabeled top icons | 1: Ray | Put a word under the search icon ("Find a beach"). | legibility |
| 20 | Auto-rotating pill and moving streaks read as "broken" | 1: Ray | Stop the pill rotating, or rotate only after a user interaction; honor reduced motion. | legibility |
| 21 | Unexplained jargon (swell, buoys, runoff, @ 8s W) | 1: Ray | One-line plain gloss on first use in the sheet ("swell = the waves coming in"). | legibility |
| 22 | Buoy distance unstated | 1: Dana T5 | "Buoy 46222 (San Pedro, ~20 mi)". | credibility |
| 23 | List and score values look static or jumpy (all "70", 70 → 55) | 1: Milo T3/T4 | Re-render ALL SPOTS when the lever moves while the sheet is open; verify the score source. | credibility |
| 24 | Tide number without meaning | 1: Marcus T3 | Add a consequence word per spot ("high tide: slower here"). | legibility |
| 25 | Legend labels collide | 1: Milo | Fix legend spacing once the tide text loads. | legibility |
| 26 | No breaking height, swell components or cams | 1: Dana T1/T3 | Out of scope for small fixes; note as the depth gap vs Surfline. | depth |
| 27 | No "leave by" time | 1: Marcus T1 | Optional: "be there by" equal to window start. | depth |

## What not to change

- **No account, no login, no paywall, nothing asked for.** All 4.
- **The outlet water copy itself**, especially "Treat the clock as a floor, not an all-clear" and the named creek. Dana, Ray, Marcus. Fix 1 and 14 change where it sits, not what it says.
- **The badge + colored hour bars as the one-glance answer.** Milo, Marcus, Ray.
- **Plain-language reasons on verdicts** ("choppy and weak", "onshore will rough it up"). Milo T5, Dana T5, with fix 16 applied.
- **One-tap star.** Milo, Dana, Marcus.
- **Per-card source labels** ("Buoy 46222 (NDBC)" / "Offshore model (forecast)"). Only Dana praised these, but nobody objected, and they're the provenance Dana's trust rests on.

## Panel verdict

Kevin, the core promise isn't true yet. The honest part exists (the outlet water call is the best thing in the app, and three of four personas trusted it), but the fast go/no-go a normal person reads ignores it, and recommends windows in the dark. It's most true for Milo, who found the badge and red bars in about 20 seconds and needs nothing else. It's most false for Ray, who never found his beach, and for Marcus, who did find his and got a green "Good to go" on water the same card calls dirty.
