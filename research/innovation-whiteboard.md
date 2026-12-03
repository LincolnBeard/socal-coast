# SoCal Coast: innovation whiteboard

Date: 2026-12-03. Builds on `research/market-frontier-socal-coast-ip.md` (the IP report) and doesn't redo it. Where that report already sourced a claim, I cite it as "(IP report §x)" and don't re-litigate it.

How to read this. Every factual claim links to something I retrieved, here or in the IP report. If I couldn't source it, it says **[unsourced]**. Frequency and pain ratings, scores, build costs and the final calls are my judgment, and I say so.

Two things changed since the IP report. Both runoff engines now use the county's 0.20 in threshold (`docs/surf.js:262`, `server/coast.py:96`), so IP report §0 is done. And the verification archive exists with exactly one day in it (`data/archive/2026-12-03.json`). The clock has started.

**A gap in the evidence, up front.** The search tool I used can't reach reddit.com (it's blocked to the crawler). So there are no Reddit quotes here. Stab and Inertia comment threads didn't come back as text either. The complaint evidence is App Store and Trustpilot reviews, Windy's own forum, Hacker News, and surf press. That's a narrower base than the brief asked for, and it skews toward people angry enough to write a review.

---

## Phase 1. The gap: what surfers want and don't get

Frequency is how often the want shows up across the sources I could reach. Pain is how bad it sounds when it does. Both are my read, 1 to 5.

### 1.1 Paywall resentment

