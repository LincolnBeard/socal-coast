# Waves: market frontier update, moat and signature feature

Date: 2026-12-24. Updates `market-frontier-socal-coast-ip.md` and `innovation-whiteboard.md` (both Dec 3). Question: what can Waves own besides the water readout and being free?

**How far to trust this.** Competitor sites were blocked from this session, so competitor facts come from search extracts of the linked pages, mostly the vendors' own copy. I didn't open the apps. "I didn't find X" means exactly that, not that X doesn't exist. No Reddit threads came back. Rankings and build estimates are my judgment.

## The answer

Make **the swell** the thing people follow, not the spot. One page per swell: called, seen at the buoys, which OC breaks it reached, how our call did. Then keep every page forever.

The feature can be copied. The record can't, because nobody can go back and save what we forecast in December 2026. But it only works if Waves can tell its breaks apart, and right now the headline mostly can't.

## Fix first: one number for half the county

The core-spot verdict scores the offshore buoy. Four of the five core spots share buoy 46222, so they get the same height. The nearshore model we already fetch (CDIP MOP) disagrees with that, a lot. From `data/archive/2026-12-19.json`:

| Break | Height we scored | MOP at 10 m depth | Verdict |
|---|---|---|---|
| Blackies | 6.2 ft | 1.2 ft | Skip it |
| Newport, low 30s | 6.2 ft | 2.4 ft | Skip it |
| Crystal Cove | 6.2 ft | 2.0 ft | Skip it |
| Huntington Pier | 6.2 ft | 3.6 ft | Skip it |

Threefold spread, same call. On Dec 18, 20 and 23 those four breaks also got "Skip it" with an 11 second or longer swell, light or offshore wind, and no runoff flag, purely on offshore height.

MOP is a model at 10 m depth, not breaking height, so this doesn't prove the calls were wrong. It does show that the local difference, the one thing a county-sized app should be best at, isn't in the verdict. **Don't retune the thresholds.** Run a MOP-based score in shadow beside the live one, with the comparison written down first.

There's also a who-is-this-for question. "Skip it, serious size" suits someone newer. An avid surfer reads it as the app being wrong on the best morning of the week.

## What changed since Dec 3

