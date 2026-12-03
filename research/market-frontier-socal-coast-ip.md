# SoCal Coast: market frontier, innovation and ownable technology

Date: 2026-12-03. Scope: Orange County coast, Seal Beach to Trestles. The product is free, pre-launch, and run by one designer.

How to read this. Every factual claim links to a source I actually retrieved. Anything I could not source is marked **[unsourced]**. Build costs, lead times and rankings are my judgment, and they're labeled that way. Read them as estimates, not findings.

---

## 0. One thing to fix before anything else

OC Health Care Agency issues a rain advisory at **0.20 in** of measured rainfall. If more rain falls inside the window, the 72 hours restarts ([Patch / OCHCA](https://patch.com/california/orange-county/rain-advisory-orange-county-beaches), [Hoag beach conditions](https://www.hoag.org/about-hoag/community-benefit/project-wipeout/beach-safety/beach-conditions-water-quality-flags-and-weather)). Both of our engines use **0.25 in**: `docs/surf.js:255` and `server/coast_server.py:103`. So between 0.20 and 0.24 in of rain, we tell people the water is "clean" while the county says stay out. For a product whose best wedge is water quality, that's the worst possible mistake to ship with. It's a one-line change in each engine (the CLAUDE.md parity rule applies). It also needs a note in the copy that the county threshold is the source.

Also from the audit: the deployed server source (`server/coast.py`, `server/api/*`) isn't in the repo. Any predictive model you build lives server-side, so it needs to be committed before that work starts.

---

## 1. The field, briefly: who has a moat

| Product | What it actually owns | Moat type | Biggest complaint | Gap we can use |
|---|---|---|---|---|
| **Surfline** | 1,000+ ad-free cams on Premium ([App Store](https://apps.apple.com/us/app/393782096)). The LOLA to LOTUS model with ML and forecaster corrections, "updated at over 100 spots" ([Surfline](https://www.surfline.com/lp/whatsnew/features/lotus-swell-model)). Smart Cams that count crowds and measure waves ([Surfline Aug 24](https://www.surfline.com/lp/whatsnew/releases/aug-24)). A camera-analysis patent, US 10,891,481 ([Google Patents](https://patents.google.com/patent/US10891481)). Bought MSW (2017) and Coastalwatch (2019) ([Golden Gate Xpress](https://goldengatexpress.org/113424/opinion/opinion-surfline-sucks-now/)) | **Cams + distribution + consolidation.** The cam network is the real moat. The model is not. | Price hikes ($99 to $119.99/yr) and features moved up tiers ([PriceTimeline](https://pricetimeline.com/news/69), [Trustpilot](https://dk.trustpilot.com/review/surfline.com)). Height accuracy called "wildly inaccurate" ([Trustpilot NZ](https://nz.trustpilot.com/review/surfline.com)) | Says nothing about water quality. Accuracy is self-reported only ([Surfline Labs](https://medium.com/surfline-labs/surf-forecast-accuracy-b563605f104c)) |
| **Magicseaweed** | Nothing now. Folded into Surfline ([Stab](https://stabmag.com/elsewhere/breaking-magicseaweed-is-no-longer-with-us/)) | Gone | People still miss it ([Seabreeze](https://www.seabreeze.com.au/forums/Windsurfing/General/Surfline-sucks?page=1)) | An orphaned "free, honest, data-forward" audience |
| **Windy** | Visualization, plus paid high-res ECMWF. They say they make no forecasts of their own ([Windy Community](https://community.windy.com/topic/8746/swell-v-marine-forecast)). Sells API/data licensing ([polaris7](https://polaris7.io/companies/windy)) | **Brand + UX + data licensing** | 10-day forecast moved behind the paywall ([Windy Community](https://community.windy.com/topic/24089/10-day-forecast-gone/65)) | Not surf-specific. No verdicts |
| **Surf Captain** | Long-range US forecasts, a reputation for accuracy ([App Store](https://apps.apple.com/us/app/SurfCaptain/id1566602258)) | Small, loyal audience | Ads, no swell charts ([JustUseApp](https://justuseapp.com/en/app/1566602258/surf-captain/reviews)) | No local depth |
| **Buoyweather / Windfinder** | Found nothing current on either. **[unsourced]** that they matter in OC | Probably none | n/a | n/a |
| **Watch apps** (Dawn Patrol, Rip Curl Search, Surfline Sessions) | Session logs. Surfline Sessions needs you surfing in front of a Surfline cam ([Garmin](https://www.garmin.com/en-SG/blog/how-to-use-your-garmin-smartwatch-while-you-surf/)) | Thin. Mostly the wearable platform | Wave counts are wrong ("7 waves… app thought I caught 31"), phantom workouts, battery ([Dawn Patrol App Store](https://apps.apple.com/us/app/dawn-patrol/id1161014179)) | Nobody closes the loop from session back to forecast |
| **Public sources** (NDBC, CDIP, NWS SGX, OCHCA, Heal the Bay) | The actual physics and the actual health data. CDIP publishes nearshore wave estimates every ~100 m along the 10 m contour ([CDIP models](https://cdip.ucsd.edu/m/documents/models.html), [core.ac.uk](https://core.ac.uk/works/70237707)), including what look like OC-specific nowcast/forecast files ([THREDDS](https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/model/MOP_grids/catalog.html); the OC coverage is inferred from file names) | **Authority**, and free | Unusable for a person standing in a parking lot at 6am | That's the job we do |

The honest read is that only Surfline has a real moat, and it's cameras. Nobody can out-model Surfline as a solo build, and nobody needs to. CDIP already gives away a high-resolution nearshore model for this coast. Where it's actually open is data that no one is collecting, or that no one is joining up.

---

## 2. The six directions

Every section uses the same frame: data, one-person build cost, prior art and patent crowding, how long the lead lasts, and who pays.

### 2.1 Predictive water quality per break

**What exists.** It's further along than I expected, but nobody's doing it for surf, and nobody's doing it for OC with any depth.

- **Heal the Bay NowCast** (Stanford/UCLA). Daily predictions at 20+ California beaches, published on Beach Report Card. It's open source ([GitHub](https://github.com/rtsearcy/NowCast), [Stanford](https://water.stanford.edu/research/projects/nowcasting-water-quality)). It runs April to October only ([LA County DPH](https://publichealth.lacounty.gov/Beach/)). In other words it's a *summer swimmer* tool, and it's off during the rain season, which is exactly when surfers get sick. That gap is the opening.
- OC already ran a pilot at San Juan Creek / Doheny ([OC 2015 report](https://issuu.com/advanceoc/docs/2015oceanreport)), plus a nine-site Doheny/Huntington study ([enjoyorangecounty](https://enjoyorangecounty.com/cleanest-beaches/), an older and secondary source).
- **Scripps Pathogen Forecast Model.** A process-based, 5-day forecast of sewage and illness risk for Imperial Beach to Coronado ([pfmweb](https://pfmweb.ucsd.edu), [UCSD](https://today.ucsd.edu/story/scripps-oceanography-researchers-unveil-user-friendly-tool-to-alert-beachgoers-to-contamination)). Feddersen reports 82% accuracy predicting county advisories ([Axios](https://www.axios.com/local/san-diego/2025/07/22/scripps-tool-predicts-beach-closures-sewage-ocean)) and a correlation of 0.54 at day 5. The site explicitly says it is *not* an advisory tool. That's the posture to copy.
- **EPA Virtual Beach** is free software for site-specific statistical models ([EPA](https://www.epa.gov/node/8643)). In the USGS Great Lakes work, 24 of 42 models beat persistence by 5% or more ([USGS](https://www.usgs.gov/publications/developing-and-implementing-use-predictive-models-estimating-water-quality-great-lakes)).

**What the science supports.** Rain drives it, and the 72-hour decay is real. The Surfer Health Study (654 San Diego surfers) found illness highest during rain and the day after, falling to near baseline after 3 days. Wet-weather surfing added about 12 GI cases per 1,000 ([SCCWRP](https://www.sccwrp.org/news/surfer-rainfall-study-helps-focus-water-quality-discussion/), [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5860265)). Models work best where rain and flow drive the bacteria, and classification trees and tuned logistic regression were the most consistent across 25 CA beaches ([ES&T](https://pubs.acs.org/doi/10.1021/es504701j)). The catch: forecasts barely beat persistence on sensitivity/specificity, though they win on AUC ([Stanford](https://water.stanford.edu/research/projects/nowcasting-water-quality)). Transfer to new beaches is shaky. Sensitivity ranges 0.28 to 0.76 ([ES&T 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12573789/)). So no, this isn't solved, and a solo designer shouldn't promise it is.

**The data, and where it really comes from.**
- Labels: statewide FIB results from BeachWatch/CEDEN as big CSVs (pre-2010, 2010 to 2020, 2020 to present) ([data.ca.gov](https://lab.data.ca.gov/dataset/surface-water-fecal-indicator-bacteria-results)). OCHCA historical bacteriological data back to 1986 and sewage-spill closure logs back to 1999 ([State Water Board ref](https://www.waterboards.ca.gov/water_issues/programs/tmdl/records/region_9/2007/ref2563.pdf)), plus per-spill tables in annual reports ([OC 2016](https://issuu.com/advanceoc/docs/2016-water-quality-report-2)).
- Drivers: the rain gauges we already pull. USGS discharge on the Santa Ana (11075760, 11062399) and San Juan Creek (11046530, but real-time status unconfirmed) ([USGS](https://waterdata.usgs.gov/monitoring-location/USGS-11075760), [USGS WDR](https://wdr.water.usgs.gov/wy2005/pdfs/11046530.2005.pdf)). Aliso Creek has no active USGS gauge that I could find. Then tide (NOAA 9410580), swell direction (for alongshore transport), and outfall locations. **[unsourced]** that a clean public outfall layer exists for OC. I didn't find one, so that's likely hand-built work.

**Build cost, one person (estimate).** 3 to 5 weeks to join BeachWatch labels to the 34 spots, backfill gauge and USGS history, and fit a per-spot logistic/tree model against "exceeds single-sample standard." The data cleaning is the real cost. The modeling is a weekend.

**Prior art / patents.** Heavy *published* prior art, and the core NowCast code is open source. I found no patents in the beach-bacteria space, but I only searched once, so read that as **[unsourced] absence**, not clearance. Practically: you can't own the method. What you can own is the **OC per-break joined dataset, the outfall map, and the track record**.

**How long the lead lasts (estimate).** Against Surfline, long: 2+ years. They've shown zero interest, and liability is a real deterrent for a company that size. Against Heal the Bay/Stanford, short if they extend NowCast to winter. But they're a nonprofit, so they'd become a partner, not a competitor.

**Who pays.** Surfers won't pay for this directly. They'll *switch* for it. Institutional money is grants: SCCWRP, the State Water Board, and the Clean Beach Initiative **[unsourced that any of these fund third-party tools]**. I found no evidence of cities or lifeguards buying predictions **[unsourced]**.

**Verdict: build it, as a surfer-facing "risk outlook," never as an advisory.** It's the one thing in this market where being local and obsessive beats being big.

### 2.2 Learned break models

**What exists.** This is the most crowded direction, and the free version is very good. CDIP MOP gives estimates every ~100 m alongshore at 10 m depth, driven by buoy spectra ([CDIP](https://cdip.ucsd.edu/m/documents/models.html)). USGS published a 4,802-point SoCal nearshore hindcast built from a lookup table of offshore conditions ([USGS](https://data.usgs.gov/datacatalog/data/USGS:57b12627e4b0fc09fab0ce4f)). That *is* a library of fitted break transfer functions, and it's public. Surfline's LOTUS adds ML, forecaster correction and cam data on top ([Surfline](https://www.surfline.com/lp/whatsnew/features/lotus-swell-model)). Academic offshore-to-coast ML is routine: Gaussian process regression ([Roome et al. 2024](https://research.bangor.ac.uk/en/publications/predicting-coastal-wave-conditions-a-simple-machine-learning-appr/)), and neural nets fit to surf-reporter readings on the Gold Coast ([CORE](https://core.ac.uk/download/143867203.pdf)).

**Data.** NDBC/CDIP archives are free. Ground truth at the break face is the problem. Buoys measure offshore and MOP is a model. Without cams or human reports, you're fitting a model to another model.

**Build cost (estimate).** 1 to 2 weeks to pull MOP per spot and replace our hand-tuned direction windows. That one is worth doing; it's an upgrade, not a moat. A real learned model needs months of ground truth you don't have.

**Patents.** I found no LOTUS patent ([search](https://www.surfline.com/lp/whatsnew/features/lotus-swell-model)). There's a generic "machine learning approach to wave height prediction" patent, US 8,423,487 ([USPTO](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8423487)), with assignee and claims unread. Not crowded on patents. Crowded on substitutes.

**Lead (estimate).** Near zero. Anyone can pull MOP.

**Who pays.** Nobody, when CDIP gives it away. **This is the one I'd kill as an asset** (see section 4).

### 2.3 Forecast verification

**What exists.** Nothing independent. I searched for a head-to-head buoy-verified comparison of surf forecasters and found only Surfline's own RMSE posts ([Surfline Labs](https://medium.com/surfline-labs/surf-forecast-accuracy-b563605f104c)), forum anecdotes, and NOAA's model-level buoy verification ([NOAA GEFS](https://polar.ncep.noaa.gov/waves/validation/gefsv12_retro/buoys)). Weather has consumer forecast-accuracy scoreboards **[unsourced; I didn't search for them]**. Surf doesn't.

**Why it's a moat.** One property matters: **you can't backfill an archive of forecasts.** Public forecasts get overwritten. Whoever starts saving them first owns the only record. Starting this week means a competitor in 2028 is two years behind forever. Time is the only barrier, and time is free for us right now.

**The honest problem.** What counts as "truth"? NDBC 46222/46224 are offshore buoys. Scoring a *break-face* surf height against an offshore buoy is apples to oranges. Workable plan: score swell height/period/direction against buoys, which is fair to everyone. Score surf height against CDIP MOP nowcast (model-as-truth, so label it that way), and later against user reports (2.4).

**Data.** Daily snapshots of our forecast, NWS SGX surf zone forecast, Open-Meteo, and the CDIP MOP forecast, plus buoy obs. Surfline's forecasts are the interesting comparison. **[unsourced] whether their terms allow archiving or publishing comparisons; I did not read their ToS.** Get that checked before you name them publicly.

**Build cost (estimate).** 3 to 5 days for a cron job on the existing Vercel server, plus storage. Almost nothing.

**Patents.** None found. Low crowding.

**Lead (estimate).** Equal to however long you've been archiving. That's the point.

**Who pays.** Directly: maybe surf media (Stab, The Inertia) as a recurring "who called it" story. Indirectly, and this matters more, it's the trust layer that makes the water-quality outlook believable. **[unsourced] that media would pay; more likely they'd cite it for free, which is distribution, which is the actual problem.**

### 2.4 Ground truth networks

**What exists.** Surfline gets ground truth from cams and forecasters, and feeds "feedback from you" into LOTUS ([Surfline](https://www.surfline.com/lp/whatsnew/features/lotus-swell-model)). Crowd forecasts come from Smart Cams, Premium+ only, select spots ([Surfline Aug 24](https://www.surfline.com/lp/whatsnew/releases/aug-24), [Shop Eat Surf](https://shop-eat-surf-outdoor.com/?p=543054)). Watch wave counting is unreliable ([Dawn Patrol reviews](https://apps.apple.com/us/app/dawn-patrol/id1161014179)). A hobby project already predicts crowds by scraping Surfline cams ([crowdfactor](https://www.github.com/craigmulligan/crowdfactor)). Hardware truth exists too: a Sofar Spotter buoy runs about $6,600 ([Sofar](https://sofarocean.com/products/spotter/solutions/spotter)). That's actually in reach for one break, and it would give us the only nearshore spectral buoy we own. But it needs a permit and someone to maintain it **[unsourced: the permit process]**.

**What to collect from day one, ranked by compounding value:**
1. **Verdict feedback.** One tap after the verdict is shown: "Was it? Better / Right / Worse." Tie it to the exact verdict, forecast inputs and time. This is the label set for 2.2, 2.3 and 2.5, and it costs one button.
2. **"Got sick?" follow-up**, opt-in, 48h after a session logged during a runoff window. It's the Surfer Health Study design, which used a smartphone app for daily reports ([SCCWRP](https://www.sccwrp.org/news/surfer-rainfall-study-helps-focus-water-quality-discussion/)). Nobody outside academia has this data for OC. Sensitive though; see below.
3. **Crowd: a 3-level self-report** (empty / workable / zoo). No cams.

**Privacy problems.** Session logs give away home location (dawn-patrol start points), and they give away secret spots, which surfers will hate. Health reports are health data. Keep it anonymous, coarsen to spot plus hour, never store GPS traces, and make the illness question opt-in with a clear statement of what's kept. **[unsourced] whether the illness data triggers CA health-privacy law (CMIA/CCPA). It might. Get a quick legal read before shipping question 2.**

**Cold start.** OC is small. 34 spots is maybe a few hundred active checkers at the start **[unsourced estimate]**. Feedback per spot per day will be sparse for months. That's why verification (2.3) has to lead: it needs zero users.

**Lead (estimate).** Real, but slow. Every month of labels is a month a copier can't buy.

### 2.5 Personal calibration

**What exists.** Apps already market this: Surf Prophet learns from logged sessions, and Buio suggests spots by preference ([Surf Prophet](https://apps.apple.com/us/app/surf-prophet/id6749921029), [Buio](https://apps.apple.com/dk/app/buio/id912585764)).

**Patent crowding: this is the minefield.** I found:
- US 10,852,134 / 11,851,146 / 12,202,580, "Real-time wave monitoring and sensing": a server receives buoy data and user preferences, then messages whether conditions are *compatible with the user's surfing skill level* ([USPTO](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10852134)).
- US 12,656,110 / 12,656,111: ML skill determination, recommending board, wetsuit, location and time window ([USPTO](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12656110)).
- US 11,899,163: alerts when forecasts match a user's preferred surfing conditions ([USPTO](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11899163)).

I didn't read the claims or confirm assignees or status. Even so, "verdict tuned to your level, pushed as an alert" sits right on top of these. **Before building skill-matched alerts, pay for a freedom-to-operate read.** Static verdicts like what we ship today look much safer **[unsourced: that's my reading, not legal advice]**.

**Defensibility.** Low on its own. A per-user model only beats a static table once a user has logged a lot of sessions, and it doesn't stop a competitor from building their own. Its value is retention, not a moat.

**Build cost (estimate).** 1 to 2 weeks for a simple per-user offset on the scoring thresholds, learned from feedback (2.4). Cheap, once there's data to learn from.

### 2.6 Licensing and institutional buyers

- **Water quality to cities, lifeguards, health departments.** I found no evidence that any of them buy third-party predictions. Surfline had no visible lifeguard/municipal contracts in my search ([search notes](https://en.wikipedia.org/wiki/Surfline)). The working model in this space is academic plus nonprofit plus grant (Heal the Bay/Stanford, Scripps). Realistically the path is *partnering* with Heal the Bay or SCCWRP: we contribute winter, surfer-specific OC coverage and the illness self-reports. That buys credibility, not revenue.
- **Spot models / API to other apps.** Windy proves a data-licensing business can exist ([polaris7](https://polaris7.io/companies/windy)). Surfline licenses "proprietary forecast model data, historical model and observational data" to the WSL ([WSL](https://worldsurfleague.com/posts/337681/surfline-and-wsl-formalize-partnership)). But for one coast, with CDIP free, I don't see a buyer.
- **Verification benchmarks to media.** Plausible as a recurring story. Doubtful as a check.

Bottom line: none of this is a business in year one. It's a credibility and distribution play.

---

## 3. Frontier patterns worth stealing (outside surf)

Short list. Each one is backed by something above.

1. **Forecast with a receipt.** The Scripps PFM publishes a skill number with its forecast ([Axios](https://www.axios.com/local/san-diego/2025/07/22/scripps-tool-predicts-beach-closures-sewage-ocean)). Do the same on every verdict: "We called Salt Creek right 8 of the last 10 south-swell days." Nobody in consumer surf shows their own error.
2. **The citizen-science health app.** The Surfer Health Study's smartphone diary ([SCCWRP](https://www.sccwrp.org/news/surfer-rainfall-study-helps-focus-water-quality-discussion/)) as a product feature, not a study. OC surfers have strong opinions about getting sick at the river mouth. Let them make it count.
3. **Persistence as the baseline you have to beat.** Water-quality science judges models against "yesterday's result" ([Stanford](https://water.stanford.edu/research/projects/nowcasting-water-quality)). Surfline judges against a naive shoaling model ([Surfline Labs](https://medium.com/surfline-labs/surf-forecast-accuracy-b563605f104c)). Publish *our* baseline too. Being honest is the brand.
4. **A clear not-an-advisory posture.** Scripps ships a forecast while sending people to the county for official status ([pfmweb](https://pfmweb.ucsd.edu)). It's the right legal and ethical frame for our runoff outlook, and the current copy already points to "OC Health beach status." Keep doing that.

---

## 4. Ranked shortlist

All rankings here are my judgment.

### Best defensibility-to-cost ratio

1. **Forecast verification archive (2.3).** Days to build. The moat is pure elapsed time, and the clock only starts when you start it. Worst case, you get a private dataset that tells you whether your own verdicts are any good. That alone is worth it.
2. **Per-break runoff risk outlook (2.1).** It's the most *valuable* thing on this list and the one Surfline is least likely to touch. It takes weeks, not days, which is why it's #2. It also depends on fixing the 0.20 in threshold first (section 0).
3. **Verdict feedback loop (2.4, item 1).** One button. It turns every user into a label, and it feeds both of the above plus personal calibration later. It's weak on its own and it compounds with everything else.

### Start collecting now, before launch

- Daily snapshots of: our verdicts and inputs per spot, NWS SGX surf zone text, Open-Meteo marine, CDIP MOP OC forecast, and NDBC 46222/46224 obs. (Surfline only after a ToS check.)
- Daily OCHCA advisory/closure status per beach, scraped. These are the labels for the runoff model, and the county page only shows today.
- Runoff engine state per spot, with raw gauge values. If county and engine disagree, we'll find out.
- Bulk download of BeachWatch FIB CSVs and the OCHCA historical bacteriology files. They're backfillable, but grab them while they're there.

### Kill

**Learned break models as a licensable asset (2.2).** CDIP and USGS already publish a 100 m-resolution, buoy-driven nearshore model for this exact coast, free. Surfline layers cams and forecasters on top. We'd be spending months fitting models to other models with no break-face truth, to sell into a market whose free option is better than ours. Take the cheap win instead: pull MOP per spot to replace the hand-tuned direction windows. Then stop.

---

## Sources

- Surfline: [App Store](https://apps.apple.com/us/app/393782096) · [LOTUS](https://www.surfline.com/lp/whatsnew/features/lotus-swell-model) · [Aug 2024 release](https://www.surfline.com/lp/whatsnew/releases/aug-24) · [Surfline Labs accuracy](https://medium.com/surfline-labs/surf-forecast-accuracy-b563605f104c) · [US 10,891,481](https://patents.google.com/patent/US10891481) · [PriceTimeline](https://pricetimeline.com/news/69) · [Trustpilot DK](https://dk.trustpilot.com/review/surfline.com) · [Trustpilot NZ](https://nz.trustpilot.com/review/surfline.com) · [Premium+ launch](https://shop-eat-surf-outdoor.com/?p=543054) · [WSL partnership](https://worldsurfleague.com/posts/337681/surfline-and-wsl-formalize-partnership) · [Golden Gate Xpress](https://goldengatexpress.org/113424/opinion/opinion-surfline-sucks-now/)
- MSW: [Stab](https://stabmag.com/elsewhere/breaking-magicseaweed-is-no-longer-with-us/) · [Seabreeze forum](https://www.seabreeze.com.au/forums/Windsurfing/General/Surfline-sucks?page=1)
- Windy: [Community, swell](https://community.windy.com/topic/8746/swell-v-marine-forecast) · [10-day paywall](https://community.windy.com/topic/24089/10-day-forecast-gone/65) · [polaris7](https://polaris7.io/companies/windy)
- Surf Captain: [App Store](https://apps.apple.com/us/app/SurfCaptain/id1566602258) · [JustUseApp](https://justuseapp.com/en/app/1566602258/surf-captain/reviews)
- Watch apps: [Dawn Patrol](https://apps.apple.com/us/app/dawn-patrol/id1161014179) · [Garmin + Surfline](https://www.garmin.com/en-SG/blog/how-to-use-your-garmin-smartwatch-while-you-surf/) · [Gear Patrol](https://gearpatrol.com/2019/08/19/surfline-sessions-review/)
- Water quality: [OCHCA advisory (Patch)](https://patch.com/california/orange-county/rain-advisory-orange-county-beaches) · [Hoag](https://www.hoag.org/about-hoag/community-benefit/project-wipeout/beach-safety/beach-conditions-water-quality-flags-and-weather) · [Surfer Health Study (SCCWRP)](https://www.sccwrp.org/news/surfer-rainfall-study-helps-focus-water-quality-discussion/) · [PMC5860265](https://pmc.ncbi.nlm.nih.gov/articles/PMC5860265) · [Stanford NowCast](https://water.stanford.edu/research/projects/nowcasting-water-quality) · [NowCast GitHub](https://github.com/rtsearcy/NowCast) · [LA County DPH](https://publichealth.lacounty.gov/Beach/) · [Scripps PFM](https://pfmweb.ucsd.edu) · [UCSD](https://today.ucsd.edu/story/scripps-oceanography-researchers-unveil-user-friendly-tool-to-alert-beachgoers-to-contamination) · [Axios](https://www.axios.com/local/san-diego/2025/07/22/scripps-tool-predicts-beach-closures-sewage-ocean) · [EPA Virtual Beach](https://www.epa.gov/node/8643) · [USGS Great Lakes](https://www.usgs.gov/publications/developing-and-implementing-use-predictive-models-estimating-water-quality-great-lakes) · [ES&T 25 beaches](https://pubs.acs.org/doi/10.1021/es504701j) · [ES&T transfer learning](https://pmc.ncbi.nlm.nih.gov/articles/PMC12573789/) · [data.ca.gov FIB](https://lab.data.ca.gov/dataset/surface-water-fecal-indicator-bacteria-results) · [State Water Board ref (OCHCA data)](https://www.waterboards.ca.gov/water_issues/programs/tmdl/records/region_9/2007/ref2563.pdf) · [OC 2015 report](https://issuu.com/advanceoc/docs/2015oceanreport) · [OC 2016 report](https://issuu.com/advanceoc/docs/2016-water-quality-report-2) · [enjoyorangecounty](https://enjoyorangecounty.com/cleanest-beaches/)
- Hydrology: [USGS 11075760](https://waterdata.usgs.gov/monitoring-location/USGS-11075760) · [USGS 11046530 (2005)](https://wdr.water.usgs.gov/wy2005/pdfs/11046530.2005.pdf)
- Waves: [CDIP models](https://cdip.ucsd.edu/m/documents/models.html) · [CDIP THREDDS MOP grids](https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/model/MOP_grids/catalog.html) · [MOP paper (CORE)](https://core.ac.uk/works/70237707) · [USGS SoCal nearshore](https://data.usgs.gov/datacatalog/data/USGS:57b12627e4b0fc09fab0ce4f) · [Roome et al.](https://research.bangor.ac.uk/en/publications/predicting-coastal-wave-conditions-a-simple-machine-learning-appr/) · [Gold Coast NN](https://core.ac.uk/download/143867203.pdf) · [NOAA GEFS verification](https://polar.ncep.noaa.gov/waves/validation/gefsv12_retro/buoys) · [Sofar Spotter](https://sofarocean.com/products/spotter/solutions/spotter)
- Patents: [US 10,852,134](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10852134) · [US 11,851,146](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11851146) · [US 12,202,580](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12202580) · [US 12,656,110](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12656110) · [US 12,656,111](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12656111) · [US 11,899,163](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11899163) · [US 8,423,487](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8423487)
- Personalization apps: [Surf Prophet](https://apps.apple.com/us/app/surf-prophet/id6749921029) · [Buio](https://apps.apple.com/dk/app/buio/id912585764) · [crowdfactor](https://www.github.com/craigmulligan/crowdfactor)
