# External notes: wave shape visuals, data stack, and surfer UX (2026-12-06)

**Status: EXTERNAL DRAFT, NOT ADOPTED.** These notes were written by an outside AI and pasted by Kevin on 2026-12-06 for review. They are filed as input to scoped briefs only, the same standing as research/UPGRADE_ARCHITECTURE.md. Nothing in this document is a build order. The audit disposition below was delivered to Kevin on 2026-12-06 and agreed by him the same day.

## Audit disposition (2026-12-06, agreed)

- Textbook shoaling diagram: skip. Agrees with the standing decision; the 0.02 slope is an uncalibrated uniform prior and a cross-section would invent surveyed bathymetry.
- Peel and steepness glyphs, "ship now": the reads already shipped that morning as text in the spot sheet's Model read line (merge 8592073, surf.js v96): swell angle bands off the shore normal plus the steepness tendency. One keep from this section: a tiny arrow-vs-shore-normal glyph next to the Model read, scoped as a frontend-only brief (research/ARROW_GLYPH_BRIEF.md). The steepness tendency stays text.
- 2D spectral swell rose, "build next": mis-scoped as cheap. MOP spectra exist only in the offline engine and the verification archive; /api/mop serves bulk parameters only. The rose needs a new server path (Lockdown approval) and fights the same document's 3-second-scan priority. Parked behind the Dec 17 scoreboard.
- Partition-based rescoring: rejected as a scoring change. The headline score deliberately uses total height (Batch A, 2026-12-04); splitting the score into swell vs wind sea is a scoring-rules matter, not a display tweak. The quoted CDIP bands (0.04-0.09 Hz swell, 0.09-0.25 Hz sea) do not match the engine's tested peak-valley partitioning. A partition display is possible future work; a partition score is not adopted.
- Live buoy-vs-model delta pill: rejected as framed. Offshore buoy Hs (46222) and MOP nearshore Hs are incommensurate quantities (the Rule 6 problem), and "swell arriving 2 hrs early" is not a quantity the stack computes. The honest form of this feature already exists: the verification archive and the scoreboard.
- Non-tidal water level anomaly (9410660 observed minus predicted): the one genuinely new data candidate. The offset is already archived daily in the collector's coops section. Live display needs a new fetch in server/coast.py, a server change. Kevin's call on 2026-12-06: HOLD, stay inside Lockdown. Not built.
- Heal the Bay NowCast and LA County advisory overlays: low priority. OC Health status is already archived and linked; Heal the Bay is a rival model whose republication terms are unchecked, and LA County advisories cover LA beaches (expansion deferred).
- The proposed spot-card stack ("Runoff Safety (Clear or 38h left in 72h clock)") is rejected on copy: the app never calls water "clear," and there is no countdown clock in the runoff model; the state is threshold-based with a fitted outlook. The copy invents a deterministic timer.
- Rule 7 community progress bar with a live counter ("12 / 30 reports from 5 devices"): rejected. It violates the check-in privacy rules (counts below the Rule 7 minimum are never published; under-minimum cells show "not enough reports yet" without the count) and risks incentivized junk reports against the check-in weighting rules.
- Zero-account localStorage favorites: already shipped (favorites strip, localStorage "socal-favs").
- Surf vs storm layer separation: already the 2026-12-02 restructure. The CHP incidents, power outages, burn scars, and FEMA layers the notes call "your deep flood telemetry" are upstream LA Rain layers, not Waves telemetry.

---

## The notes as pasted (verbatim, 2026-12-06)

Yes, a textbook wave-shoaling illustration like the one you shared is overkill for a daily surf tool, and it breaks your own honesty rules. Surfers checking conditions at dawn already know how waves shoal over a sandbar, and rendering a cross-section over an uncalibrated 0.02 bottom-slope prior invents underwater geometry your data does not actually measure.
Instead of a static textbook diagram, pair peel-angle vector glyphs with a data-driven 2D swell spectrum so every visual pixel maps directly to verified CDIP and NDBC telemetry.

Wave Shape Visuals: What to Skip vs. What to Build