- **Evidence.** Surfline Premium went from $99 to $119.99 a year, with Premium+ at $149.99 ([PriceTimeline](https://pricetimeline.com/news/69)). A "Premium with ads" tier at $69.99 showed up in April 2026 ([AppPricingLab](https://apppricinglab.com/iap/apple/393782096), a crawl log, so the date is approximate). Reviewers say free accounts got capped at a few "surf checks" a week, where they used to be unlimited ([App Store](https://apps.apple.com/us/app/393782096), user reports, not Surfline's docs). Features moved up to Premium+ and people read that as another price rise for the same views ([Trustpilot DK](https://dk.trustpilot.com/review/surfline.com)). It isn't only Surfline. Windy moved its 10-day forecast behind the paywall, and its forum filled with "fully unimpressed" ([Windy Community](https://community.windy.com/topic/24068/free-items-removed?page=2), [10-day thread](https://community.windy.com/topic/24089/10-day-forecast-gone/20)). Surf Captain's free tier gets called out for intrusive ads ([JustUseApp](https://justuseapp.com/en/app/1566602258/surf-captain/reviews)). Dawn Patrol puts its forecast complications behind a subscription ([App Store](https://apps.apple.com/us/app/dawn-patrol/id1161014179)).
- **Frequency 5. Pain 3.** It's the loudest complaint everywhere, but people keep paying. Annoyed, not desperate.
- **What people do instead.** Skip the paywall (Windy's own staff point at the X button: [Windy Community](https://community.windy.com/topic/24068/free-items-removed/24)). Use free alternatives like Surf-Forecast.com or Surfnerd ([AlternativeTo](https://alternativeto.net/software/surfline)). Build their own: three Show HN surf forecasters in the last year alone, including OpenSwells (free, open source, about 5,800 spots) and QuickSwell (SoCal only) ([OpenSwells](https://news.ycombinator.com/item?id=50462415), [SwellSlots](https://news.ycombinator.com/item?id=47673771), [Ask HN](https://news.ycombinator.com/item?id=48085993)).
- **For us.** Free is a feeling, not a moat. Anyone can be free. But it's the first-30-seconds advantage: no paywall and no check counter.

### 1.2 Forecast trust and accuracy

- **Evidence.** "Wildly inaccurate to the point of being meaningless" ([Trustpilot NZ](https://nz.trustpilot.com/review/surfline.com)). "Way off" ([Trustpilot](https://nz.trustpilot.com/review/surfline.com)). A student op-ed blames LOTUS for heights that are "wildly inaccurate and possibly hazardous" and says surfers are stuck "trusting inaccurate forecasts or learning how to forecast themselves" ([Golden Gate Xpress](https://goldengatexpress.org/113424/opinion/opinion-surfline-sucks-now/)). Surfline's TrustScore is 2/5, but on only 22 reviews, mostly about billing ([Trustpilot NZ](https://nz.trustpilot.com/review/surfline.com)). The most useful line comes from Surfline's own Ben Freeston: the first red flag is a provider claiming accuracy with no measuring stick ([Surfline Labs](https://medium.com/surfline-labs/surf-forecast-accuracy-b563605f104c)). The OpenSwells author admits the global model "can misrate sheltered breaks" ([HN](https://news.ycombinator.com/item?id=50462415)). In OC that's half the coast (Newport's jetties, the Wedge, Doheny).
- **Frequency 4. Pain 4.** A bad call costs a morning, a drive, sometimes a sick day off work.
- **What people do instead.** Cross-check two or three apps, then check the cam, then check the buoy. Ask a friend who lives there **[unsourced: common practice I'm confident about but didn't find written down]**. Learn to read buoys themselves (GGX op-ed, above).
- **For us.** Nobody shows their error. That's the gap, and IP report §2.3 already argues the archive is the moat. The new point from this phase: users don't just want better forecasts. They want to know *how much to trust this one*. Those are different products.

### 1.3 Cams down, and the cam as the real truth

- **Evidence.** Cams offline "a lot of the time" ([Trustpilot](https://nz.trustpilot.com/review/surfline.com)). Even the happy reviewers say they pay for the cams, and use them to validate the forecast ([App Store](https://apps.apple.com/us/app/393782096)).
- **Frequency 4. Pain 3.**
- **What people do instead.** Drive by. Text someone.
- **For us.** We don't have cams and shouldn't try (IP report §1). But the signal matters: people pay for *ground truth*, not for forecasts. The forecast is the cheap part.

### 1.4 Wind getting the call wrong

- **Evidence.** Thin, and I want to be honest about that. I found no reviews specifically angry about wind calls. What I found is forecasters explaining why coastal wind is the hardest variable: it "can transform the same swell from unrideable to world-class" and small shifts in a low's track flip it ([Surf Captain blog](https://surfcaptain.com/blog/1/understanding-wind-condition-forecast), [Seabreeze](https://www.seabreeze.com.au/Help/Weather/Why-are-the-forecasts-so-wrong)). A South African site says wind "is often the culprit" when the forecast misses ([Wavescape](https://www.wavescape.co.za/surf/how-to-read-the-charts)). There's also a labeling problem: light onshore (5 to 10 mph) is often fine, so a forecast that calls it bad looks wrong to people who surfed it ([Yardbarker](https://www.yardbarker.com/surfing/articles/how_to_read_wind_direction/s1_17305_42883068)).
- **Frequency: [unsourced], my guess is 3. Pain 4.** The OC version: the morning glass window and when the sea breeze turns on **[unsourced; local knowledge, not something I retrieved]**. Missing it by an hour means paddling out into chop.
- **What people do instead.** Look at a flag, the trees, a live wind station. Go early by default.
- **For us.** The want is narrow and real: *when does the window close today, at this break?* That's a nowcast, not a forecast.

### 1.5 Crowds

- **Evidence.** Lowers can have "upwards of 100 people" on the peak ([Surfing Handbook](https://www.surfinghandbook.com/?p=1457)). The Inertia describes the crush on "anything even resembling a pulse of southern swell" ([Inertia](https://www.theinertia.com/?p=270213)). Surfline sells a crowd forecast, but only in Premium+, only on Smart Cams, and as a rise/fall trend rather than a headcount. Surfline itself says it reworked the crowd graphs after user feedback ([Surfline Aug 24](https://www.surfline.com/lp/whatsnew/releases/aug-24), [Shop Eat Surf](https://shop-eat-surf-outdoor.com/?p=543054)). The Inertia ran a piece asking whether smart cams are "good, bad, or downright evil" for surfing ([Inertia](https://www.theinertia.com/surf/smart-surf-cams-good-bad-downright-evil-for-surfing/)). Someone scraped Surfline cams to predict crowds as a hobby ([crowdfactor](https://www.github.com/craigmulligan/crowdfactor)).
- **Frequency 4. Pain 4.**
- **What people do instead.** Dawn patrol. Pick the less busy peak. Sit on the shoulder ([Rip Curl](https://www.ripcurl.com/us/blog/tips-for-managing-a-crowded-lineup-with-tyler-wright.html), [American Surf Magazine](https://www.americansurfmagazine.com/article/how-to-surf-trestles)).
- **For us.** This is a trap. The want is huge, and it eats itself: tell everyone where it's empty and it isn't empty anymore. Plus the only good signal is cams, which Surfline owns.

### 1.6 Water quality and getting sick

- **Evidence.** Surfrider volunteers in Huntington measured bacteria at over 40 times the state standard after a storm ([Surfrider](https://www.surfrider.org/news/bwtf-tests-capture-polluted-runoff-after-rain-in-ca)). A UC Irvine study of OC and Santa Cruz surfers logged nausea, sore throat, diarrhea and ear pain ([UCI](https://sites.ps.uci.edu/solutions/2010/07/12/is-the-ocean-making-you-sick)). Illness is highest during and right after rain and falls to near baseline after about three days ([Surfer Health Study, IP report §2.1](https://pmc.ncbi.nlm.nih.gov/articles/PMC5860265)). Health departments give the same rule everywhere: stay out 72 hours after 0.20 in ([LA County](https://lacounty.gov/2025/03/07/ocean-water-quality-rain-advisory/), [San Diego County](https://www.sandiegocounty.gov/content/dam/sdc/deh/lwqd/Beach&Bay/Brochure_English.pdf)). What do the surf apps say? I couldn't find a Surfline water-quality *feature* at all. They publish articles about surfing after rain, not a per-spot status (search returned only editorial).
- **Frequency in reviews: 1.** People don't complain about a feature they don't expect to exist. **Pain: 5** when it lands. That mismatch is the whole opportunity. Low review frequency here means nobody's asking, not that nobody cares.
- **What people do instead.** Count days in their head. Check the OCHCA page. Use Heal the Bay's Beach Report Card app (650+ beaches, grades, built around summer swimmers: [App Store](https://apps.apple.com/us/app/id472446703)) or Swim Guide, where one reviewer says a beach showed "safe" despite a high E. coli count ([App Store](https://apps.apple.com/us/app/swim-guide/id435811871?uo=4)). Or just paddle out and hope. A search summary said some Malibu surfers keep surfing through advisories, but I couldn't tie that line to a specific article I read, so treat it as **[unsourced]**. (LAist's storm piece is about the same behavior, from the other side: [LAist](https://laist.com/news/los-angeles-activities/the-ocean-isnt-safe-during-the-storm-for-those-about-to-not-surf-we-salute-you).)

### 1.7 The newer surfer who can't read a swell chart

(Internal language. Public copy never says "beginner", per CLAUDE.md.)

- **Evidence.** A Hacker News commenter starting out "got a bit lost trying to figure out the forecast and whether it was actually worth going out," and called the interfaces cluttered ([HN](https://news.ycombinator.com/item?id=49869643)). A Swellify reviewer, intermediate, says they get "overwhelmed by Surfline and all the other apps and never know how to read them" ([Swellify App Store](https://apps.apple.com/nz/app/swellify/id6470770160)). The strongest evidence is how much explainer content there is. There are dozens of "how to read a surf forecast" guides, from surf camps, magazines, Windy, even a swimwear retailer ([Carve](https://www.carvemag.com/2026/09/how-to-read-a-surf-forecast/), [Windy.app](https://windy.app/surfing-forecasts), [Rapture](https://www.rapturecamps.com/learn-to-surf/wave-knowledge/surf-forecast-basics), [SwimOutlet](https://www.swimoutlet.com/blogs/guides/how-to-read-buoy-reports)). A whole cottage industry exists because the product doesn't explain itself.
- **Frequency 3. Pain 3.** Real, but mild, and people grow out of it.
- **What people do instead.** Read a guide. Ask a friend. Go anyway and find out.
- **For us.** We already ship the answer: plain verdicts. That's a strength, not a frontier. It's also the easiest thing for anyone to copy.

### 1.8 Session tracking that lies

- **Evidence.** Dawn Patrol logged 31 waves for someone who caught 7, and the developer admits "decreased accuracy" in some cases ([App Store](https://apps.apple.com/us/app/dawn-patrol/id1161014179)). Battery warnings are on the listing.
- **Frequency 2. Pain 2.** It annoys the people who track sessions, and that's not most surfers **[unsourced]**.
- **For us.** Not our fight. But the IP report's point stands: nobody closes the loop from the session back to the forecast.

### Phase 1 summary

| Want | Freq | Pain | Today's workaround | Who serves it now |
|---|---|---|---|---|
| Free, no check counter | 5 | 3 | Skip paywall, free apps, DIY | Surf-Forecast, OpenSwells, Windy free |
| Know how much to trust today's call | 4 | 4 | Cross-check 3 apps + cam + buoy | Nobody |
| Ground truth (is it actually good) | 4 | 3 | Cam, drive-by, text a friend | Surfline cams (when up) |
| When does the wind window close | 3? | 4 | Flags, trees, go early | Partially, by everyone, badly |
| Avoid the crowd | 4 | 4 | Dawn patrol, other peak | Surfline Premium+ (trend only) |
| Is the water going to make me sick | 1 | 5 | Count days, OCHCA, Heal the Bay | County pages. Not surf apps |
| Just tell me if it's worth going | 3 | 3 | Guides, friends | Us, partly. Surf Captain, a bit |
| Accurate session data | 2 | 2 | Put up with it | Dawn Patrol, Rip Curl |

The pattern I keep seeing: **the big wants are about trust and truth, not more data.** Surfers already have too many numbers.

---

## Phase 2. The transfer: what weather, snow and outdoor apps know

### OpenSnow

- **Pattern.** A named local forecaster writes the call, in plain words, for a microregion.
- **Why it works there.** It began as Joel Gratz emailing a powder forecast to a few dozen friends in December 2007. It grew by forwarding, became ColoradoPowderForecast.com, and launched as OpenSnow about four years later ([Steamboat Pilot](https://steamboatpilot.com/news/the-steamboat-surprise-and-the-founding-of-opensnow-the-perfect-confluence-of-science-and-nature), [Colorado Sun](https://coloradosun.com/2023/03/12/opensnow-snow-reports-joel-gratz/)). Now it's about 20 local experts covering nearly 30 microregions, subscriptions are 80% of revenue, and the founders still own it ([ColoradoBiz](https://coloradobiz.com/opensnow-joel-gratz-ai-weather-forecasting/)). Base Individual is $49.99/yr ([OpenSnow support](https://support.opensnow.com/subscription/updates-to-our-subscription-plans-for-2025-2026)). About 42% of subscribers were on the family plan at one point ([OpenSnow](https://opensnow.com/news/post/opensnow-pricing-strategy-for-2024)). Powder is rare, valuable and time-critical, so a person you trust saying "tomorrow" is worth paying for.
- **Translation.** This is the closest thing to our story in any category: one region, one obsessive, one email. A "Daily Surf" note for OC, signed, written at 5:30 AM.
- **Where it breaks.** OC is surfable most days. A powder day is an event and a 3 ft combo swell isn't, so the urgency (and willingness to pay) is lower **[my judgment]**. A daily note is also a burnout machine for one person. And Surfline already has human forecasters writing for this exact coast.

### Dark Sky (and Acme Weather)

- **Pattern.** The product was one notification: "Rain starting in 12 minutes."
- **Why it works there.** It knew your exact location and pushed you before it mattered, so you didn't even need to open the app ([MacRumors](https://www.macrumors.com/2012/08/14/dark-sky-weather-app-adds-push-notifications-of-imminent-rain/), [Fast Company](https://www.fastcompany.com/91497860/acme-weather-launch-dark-sky-apple)). It was cheap ($3.99, then $2.99/yr on Android: [Engadget](https://www.engadget.com/2016-05-12-dark-sky-android-weather-app.html)). Some meteorologists called the minute-level science "fairly unscientific" ([MetaFilter](https://metafilter.com/197813/It-turns-out-you-DO-need-a-weatherman)). People loved it anyway, because it was right often enough and *specific*. The team has since launched Acme Weather, leaning on notifications again ([Gear Patrol](https://www.gearpatrol.com/tech/acme-weather-iphone-app-explained/)).
- **Translation.** Our runoff countdown is already the most Dark Sky-like thing we have. It's a clock with an end: "Water's expected clean Thursday, 3 PM." Same for wind: "Offshore at Salt Creek until about 9:40."
- **Where it breaks.** Dark Sky had radar, a dense, real-time observation of the thing it predicted. We have three rain gauges and two offshore buoys. Nothing observes wind at the break or bacteria in the water in real time. A precise time invites precise failure, and a wrong "water's clean" is a health problem, not an umbrella problem.

### Carrot Weather

- **Pattern.** Personality and deep customization as the reason to stay.
- **Why it works there.** Five personalities, from professional to "homicidal," with professional mode turning it into a normal weather app ([Carrot support](https://support.meetcarrot.com/weather)). It went free plus subscription in 2021 because "weather data is very expensive" ([MacRumors](https://www.macrumors.com/2021/01/28/carrot-weather-5-0)). Third parties guess revenue at $200K to $250K a month ([ScreensDesign](https://screensdesign.com/discover/apps/carrot-weather-alerts-radar/), unverified). Weather is a commodity, so the voice is the only thing left to differentiate.
- **Translation.** A voice for the verdicts. We already have one, quietly.
- **Where it breaks.** Snark about sewage is a bad look. A voice builds no asset: anyone can write jokes, and nothing compounds. Keep it as tone. It isn't a strategy.

### Windy

- **Pattern.** Visualization as the brand, plus selling the data underneath.
- **Why it works there.** It's bootstrapped and profitable, with third-party estimates around $3.5M revenue and 25 people ([Latka](https://getlatka.com/companies/windy.com), unverified). The founder turned down Microsoft ([CzechCrunch](https://cc.cz/microsoft-chtel-koupit-windy-com-zakladatele-seznamu-dost-je-sokovalo-ze-jsem-odmitl-rika-ivo-lukacovic/)). Windy says it makes no forecasts of its own (IP report §1). The animated map *is* the product.
- **Translation.** Our flow field map is the same move. It's what makes the first five seconds feel alive.
- **Where it breaks.** Windy wins because the map is global and the cost is spread over the whole planet. One coast of beautiful arrows isn't a business, and the surfers on Windy's own forum say its surf data is thin ([Windy Community](https://community.windy.com/topic/14460/very-limited-info-for-surfers-in-app)). So beauty gets you in the door, and that's all it does.

### AllTrails

- **Pattern.** User condition reports beat official data on the thing that changes.
- **Why it works there.** AllTrails pages stack a data team, 900+ land-manager partners and "millions of community reports," with condition tags, and an integrity team that mines reviews for "closed" and "dangerous" ([AllTrails blog](https://www.alltrails.com/blog/what-goes-into-an-alltrails-trail-page), [support](https://support.alltrails.com/hc/en-us/articles/36933535617300-Trail-Conditions)). Hikers say the reviews beat the official info on closures ([AOL](https://www.aol.com/ive-hiking-alltrails-nearly-10-122000736.html)). It had 1M paying Pro subscribers by early 2021 and raised $150M from Permira ([TechCrunch](https://techcrunch.com/2021/11/17/alltrails-raises-150m-after-covid-accelerates-peoples-interest-in-exploring-the-outdoors)). A trail is stable, and the condition is the news.
- **Translation.** Spot reports: "brown water at the river mouth," "Wedge closed to boards," "zoo."
- **Where it breaks.** Surf changes hourly, so a report goes stale by lunch. OC has 34 spots and maybe a few hundred early users (IP report §2.4, unsourced estimate), so reports will be sparse for a long time. And surfers hide spots. Hikers want company on the trail and surfers mostly don't **[unsourced but I'd bet on it]**.

### onX

- **Pattern.** A boring public dataset, stitched together well, sold as a subscription.
- **Why it works there.** Property lines and landowner names live in the paid tier: $34.99/yr for one state, $99.99 for Elite and all 50 ([onX pricing](https://www.onxmaps.com/hunt/app/pricing)). The raw data is county records. The value is that someone assembled it and put it on a map that works in the field, and getting it wrong means trespassing. There's a legal consequence, so people pay.
- **Translation.** This is the honest model for the runoff layer. OCHCA status, BeachWatch history, gauges, USGS flows, outfall locations: all public, all scattered, nobody's assembled them per break (IP report §2.1).
- **Where it breaks.** onX scales by state, and we have one county. The penalty for ignoring a runoff warning is a sick week, not a citation, so willingness to pay is lower **[my judgment]**. onX's revenue figures are third-party and conflict with each other ([SimilarWeb](https://www.similarweb.com/company/onxmaps.com)), so don't lean on them.

### Fishbrain and Strava (session data)

- **Pattern.** Logs plus conditions turn into predictions (Fishbrain), and aggregate activity gets licensed to institutions (Strava Metro).
- **Why it works there.** Fishbrain fed 3.7M logged catches plus weather and tide into a premium "Forecast" ($5.99/mo) and shares anonymized data with researchers ([TechCrunch](https://techcrunch.com/2018/03/07/fishbrain-the-fishing-app-and-social-network-raises-13-5m-series-b), [Wikipedia](https://en.wikipedia.org/wiki/Fishbrain)). Strava Metro licensed ride data to cities, but Strava's own licensing lead said it "isn't going to be a 100 million dollar business," and it may be free now ([Bicycle Retailer](https://www.bicycleretailer.com/north-america/2014/05/07/strava-license-activity-data-advocates-and-agencies), [Lincoln Institute](https://www.lincolninst.edu/app/uploads/2024/04/city-tech-lla170402.pdf)).
- **Translation.** Two pieces. Verdict feedback ("was it?") is our catch log, the label set. The opt-in "got sick?" follow-up is our Metro: aggregate data an institution (SCCWRP, OCHCA, Heal the Bay) might actually want.
- **Where it breaks.** Fishbrain needed millions of catches, and we'll have hundreds of sessions. Institutional licensing of activity data turned out to be a side business for a company with *millions* of users. And personal calibration sits in a patent minefield (IP report §2.5).

### The cross-category lesson in one line

Every winner above owns one of two things: **a trusted voice** (OpenSnow, Carrot) or **a dataset assembled where nobody else bothered** (onX, AllTrails, Fishbrain). Visualization (Windy) and precision alerts (Dark Sky) are delivery. They made the product lovable, but they're not what got bought or paid for.

---

## Phase 3. The whiteboard

Sixteen concepts. Scores are 1 to 5 and are my judgment. Max total is 25.

- **P**robability: one person can build it, and it actually works
- **U**sefulness: strength times frequency of the want (Phase 1)
- **UX**: survives a wet-hands, one-glance, 6 AM parking lot test
- **D**efensibility: what stops a funded copy
- **E**xit appeal: would Surfline, Windy, surf media, a board brand or Apple want it, and as what

| # | Concept | P | U | UX | D | E | Total | Exit as |
|---|---|---|---|---|---|---|---|---|
| 1 | **Runoff outlook per break.** Forecast when each break's water clears, not just "72 h since rain" | 4 | 4 | 5 | 4 | 4 | **21** | Feature + dataset (Surfline has nothing here) |
| 2 | **Verification archive + public scoreboard.** Daily snapshots of every public forecast, scored against buoys | 5 | 3 | 2 | 5 | 4 | **19** | Dataset (can't be backfilled) |
| 3 | **Receipts on every verdict.** "We called Salt Creek right 8 of the last 10 south-swell days" | 4 | 4 | 4 | 4 | 3 | **19** | Feature (defensibility borrowed from #2) |
| 4 | **Clean-water countdown push.** Dark Sky-style: "Water's expected clean Thu 3 PM" | 4 | 4 | 5 | 2 | 3 | **18** | Feature |
| 5 | **One-tap verdict feedback.** "Was it? Better / Right / Worse" | 5 | 2 | 5 | 3 | 3 | **18** | Dataset (labels) |
| 6 | **Daily Surf note.** OpenSnow-style signed morning call for OC | 3 | 4 | 4 | 3 | 3 | **17** | Audience + voice |
| 7 | **Got-sick diary.** Opt-in follow-up 48 h after a session in a runoff window | 2 | 3 | 3 | 5 | 4 | **17** | Dataset (unique, sensitive) |
| 8 | **Wind window nowcast.** "Offshore at Salt Creek until about 9:40" | 3 | 4 | 5 | 2 | 2 | **16** | Feature |
| 9 | Crowd self-report (empty / workable / zoo) | 3 | 4 | 4 | 2 | 2 | 15 | Feature |
| 10 | Watch complication / lock-screen verdict | 4 | 3 | 5 | 1 | 2 | 15 | Feature |
| 11 | Newer-surfer translator (decode the chart) | 5 | 3 | 4 | 1 | 1 | 14 | Nothing |
| 12 | Own a Spotter buoy at one break | 2 | 3 | 2 | 4 | 3 | 14 | Dataset |
| 13 | Personal calibration (learns your thresholds) | 3 | 3 | 4 | 2 | 2 | 14 | Feature |
| 14 | AllTrails-style spot condition reports | 2 | 3 | 3 | 3 | 2 | 13 | Dataset (if it ever fills) |
| 15 | Runoff layer licensed B2B (onX model, to cities/lifeguards) | 2 | 2 | 1 | 3 | 3 | 11 | Data |
| 16 | Carrot-style personality voice | 5 | 1 | 3 | 1 | 1 | 11 | Nothing |

### The bottom half, killed

- **9. Crowd self-report.** It's the biggest want on the board, and I'm still killing it. Reports go stale in an hour. With a few hundred users across 34 spots, most spots will have no report most mornings. Success fills the empty spot you just told everyone about. And Surfline already ships a cam-based version. More on this in Phase 4.
- **10. Watch / lock-screen.** Good delivery, zero defensibility. Build it later as a surface for #1 and #3. As a concept on its own, it's dead.
- **11. Newer-surfer translator.** We already ship plain verdicts. That's table stakes now, not a frontier, and anyone can write plain English.
- **12. Own Spotter buoy.** The only nearshore truth we'd own (IP report §2.4). But it's ~$6,600 plus a permit process I couldn't source, plus maintenance by one person in winter swell. Revisit if there's grant money.
- **13. Personal calibration.** Patent minefield (IP report §2.5), and it needs months of per-user feedback before it beats a static table. Keep collecting the data via #5, and don't build the feature.
- **14. Spot condition reports.** AllTrails' model needs stable places and millions of contributors. We have neither, and surfers hide spots.
- **15. B2B runoff licensing.** The IP report found no evidence that cities or lifeguards buy predictions (§2.6). Partner with Heal the Bay or SCCWRP for credibility, and don't build a sales motion.
- **16. Personality voice.** Copyable in an afternoon, and snark is wrong for a health feature. The current calm tone is right.

### Brief 1: Runoff outlook per break

**The want.** "Is the water going to make me sick?" Pain 5, almost never asked for, served by nobody in surf (Phase 1.6). Heal the Bay's NowCast runs April to October only, so it's off in exactly the season surfers get sick (IP report §2.1).

**The product, in two sentences.** For each of the 34 breaks, show a risk outlook that says when the water is likely to clear, based on that break's own history, nearby creek and river flow, and tide, not a flat 72 hours. It's always labeled as an outlook, never an advisory, with a link to OCHCA for the official status (the Scripps PFM posture, IP report §3.4).

**Tech and data.** Labels: BeachWatch/CEDEN FIB CSVs and OCHCA history back to 1986 (IP report §2.1). Drivers: our existing rain gauges, USGS 11075760 and 11062399 (Santa Ana) and possibly 11046530 (San Juan Creek, real-time status unconfirmed), NOAA tide 9410580. The model is per-break logistic regression or a small tree, the methods that held up best across 25 CA beaches (IP report §2.1). It runs server-side in `server/coast.py`, with the client mirrored per the parity rule. The daily archive is already collecting the OCHCA status that becomes the label set going forward.

**Cheapest two-week prototype.** The riskiest assumption is that per-break timing *differs enough from the flat 72 h rule to matter*. If every break clears in about 72 hours, the product is just the countdown we already ship. Test: download the BeachWatch CSVs. Pick three contrasting breaks: one by the Santa Ana River mouth (Huntington State Beach area), Doheny (San Juan Creek), and one away from a creek (Crystal Cove). For every storm over 0.20 in since 2010, plot hours-to-first-passing-sample. If the spread between breaks is wide (say, a day or more at the median: my threshold, not a sourced one), build it. If not, kill the model and keep the countdown. No UI, just a notebook and one chart.

**First plausible revenue.** Honestly, almost none from surfers. They'll *switch* for this, not pay for it. The first realistic money is a local sponsor whose brand fits a health feature. Hoag already runs a beach-safety program (Project Wipeout, cited in IP report §0) **[unsourced that they'd sponsor a third party]**. Second is a research partnership with SCCWRP or Heal the Bay, extending NowCast into winter. That's credibility and maybe grant money, not a check.

### Brief 2: Verification archive and public scoreboard

**The want.** "How much should I trust today's call?" (Phase 1.2), plus Freeston's own test: no measuring stick, red flag.

**The product, in two sentences.** Every day, save what every public source forecast for OC (ours, NWS SGX, Open-Meteo, CDIP MOP), then score it against what the buoys measured. Publish a monthly OC scoreboard, swell height, period and direction against NDBC 46222/46224. Surf height is labeled model-as-truth until user feedback exists (IP report §2.3).

**Tech and data.** Built: `server/collect_archive.py` writes `data/archive/<date>.json`. Missing: a scorer (a few hundred lines of Python), CDIP MOP in the snapshot (check what day one captured), and a static scoreboard page. Surfline isn't archived, deliberately, and that's correct until someone reads their terms.

**Cheapest two-week prototype.** The riskiest assumption is that *anyone outside this repo cares*. Test: after 14 days of archive (about Dec 17), score them, then write one honest page: "Two weeks of OC forecasts, scored." Include where we lost. Send it to one OC outlet and one surf-media writer. Measure it: does anyone cite it, link it or reply? Two weeks is too short for a meaningful accuracy result. That's fine, because the test is about distribution, not skill.

**First plausible revenue.** None directly. Surf media might run a recurring "who called it" piece, but they'd likely cite it for free (IP report §2.3). That's distribution, which is the actual bottleneck. Its real value shows up in Phase 4: it's the only asset on this list whose value is pure elapsed time.

### Brief 3: Receipts on every verdict

**The want.** The same trust want as Brief 2, but at the moment of decision, in the parking lot.

**The product, in two sentences.** Under each verdict, one line of track record: "Called right 8 of the last 10 days like this," scored from the archive and the feedback tap. When the record is thin or bad, it says so: "We've been wrong here on big NW swells. Check the buoy."

**Tech and data.** Needs #2 (archive and scorer) and #5 (the one-tap feedback, our only break-face truth). Join on spot plus a coarse condition bucket (swell direction band, size band). Lives in `docs/surf.js` for display. Parity doesn't apply since it's not runoff, but the bucket logic should live server-side.

**Cheapest two-week prototype.** The riskiest assumption is that *showing your error raises trust instead of lowering it*. Nobody in consumer surf does this (IP report §3.1), and there may be a reason. Test: mock two versions of the verdict sheet at 390x844, one with a receipt line and one without, using fake but plausible numbers including a bad one ("4 of 10"). Show them to 8 to 10 surfers in an actual lot at dawn (Huntington Pier, Salt Creek). Ask one question: "Which one would you trust tomorrow?" Then ship the feedback button for real either way, because the receipts need its data.

**First plausible revenue.** None directly. It's retention and the trust that sells #1.

**Honesty note.** Two of the top three are the same engine (archive plus feedback) seen from two sides. That's not a scoring accident. It's the finding: in this market, *the ability to prove you were right* is scarcer than the ability to forecast.

---

## Phase 4. The exit

### What deals in this space have actually looked like

| Deal | Year | Price | What the buyer paid for | What happened to the product |
|---|---|---|---|---|
| Magicseaweed → Surfline | 2017 | Undisclosed, bought from SurfStitch's administrators ([Swellnet](https://swellnet.com/news/swellnet-dispatch/2017/09/19/surfstitch-sell-magicseaweed-surfline)) | **Audience and brand.** Surfline's CEO: "a good brand and a product that has amassed quite a large audience" ([Shop Eat Surf](https://shop-eat-surf.com/?p=23598)) | Run as a separate brand, then shut down. The app now redirects to Surfline ([Stab](https://stabmag.com/elsewhere/breaking-magicseaweed-is-no-longer-with-us/)) |
| Coastalwatch → Surfline | 2019 | Undisclosed ([Shop Eat Surf](https://www.shop-eat-surf.com/2019/07/surfline-acquires-coastalwatch-in-australia)) | **Cams and a regional audience.** 100+ Australian cams, brand, apps. Plan: fold the back end into one platform | Brand kept, back end merged |
| Eyeball Surfcheck → Surfline (merger) | 2016 | Undisclosed ([PR Newswire](https://www.prnewswire.com/news-releases/surfline-merges-with-eyeball-surfcheck-expanding-coverage-and-enhancing-the-experience-for-uk-surfers-with-new-hd-surf-cameras-and-expert-17-day-forecasts-300263925.html)) | **UK cams and coverage** | Merged |
| Surfline ← TCG (Chernin) | 2020 | $30M investment ([Axios](https://www.axios.com/2020/12/01/chernin-group-surfline-investment)) | **Subscription media business.** Most of it went to tech | Surfline also owns Buoyweather and FishTrack ([Wikipedia](https://en.wikipedia.org/wiki/Surfline)) |
| Dark Sky → Apple | 2020 | Undisclosed ([TechCrunch](https://techcrunch.com/?p=1968231)) | **Team and tech for a platform feature.** Not the audience: Apple killed Android | Android shut June 2020. API shut March 2023 ([AppleInsider](https://appleinsider.com/inside/dark-sky)). Replaced by WeatherKit and Apple Weather |
| Fatmap → Strava | 2023 | Undisclosed | **Tech (3D mapping)** | Shut down Oct 2024, ~20 months later. Features folded into Premium. Users petitioned ([TechCrunch](https://techcrunch.com/2024/06/26/strava-to-shutter-3d-mapping-platform-fatmap-18-months-after-acquisition), [change.org](https://www.change.org/p/strava-do-not-delete-fatmap-backcountry-safety-at-risk)) |
| Runna, The Breakaway → Strava | 2025 | Undisclosed | **Paying subscribers and coaching.** Breakaway users upload 2x the activities ([TechCrunch](https://techcrunch.com/2025/05/22/strava-is-buying-up-athletic-training-apps-first-runna-and-now-the-breakaway)) | Runna kept standalone |
| Gaia GPS, Trailforks, MapMyFitness → Outside | 2021, 2021, 2024 | Undisclosed ([Axios](https://www.axios.com/2021/07/14/outside-media-acquires-pinkbike-cycling-trailforks), [Axios](https://www.axios.com/2024/09/03/outside-acquires-mapmyfitness-apps-under-armour)) | **Audience and mapping data** for a media roll-up | Kept as brands inside a bundle |
| The Weather Company → Francisco Partners | 2023/24 | Undisclosed; reports pointed at the ~$1B range ([AJC](https://www.ajc.com/news/business/ibm-to-sell-weather-company-assets-to-california-firm/GIAVOTM2NBAE3M32DW4YGB7JHY)) | **Consumer apps plus data business** | Still running |
| Windy ← Microsoft (offer) | n/a | Declined ([CzechCrunch](https://cc.cz/microsoft-chtel-koupit-windy-com-zakladatele-seznamu-dost-je-sokovalo-ze-jsem-odmitl-rika-ivo-lukacovic/)) | n/a | Independent, profitable |

**What buyers pay for, across all of it.** Surfline buys **cams and audiences**, then merges them. Apple buys **a team and a technique** and shuts the product off. Strava buys **engaged paying users**, and buys tech too, then kills the app when the feature is absorbed. Not one of these deals was for a forecast model. And almost every price is undisclosed, which usually means small **[my inference, not sourced]**.

### If the goal is selling to Surfline or a competitor in two to three years

Plainly: **Surfline won't buy a one-county audience.** It bought MSW and Coastalwatch for audiences in the hundreds of thousands to millions and whole countries of cams **[audience size unsourced; Surfline cites 3M+ registered users, [Wikipedia](https://en.wikipedia.org/wiki/Surfline)]**. We will never be that. So the pitch can't be "users." It has to be the one thing they don't have and would find slow or awkward to build themselves.

By late 2028 or 2029, the product should be able to prove:

1. **A dataset nobody else has.** Two to three winters of per-break OC runoff outcomes joined to our predictions, plus the verification archive from Dec 3, 2026 forward. That date is the moat. A buyer in 2029 can't recreate 2026.
2. **Published skill numbers.** For the runoff outlook: sensitivity and specificity against OCHCA results, beating the flat 72 h rule and beating persistence (the yardstick water-quality science uses, IP report §3.3). If it can't beat the 72 h rule, there's nothing to sell, and you'll know that after this first winter.
3. **Audience concentration, not size.** A meaningful share of OC's regular surfers checking weekly. I can't source how many surfers OC has. As a target that would get a buyer's attention, I'd say several thousand weekly actives, concentrated in one county **[pure judgment]**. That's an acquisition-as-feature signal, not an audience buy.
4. **A little revenue, mainly as proof.** A sponsor or a research partnership. Not because it matters to the valuation, but because it proves someone outside the app values the data.

**What it'd actually be bought as:** a feature plus a dataset plus the designer. Realistically an acqui-hire with an asset attached. Surfline would take the runoff layer national. Apple is the less likely buyer, but the Dark Sky precedent says Apple buys exactly this shape (small team, one precise technique, strong design) **[unsourced that Apple wants marine or water-quality data]**. A board brand doesn't fit **[my judgment]**. Surf media (Stab, Inertia) might want the scoreboard as content but probably can't pay much.

And the Fatmap warning applies: if it sells, expect the product to be shut and the feature absorbed. Decide now if that's OK.

**Which of the top three gets there fastest:** the **runoff outlook**, because each winter is one shot at labels and this winter has already started. The archive is necessary but slow by design, since time is the only thing that makes it valuable. Receipts can't exist until the other two do.

### The bet

**Bet on the runoff outlook, with the archive as its receipt.** It's the only concept that is high on usefulness, high on defensibility *and* in a space Surfline has shown no interest in. It also has a natural not-an-advisory posture that keeps the legal risk sane. Run the BeachWatch backtest in the next two weeks. If per-break clearing times don't spread meaningfully, it's still a great countdown, but it isn't an asset, and you should know that before spending a winter on it.

### The kill

**Kill crowd prediction, even though it's the most exciting thing on the board.** Every surfer wants it. It's the second-loudest pain after accuracy. And it fails on every axis that matters to a one-person, two-to-three-year exit. The only good signal is cameras, Surfline owns the cameras, and it already ships a crowd trend on them. Self-reports won't fill 34 spots with a few hundred users. And succeeding destroys the product: point people at the empty peak and it fills up. Surfline would never buy it from us, because they already have a better one.

---

## Sources

Phase 1
- Surfline: [App Store](https://apps.apple.com/us/app/393782096) · [Trustpilot NZ](https://nz.trustpilot.com/review/surfline.com) · [Trustpilot DK](https://dk.trustpilot.com/review/surfline.com) · [PriceTimeline](https://pricetimeline.com/news/69) · [AppPricingLab](https://apppricinglab.com/iap/apple/393782096) · [Premium+ launch](https://shop-eat-surf-outdoor.com/?p=543054) · [Aug 2024 release](https://www.surfline.com/lp/whatsnew/releases/aug-24) · [Surfline Labs accuracy](https://medium.com/surfline-labs/surf-forecast-accuracy-b563605f104c) · [Golden Gate Xpress](https://goldengatexpress.org/113424/opinion/opinion-surfline-sucks-now/)
- Windy: [Free items removed](https://community.windy.com/topic/24068/free-items-removed?page=2) · [Skip the paywall](https://community.windy.com/topic/24068/free-items-removed/24) · [10-day thread](https://community.windy.com/topic/24089/10-day-forecast-gone/20) · [Limited surf info](https://community.windy.com/topic/14460/very-limited-info-for-surfers-in-app)
- Others: [Surf Captain JustUseApp](https://justuseapp.com/en/app/1566602258/surf-captain/reviews) · [Dawn Patrol App Store](https://apps.apple.com/us/app/dawn-patrol/id1161014179) · [AlternativeTo](https://alternativeto.net/software/surfline) · [Swellify](https://apps.apple.com/nz/app/swellify/id6470770160)
- Hacker News: [OpenSwells](https://news.ycombinator.com/item?id=50462415) · [SwellSlots](https://news.ycombinator.com/item?id=47673771) · [Ask HN May 2026](https://news.ycombinator.com/item?id=48085993) · [Newer-surfer comment](https://news.ycombinator.com/item?id=49869643)
- Wind: [Surf Captain blog](https://surfcaptain.com/blog/1/understanding-wind-condition-forecast) · [Seabreeze](https://www.seabreeze.com.au/Help/Weather/Why-are-the-forecasts-so-wrong) · [Wavescape](https://www.wavescape.co.za/surf/how-to-read-the-charts) · [Yardbarker](https://www.yardbarker.com/surfing/articles/how_to_read_wind_direction/s1_17305_42883068)
- Crowds: [Surfing Handbook](https://www.surfinghandbook.com/?p=1457) · [Inertia, Lowers](https://www.theinertia.com/?p=270213) · [Inertia, smart cams](https://www.theinertia.com/surf/smart-surf-cams-good-bad-downright-evil-for-surfing/) · [crowdfactor](https://www.github.com/craigmulligan/crowdfactor) · [Rip Curl](https://www.ripcurl.com/us/blog/tips-for-managing-a-crowded-lineup-with-tyler-wright.html) · [American Surf Magazine](https://www.americansurfmagazine.com/article/how-to-surf-trestles)
- Water: [Surfrider BWTF](https://www.surfrider.org/news/bwtf-tests-capture-polluted-runoff-after-rain-in-ca) · [UCI](https://sites.ps.uci.edu/solutions/2010/07/12/is-the-ocean-making-you-sick) · [PMC5860265](https://pmc.ncbi.nlm.nih.gov/articles/PMC5860265) · [LA County](https://lacounty.gov/2025/03/07/ocean-water-quality-rain-advisory/) · [San Diego County](https://www.sandiegocounty.gov/content/dam/sdc/deh/lwqd/Beach&Bay/Brochure_English.pdf) · [LAist](https://laist.com/news/los-angeles-activities/the-ocean-isnt-safe-during-the-storm-for-those-about-to-not-surf-we-salute-you) · [Beach Report Card](https://apps.apple.com/us/app/id472446703) · [Swim Guide](https://apps.apple.com/us/app/swim-guide/id435811871?uo=4)
- Explainers: [Carve](https://www.carvemag.com/2026/09/how-to-read-a-surf-forecast/) · [Windy.app](https://windy.app/surfing-forecasts) · [Rapture](https://www.rapturecamps.com/learn-to-surf/wave-knowledge/surf-forecast-basics) · [SwimOutlet](https://www.swimoutlet.com/blogs/guides/how-to-read-buoy-reports)

Phase 2
- OpenSnow: [Steamboat Pilot](https://steamboatpilot.com/news/the-steamboat-surprise-and-the-founding-of-opensnow-the-perfect-confluence-of-science-and-nature) · [Colorado Sun](https://coloradosun.com/2023/03/12/opensnow-snow-reports-joel-gratz/) · [ColoradoBiz](https://coloradobiz.com/opensnow-joel-gratz-ai-weather-forecasting/) · [2025-26 plans](https://support.opensnow.com/subscription/updates-to-our-subscription-plans-for-2025-2026) · [2024 pricing](https://opensnow.com/news/post/opensnow-pricing-strategy-for-2024)
- Dark Sky / Acme: [MacRumors](https://www.macrumors.com/2012/08/14/dark-sky-weather-app-adds-push-notifications-of-imminent-rain/) · [Fast Company](https://www.fastcompany.com/91497860/acme-weather-launch-dark-sky-apple) · [Engadget](https://www.engadget.com/2016-05-12-dark-sky-android-weather-app.html) · [MetaFilter](https://metafilter.com/197813/It-turns-out-you-DO-need-a-weatherman) · [Gear Patrol](https://www.gearpatrol.com/tech/acme-weather-iphone-app-explained/)
- Carrot: [Support](https://support.meetcarrot.com/weather) · [MacRumors 5.0](https://www.macrumors.com/2021/01/28/carrot-weather-5-0) · [ScreensDesign](https://screensdesign.com/discover/apps/carrot-weather-alerts-radar/)
- Windy: [Latka](https://getlatka.com/companies/windy.com) · [CzechCrunch, Microsoft](https://cc.cz/microsoft-chtel-koupit-windy-com-zakladatele-seznamu-dost-je-sokovalo-ze-jsem-odmitl-rika-ivo-lukacovic/)
- AllTrails: [Trail page](https://www.alltrails.com/blog/what-goes-into-an-alltrails-trail-page) · [Trail Conditions](https://support.alltrails.com/hc/en-us/articles/36933535617300-Trail-Conditions) · [AOL](https://www.aol.com/ive-hiking-alltrails-nearly-10-122000736.html) · [TechCrunch $150M](https://techcrunch.com/2021/11/17/alltrails-raises-150m-after-covid-accelerates-peoples-interest-in-exploring-the-outdoors)
- onX: [Pricing](https://www.onxmaps.com/hunt/app/pricing) · [SimilarWeb](https://www.similarweb.com/company/onxmaps.com)
- Fishbrain / Strava: [TechCrunch](https://techcrunch.com/2018/03/07/fishbrain-the-fishing-app-and-social-network-raises-13-5m-series-b) · [Wikipedia](https://en.wikipedia.org/wiki/Fishbrain) · [Bicycle Retailer](https://www.bicycleretailer.com/north-america/2014/05/07/strava-license-activity-data-advocates-and-agencies) · [Lincoln Institute](https://www.lincolninst.edu/app/uploads/2024/04/city-tech-lla170402.pdf)

Phase 4
- [Swellnet, MSW sale](https://swellnet.com/news/swellnet-dispatch/2017/09/19/surfstitch-sell-magicseaweed-surfline) · [Shop Eat Surf, MSW](https://shop-eat-surf.com/?p=23598) · [Stab, MSW closure](https://stabmag.com/elsewhere/breaking-magicseaweed-is-no-longer-with-us/) · [Shop Eat Surf, Coastalwatch](https://www.shop-eat-surf.com/2019/07/surfline-acquires-coastalwatch-in-australia) · [PR Newswire, Eyeball](https://www.prnewswire.com/news-releases/surfline-merges-with-eyeball-surfcheck-expanding-coverage-and-enhancing-the-experience-for-uk-surfers-with-new-hd-surf-cameras-and-expert-17-day-forecasts-300263925.html) · [Axios, TCG](https://www.axios.com/2020/12/01/chernin-group-surfline-investment) · [Wikipedia, Surfline](https://en.wikipedia.org/wiki/Surfline)
- [TechCrunch, Dark Sky](https://techcrunch.com/?p=1968231) · [AppleInsider](https://appleinsider.com/inside/dark-sky) · [TechCrunch, Fatmap](https://techcrunch.com/2024/06/26/strava-to-shutter-3d-mapping-platform-fatmap-18-months-after-acquisition) · [change.org](https://www.change.org/p/strava-do-not-delete-fatmap-backcountry-safety-at-risk) · [TechCrunch, Runna/Breakaway](https://techcrunch.com/2025/05/22/strava-is-buying-up-athletic-training-apps-first-runna-and-now-the-breakaway) · [Axios, Outside](https://www.axios.com/2021/07/14/outside-media-acquires-pinkbike-cycling-trailforks) · [Axios, MapMyFitness](https://www.axios.com/2024/09/03/outside-acquires-mapmyfitness-apps-under-armour) · [AJC, Weather Company](https://www.ajc.com/news/business/ibm-to-sell-weather-company-assets-to-california-firm/GIAVOTM2NBAE3M32DW4YGB7JHY)
