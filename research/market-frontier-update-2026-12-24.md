# Waaves market frontier: update, 2026-12-24

Updates `market-frontier-socal-coast-ip.md` (Dec 3) and `innovation-whiteboard.md`. It covers what moved in three weeks, the UX side the IP report skipped, and what our own archive now shows. It does not redo the IP or patent work.

**Evidence limits.** This session could search the web but could not open pages (network policy), so outside claims rest on search extracts, not full page reads. Many "Surfline alternative" pages are written by competitors and are marked **[competitor]**. No Reddit. Anything I infer is marked **[judgment]**.

**Audience and job.** An Orange County surfer deciding, usually before leaving the house: do I go, where, when, and is the water OK.

---

## What changed

1. **Surfline took free cams away.** Since Sept 29, 2026 live cams need a paid plan. Forecasts and other core features stay free ([Surfline support](https://support.surfline.com/hc/en-us/articles/56495860637467-Why-Surfline-Live-Cams-Require-a-Premium-Membership)). One blog calls the reaction loud and mostly negative, with people deleting the app ([dudeitsfiring](https://dudeitsfiring.com/blog/surfline-cameras-now-paywalled.html)). That is one secondhand account. The free Surfline user now has a forecast and no way to check it.
2. **Water is no longer an empty space.** The whiteboard said the water want was "served by nobody in surf." That is out of date:
   - **SurfReady**: a 72-hour post-rain timer plus county closures, with an OC list that includes Doheny, 56th St, Huntington Pier, Bolsa Chica and Seal Beach ([site](https://surfready-two.vercel.app/)). It defaults to a 0.10 in trigger ([beach page](https://surfready.org/beach/sunset-cliffs)).
   - **No Poop in Water**: counts 72 hours from rain at airport gauges, with OC beach pages ([about](https://nopoopinwater.com/about)).
   - **Shorelife**: a daily modeled bacteria risk for California beaches ([site](https://shorelifeca.org/)). OC accuracy not found.
   - **Primo**: a free surf forecast with water quality from state testing data, for San Diego, Trestles south ([App Store](https://apps.apple.com/us/app/id6759209927)).

   What I did not find is one product that lets the water call *overrule* the surf call for OC. That is an absence in a few searches, not a claim to publish.
3. **"Go / wait / skip" is now a common pitch.** Curlio sells "paddle out now, wait for a cleaner window, or skip the drive" with one Surf Score ([Google Play](https://play.google.com/store/apps/details?id=com.curlio.app)). SwellSlots leads with color because other forecasts feel "designed for meteorologists, not surfers" ([PeerPush](https://peerpush.net/p/swellslots)). A verdict alone no longer sets Waaves apart **[judgment]**.
4. **Showing doubt went mainstream in weather.** The Dark Sky team launched Acme Weather in February 2026 around a main forecast line with lighter alternatives behind it; tight lines mean confidence ([MacStories](https://www.macstories.net/reviews/acme-weather-a-fresh-take-on-forecast-uncertainty/), [TechCrunch](https://techcrunch.com/2026/02/23/ex-apple-team-launches-acme-weather-a-new-take-on-weather-forecasting/)).

## What our own archive shows

From the 22 daily snapshots, Dec 3 to 24 (five core spots, one early-morning reading a day, server engine):

- **All five spots got the same verdict on 10 of 22 days.** On 9 of those, the exact same score.
- **The four north spots (two Newport spots, Huntington Pier, Crystal Cove) got the same verdict on 19 of 22 days.** They share one buoy, 46222, so size and period are the same number for each.
- **Every "Good to go" came at 3.0 ft or under.** Over 4.5 ft always loses 65 points, which forces "Skip it" at any spot, for any surfer. Five spots tied at 100 on Dec 24 at 2.0 to 2.3 ft.

So the app often answers "go or not" but not "where," and it calls most real swell a skip. The persona panel's avid surfer raised the size half of this on Dec 3. One caveat: the phone app adds its own wind per spot, so on-screen ties may be less frequent than this. Scoring thresholds are deliberately locked; this is evidence for a dated scoring decision, not a change.

---

## Competitive cross-comparison

| Product | Core value | Design approach | Biggest complaint | Missing |
|---|---|---|---|---|
| **Surfline** | 1,300+ cams, plus a forecast habit | Dense regional home, customizable views | Paywall and price ([JustUseApp](https://justuseapp.com/en/app/393782096/surfline-wave-surf-reports/reviews)) | Water quality; a public error record |
| **Curlio / SwellSlots** | One score or a color grid | Visual, quick decision | Not found | Water; how the score is made |
| **Primo** | Free, 78 San Diego breaks, a daily voice ("Bodhi") | Map plus a character's read | Not found (7 ratings) | Most of OC |
| **SurfReady / No Poop in Water** | "When does the rain clock end?" | Single-purpose countdown page | Not found | The surf half of the decision |
| **Shorelife** | Modeled daily bacteria risk | Data dashboard | Not found | Surf; a surfer's next step |
| **Acme Weather** (outside surf) | A forecast that shows its doubt | Main line plus alternates | Alternate lines go unexplained ([mjtsai](https://mjtsai.com/blog/?p=51212)) | Surf |

## The opportunity gap

Ranked by need times how poorly it is served **[judgment]**:

1. **"Where, not just whether."** Rank nearby breaks for this morning and say why one wins. The obvious promise of a local app, and the one the archive says Waaves misses most.
2. **"Will it be fun for me?"** One size band cannot serve a longboarder and a shortboarder.
3. **"Surf and water in one answer."** Rain-clock sites do water, surf apps do surf. Waaves already joins them.
4. **"How sure are you?"** Newly free of cams, Surfline's free users have nothing to check a forecast against.

## Frontier patterns

1. **Spread as confidence (Acme).** We already archive several wave models. Draw them faintly behind the 5-day line: tight is sure, wide is a maybe. Name what each line is, since that is Acme's reported weak spot.
2. **Countable odds (transit research).** People choosing when to catch a bus did best with a 50-dot display: 97% of the best possible payoff, 5 points above no uncertainty shown, and better than uncertainty in words ([CHI 2018](https://mucollective.northwestern.edu/files/2018-UncertainBusDecisions-CHI.pdf)). "When do I leave" is the same decision. It needs calibrated odds, which we do not have yet.
3. **Side-by-side comparison (OpenSnow).** Its 2026-27 release added a map for comparing snow across resorts at a glance ([OpenSnow](https://opensnow.com/news/post/2026-2027-winter-release)). For us: 3 breaks, one row each, only the differences shown.
4. **The veto (cross-industry).** One red item stops the whole launch, whatever else is green. The water cap already works this way; the design should make it feel like a rule rather than a low score **[judgment]**.

**A caution on "receipts."** I found no study showing that a track record raises trust. The nearest work found that inaccuracy hurts trust, and the damage lasts after accuracy improves ([Burgeno and Joslyn](https://digital.lib.washington.edu/researchworks/items/c6442178-8dd2-4cdc-b762-20641f31800b)). Test before building a scoreboard into the verdict.

## Strategic synthesis: three hypotheses

1. **The three-break morning.** *If the first screen compares three nearby breaks and names the one difference that decides it, people will open Waaves before Surfline.* Needs nearshore size per break. CDIP nearshore data is already collected, but the forecast-versus-nowcast scale gap has to be settled first. **Strongest bet.**
2. **The water veto, made visible.** *If a dirty-water day looks like a different kind of day, not a low score, surfers will remember Waaves for it.* Mostly design work on an engine that exists. Fastest to ship; the storm season is now.
3. **Honest spread.** *If the 5-day view shows model disagreement, people will forgive misses.* Medium effort, unproven, test on a mockup first.

**Unproven underneath all three:** nobody outside the project has shown they want this. The 12-surfer rain test from Dec 18 is still the cheapest way to find out.