| Visual Option | Data Grounding | Mobile Utility | Verdict |
|---|---|---|---|
| Textbook Shoaling Diagram | ⚠️ Unmeasured Slope | Low (static clutter) | ❌ Skip |
| Peel & Steepness Glyphs | ✅ MOP Dir + Period | High (1-sec scan) | ✅ Ship Now |
| 2D Spectral Swell Rose | ✅ CDIP / NDBC Spectra | High (shows swell mix) | ✅ Build Next |

• Why the textbook illustration fails your audit: Drawing orbital ellipses and a curling lip over a sloping beach profile uses screen space to explain basic oceanography rather than current spot conditions. Because your breaks currently share a default 0.02 slope prior, a wave-profile graphic implies local sandbar precision you have not surveyed.
• High-signal replacement on the spot card: Use a tiny geometric glyph showing the incoming swell arrow against the break's shore normal to visualize peel angle (Closeout vs. Peeling vs. Wrapped), paired with a wave steepness badge (Pitching vs. Spilling) derived from MOP height and period.
• High-signal replacement in the spot drawer: Render a polar 2D directional energy plot modeled on CDIP's wave spectrum visualization. Plotting actual energy across frequency rings and compass angles lets surfers see clean groundswells separated from wind chop without inventing bathymetry.

Deep Research: Strengthening Your Data Stack

Your platform already combines NOAA MRMS 1 km rain radar, 434 county rain gauges, a 72-hour post-rain runoff countdown, NOAA Newport tides (9410580), NDBC buoys (46222 and 46224), and CDIP MOP nearshore nodes across 38 Southern California breaks. Four targeted data upgrades will sharpen accuracy while keeping your Rule 7 and F-3 honesty guardrails intact.
• Partition swell energy from local wind chop: Your current Surf tab explicitly scores spots using combined swell plus wind waves. Splitting incoming energy into Primary Swell, Secondary Swell, and Local Wind Sea using CDIP's wave partitioning method (0.04–0.09 Hz swell bands versus 0.09–0.25 Hz sea bands) prevents messy wind chop from inflating a spot's surf score.
• Surface live buoy-versus-model verification deltas: You already ingest live NDBC buoys 46222 and 46224 alongside Open-Meteo Marine and MOP outputs. Displaying a live delta pill (such as Buoy 46222 +0.6 ft above model or Swell arriving 2 hrs early) turns your verification-first positioning into immediate, objective telemetry.
• Expose non-tidal water level anomalies: Predicting exact breaking height at shallow reefs fails when storm surge or warm-water expansion pushes actual tides above astronomical tables. Subtracting NOAA predicted tide from observed water levels lets you show real-time surge offsets alongside your Newport 9410580 tide curve.
• Cross-reference official county water advisories: Your 72-hour runoff countdown and per-break exceedance model already solve the biggest winter safety question in LA and Orange County. Linking or overlaying daily bacterial grades from Heal the Bay's NowCast Beach Report Card and LA County Public Health Beach Advisories gives surfers official health agency confirmation right next to your rain clock.

Deep Research: Improving the Surfer Experience

Because Waves evolved from an LA Rain watershed tracker, its greatest UX opportunity is tightening the daily surf workflow around speed, clarity, and frictionless calibration.
• Design a 3-second parking-lot scan: Surfers checking their phone before dawn need three answers in strict priority order. Stack each spot card so Runoff Safety (Clear or 38h left in 72h clock), Wind & Peel Angle (Offshore 6 kt · Peeling 22°), and Partitioned Swell (3.5 ft @ 15s SSW) read in under three seconds, following minimalist surf UX principles seen in CRNT's mobile design breakdown.
• Add zero-account pinned home breaks: Letting surfers star 2 to 4 favorite breaks in browser localStorage pins their daily lineup to the top of the drawer with immediate Best Window and Runoff summaries, requiring zero login walls or backend user tables.
• Turn Rule 7 calibration into a visible community progress bar: Surfers love contributing when they see their input improves local accuracy without blowing up crowds. Display a compact, one-tap size-band check-in prompt on daylight spot views alongside a live counter (12 / 30 reports from 5 devices needed to unlock local face height) so users actively help you clear the Rule 7 gate.
• Separate Surf Mode from Storm Mode in the layer drawer: Keep your deep flood telemetry (CHP road incidents, power outages, burn scars, and FEMA flood zones) one tap away in the Flood and Rain tabs while keeping the Surf map view clean and focused on MOP crest ticks, live buoys, wind vectors, tides, and runoff outlets.