- **Surfline paywalled its live cams** on Sept 29, 2026 ([Surfline support](https://support.surfline.com/hc/en-us/articles/56495860637467-Why-Surfline-Live-Cams-Require-a-Premium-Membership)). They used to be free behind a 30 second ad. Reaction is reported as loud and mostly negative, though by a [blog](https://dudeitsfiring.com/blog/surfline-cameras-now-paywalled.html) with its own angle.
- **"Nobody shows their error" is no longer true.** Free Surf Forecast publishes rolling 30-day bias and error against NOAA buoys ([accuracy page](https://freesurfforecast.com/accuracy)). A scoreboard alone isn't a differentiator now.
- **The water readout has company.** Shorelife forecasts bacteria risk for California beaches, including [Newport Bay](https://shorelifeca.org/beaches/ca845616-orange-newport-bay-bnb31/) and Huntington State Beach. It's in beta. I found no surf verdict tied to it, so our score cap still looks different, but the data isn't exclusive.
- **Session matching is taken.** Surfline's [Forecast matches](https://www.surfline.com/lp/whatsnew/releases/oct-25) maps a logged session's swell fingerprint onto future windows. LazySurfer, Quiver and Swell Scope do versions of it.
- **3D waves are taken too.** WaveForm draws each spot's waves from bathymetry, covers the whole California coast, and is free with no ads ([App Store](https://apps.apple.com/us/app/id6759538754)). Our mesh is craft, not a moat.

## Competitor matrix

| Product | Core value | UX approach | Biggest complaint | Missing, as far as I found |
|---|---|---|---|---|
| Surfline | 1,300+ cams, history back to 2010 | Dense, cam-first, tiered | Price, limited free checks, accuracy ([Trustpilot](https://www.trustpilot.com/review/surfline.com)) | Water state in the call |
| [The Buoy](https://apps.apple.com/us/app/the-buoy-live-marine-weather/id6476977153) | Alerts when a forecast swell is confirmed at a buoy, Live Activity | Instrument panel | No reviews found | Which breaks it reached; a graded record |
| WaveForm | Bathymetry-drawn waves, storm globe, free | Visual, spatial | No reviews found | A graded record |
| [Quiver](https://www.quiversurf.app/personal-surf-forecast) | Personal fit from rated sessions | Personal ranking | No reviews found | Water; accuracy claim (they say the sample isn't there yet) |
| Free Surf Forecast | Free, published error | Plain pages | No reviews found | Per-break or verdict-level grading |
| Shorelife | Statewide water risk | Beach pages | No reviews found; beta | Surf |

## Opportunity gaps, in order

1. **Proof without a cam.** Reviewers pay Surfline for cams to check the forecast (Dec 3 whiteboard, 1.3). That check now costs money. Buoy confirmation is the nearest free substitute.
2. **Why was my beach flat when the forecast was big?** The table above. Nobody I found explains it break by break, after the fact.
3. **Has the call changed since I last looked?** Surfnerd alerts on significant forecast changes; I found no plain before-and-after. Research says inconsistency costs trust, but inaccuracy costs more, and showing uncertainty softens it ([2020](https://journals.ametsoc.org/view/journals/wcas/12/4/WCAS-D-19-0074.1.xml), [2023](https://journals.ametsoc.org/view/journals/wcas/15/3/WCAS-D-22-0064.1.xml)).
4. **Am I allowed to surf there right now?** The city says boards are banned at the Wedge 10 AM to 5 PM, May 1 to Oct 31, and lists Towers 40 to 44 as a blackball area for the same months ([City of Newport Beach](https://www.newportbeachca.gov/government/departments/fire-department/marine-operations-division)). We list the Wedge and 40th Street, and nothing in our code knows this. I found no app that shows it.

## Patterns worth borrowing

- **Flighty: follow the inbound plane.** It explains your delay by showing the aircraft that hasn't reached you yet ([Flighty](https://flighty.com)). A swell is the same story: it's somewhere, and it's coming.
- **Acme Weather: draw the other forecasts.** Gray alternate lines give a feel for reliability ([Nieman Lab](https://www.niemanlab.org/2026/02/the-team-behind-dark-sky-launches-a-weather-app-for-uncertain-low-trust-times/)). We already archive three wave models.
- **onX: assemble boring local rules.** Public, scattered, useful once it's on a map (whiteboard, Phase 2).
- **Sandbars from satellite: park it.** Sentinel-2 can find bar crests in clear water ([Remote Sensing](https://www.mdpi.com/2072-4292/18/1/132)). Surf-zone clarity here is a real doubt.

## Three hypotheses

### 1. The swell page (build this)

**What it is.** "West swell, Dec 18 to 21." Timeline: first forecast, each revision, seen at the outer buoys, peak, fade. Below it, the OC breaks ranked by how much reached them. Then our calls and how they graded. A private line shows your own sessions from it. The link is shareable, which gives the app something worth texting to a friend.

**It already has a first story.** For Dec 18, 8 AM off Huntington, the archived model's total height was 4.3 to 4.7 ft in every issue we saved, from five days out. The San Pedro buoy read 4.6 ft at 20 seconds at 7:56 that morning. Different locations, so a rough check only. Prototype: `prototypes/swell-2026-12-18.html`.

*Corrected the same day.* The first draft said the model called 3.2 to 3.8 ft. That summed only the main swell and wind waves and left out the second swell. The app's forecast hours did the same sum. Checked on 5,100 archived daylight hours: 0.55 ft low on average, and 18.5% of verdicts would be harsher on the full height. Fixed in surf.js v119. The re-scoring in hypothesis 3 used the old sum, because it copied the app at the time.

**Honest limits.**
- Lead time is short. Deep-water travel from the San Nicolas buoy to Newport is about 4 hours at 16 seconds, and about 6 from Harvest. Buoy 46059, far offshore, gives about a day, for northwest swell only. South swells get hours.
- Say "seen at San Nicolas", never a minute countdown. Islands bend and block swell. This is swell arrival, not set timing, which stays killed.
- We only fetch three buoys, and one (46086) has served the same Dec 17 reading ever since. Every buoy needs an age check.
- The Buoy already owns the alert. Our part is the breaks and the record.

**Cheap test.** Hand-build the Dec 18 page. Show it to eight OC surfers beside a normal forecast. Pass: five or more would send it to someone, and can name who. If not, stop.

### 2. The local rulebook (small, ship before May 1)

Blackball hours beside the verdict, sourced and dated, with "the flag on the tower wins". It doesn't change the score until the rules are confirmed for each city. I couldn't confirm hours for Towers 40 to 44, or any Huntington or San Clemente rules. A weak moat, but showing "Good to go" at the Wedge on a July noon is the mistake a local app can't make.

### 3. What changed (fold into 1)

One line: "Saturday moved from Good to go to Pick your window since yesterday." I re-scored the archived forecasts for surf only: the best-window verdict changed at least once on 13 of 70 spot-days. That's 14 dates and five spots that move together, so treat it as a rough read. It's quiet enough to be an alert, too quiet to be the product.

## Where the moat really is

| Asset | Copyable? | State today |
|---|---|---|
| As-issued forecasts, calls and grades | No, not backward | Running since Dec 3, with some missing model days |
| Per-swell OC break record | The model half yes, our calls no | Raw data exists, unassembled |
| Break-face reports from surfers | No | Not enough reports yet |
| Local rules | Yes, tediously | Not started |
| Map, mesh, verdict wording | Yes | Good |

The weak row is people. The report asset only grows with regular users, and nothing here fixes that by itself. The cam paywall is the best opening in a while, so a finished swell page in front of OC surfers this winter beats another month on the mesh.

## Don't build

Session matching, crowd anything, set countdowns, more 3D, a general scoreboard page as the pitch, or a friends-and-invites layer ([Surf with Friends](https://apps.apple.com/us/app/surf-with-friends/id6786784665) and others are there).

## Order

1. MOP score in shadow, comparison rule written first.
2. Hand-built Dec 18 swell page, eight-surfer test.
3. If it passes: automate it, add San Nicolas and Harvest with age checks.
4. Rulebook before May 1.
