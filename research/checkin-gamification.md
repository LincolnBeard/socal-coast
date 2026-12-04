# Check-in gamification: the Foursquare pattern, surf edition

Research for [CHECKIN_GAMIFICATION_BRIEF.md](CHECKIN_GAMIFICATION_BRIEF.md), 2026-12-04. Nothing was built and no app code was touched.

Read it next to the persona concept test from this morning ([checkin-consensus-2026-12-04.md](persona-tests/checkin-consensus-2026-12-04.md)). The panel saw the gamification layer this brief was going to propose: a private logbook, a contributor level, weekly streaks and a home-break marker. They kept the logbook (4/4), cut streaks (4/4), cut the marker, and pushed the level out of v1 (only Dana wanted it). The outside record below lands in almost the same place, for different reasons. I take that as a good sign. I also didn't go looking for it.

**Evidence labels used throughout**
- **[study]**: peer-reviewed or a published dataset.
- **[company]**: the company's own numbers or claims. They're real data, but nobody audited them.
- **[press]**: contemporaneous reporting of what shipped and when. Fine for "what happened," weak for "why."
- **[commentary]**: analysts, bloggers, forum posts. Anecdote. Treat as a hint.

---

## The short version

1. **Foursquare's game drove check-ins only as long as the game was new.** Points, badges and public mayorships made the check-in the product. The company pulled them out in 2014 and called points "arbitrary and less reflective of real-world achievement." It then spent 2015 putting back softer versions after a backlash. What outlived all of it was the boring part: Swarm now sells itself as a lifelog, a private history of where you've been. It's down to roughly 94,000 monthly users, and those users stay for the history, not the badges.
2. **The successors kept mechanics that reward repetition at your own place and dropped the ones that broadcast you.** Strava added Local Legend (most efforts in 90 days, not fastest). It also switched Flyby, the feature that showed who you passed, to off by default after a safety outcry, and blurred its heatmap after it exposed military bases.
3. **Surf culture has a documented, physical immune response to anything that publishes a break.** Cameras have been vandalised, petitioned and pulled: Shipwreck Bay (NZ), Winki Pop (AU), Rincon, Windansea in 2025. Fishbrain, the closest outdoor analogue, had to retrofit three levels of spot privacy after being called a "spot burner." Any public mechanic at a break is a liability.
4. **Citizen science is the right model, not social check-ins.** eBird's heaviest contributors are the most specialised hobbyists, and they're driven by achievement and by what the data gives back to them (their own lists and maps). Quality comes from automated filters plus local human reviewers, not from points.
5. **Status for being right works only where rightness is checked by someone else and the reward is trust, not a number.** Waze gates higher editor ranks on edit quality and community review. Google Local Guides rewards volume, and it got volume, including junk. Stack Overflow's badges steer some users and leave most unmoved.
6. **Recommendation:** the v1 game is the logbook itself, plus one private readout I'm calling *the tally*: how your size calls compared with what the instruments saw. No levels, no streaks, no markers, nothing public, ever. Details, anti-gaming rules, data contract and kill criteria follow.

---

## 1. Mechanics inventory

### 1a. Foursquare and Swarm (2009 to now)

| Mechanic | Where and when | What it did to behaviour | Evidence |
|---|---|---|---|
| Points per check-in | Foursquare 2009 to 2014; removed at the Swarm split | Made every check-in feel like a score. By 2014 the company said points had become "arbitrary and less reflective of real-world achievement," which is how they explained dropping them. | [press] TNW, May 2014, quoting the company blog secondhand |
| Badges | Foursquare 2009 to 2014; came back in Swarm as ~100 "stickers" in 2015 | Drove early novelty check-ins. Commentators blame the decline on extrinsic rewards that "ultimately wore off." The badge hunt never became a lasting habit. | [press] VentureBeat 2014; [commentary] Yu-kai Chou, Centrical |
| Mayorships (most check-ins at a venue in 60 days, public) | Foursquare 2009 to 2014; frozen May 2014; back in Swarm June 2015 among **friends only**, 30-day window, one check-in per venue per day | Created the "mayorship wars," which included gaming (checking in from the couch). TechCrunch was already headlining "As Users Tire Of Mayorship Wars" before the split. When they came back, the competition was limited to friends and capped at one per day. That's an admission that the public version was farmable. | [press] TNW, Engadget, TechCrunch 2015 |
| Public leaderboard | Foursquare; came back in Swarm 2015 as a **weekly friends-only** board with coins | Competition survived only once it was shrunk to people you know. | [press] TechCrunch, Aug 2015 |
| Coins and upgraded stickers | Swarm, Aug and Dec 2015 | A currency to spend inside the game. No public outcome data. | [press] TechCrunch 2015 |
| Check-in history / lifelog | Swarm from the start; recast as the core of the app in Swarm 4.0 (2016); the product's identity since City Guide shut down in Dec 2024 | This is the part long-term users stayed for. Fast Company (2025) describes users who come back "to jog memories of their own activities from 5, 10, or 15 years ago." | [press] Engadget 2016, Fast Company 2025 |
| Scale outcome | Swarm today | Sensor Tower estimates about 94,000 monthly active users, losing an average of 38% a year since 2018. | [press] Fast Company 2025 citing Sensor Tower (third-party estimate) |

**What the honest postmortem says.** Foursquare never published one. The pieces line up anyway:
- the game pulled people in;
- the gaming and the novelty decay were visible by 2013;
- stripping the game in 2014 angered the core users who'd built identity around it (a change.org petition, the 2015 climb-down);
- the thing that endures is a private record.

Hamari, Koivisto and Sarsa's review of 24 empirical gamification studies [study] found effects that were real but "greatly dependent on the context" and on the users, with novelty effects flagged as a recurring caveat. Their own talks also note that *removing* gamification can drop the target behaviour below where it started. **That last point is the strongest argument for starting small.** A game you take away later costs you more than a game you never shipped.

### 1b. Successors that kept mechanics alive

| Mechanic | Where | What happened | Evidence |
|---|---|---|---|
| Segments + KOM/QOM (fastest, public) | Strava, 2009 onward | Still there, but KOMs are owned by pros and local hitters, and they reward risk on descents. Strava built a second title next to it rather than fixing it. | [press] Cycling Weekly, BikeRadar 2020 |
| Local Legend (most efforts on a segment in a rolling 90 days) | Strava, June 2020 | Rewards showing up at *your* place over and over, not winning. It changes hands often, so ordinary people can hold it. It's the direct descendant of the mayorship, minus the 2010 couch farming, because a GPS track is the proof. | [press] DC Rainmaker, Cycling Weekly 2020 |
| Flyby (see who you passed) | Strava; switched to off by default Oct 2020 after a viral safety complaint | Broadcasting presence got turned off once people noticed it was a stalking tool. | [press] DC Rainmaker, Cycling Weekly 2020 |
| Global Heatmap | Strava, Jan 2018 | Revealed military bases and patrol routes from aggregate activity. Strava blurred it and gated detail behind login. **Aggregate presence data leaks even when no individual is shown.** | [press] TechCrunch, The Register 2018 |
| Streaks | Duolingo | Duolingo says users who reach a 7-day streak are 2.4x as likely to come back the next day. It added the Streak Freeze because rigid streaks punish a missed day, citing research that "slack" motivates better than strict rules. | [company] Duolingo blog. Correlational, self-reported. |
| Badges (venue, style, holiday) | Untappd | Badges are still the backbone. Untappd quietly retires old ones (2021). One beer writer notes most users are "just recording the beers they've drunk": the log again. | [company] Untappd blog; [commentary] Beer Nouveau 2024 |

**What survived a decade:** repetition at your own place (Local Legend, Swarm mayorships among friends), a private history (Swarm lifelog, Untappd's log), and streaks *with forgiveness built in*.
**What got quietly dropped or defaulted off:** points without meaning, public "who's here" (Flyby), aggregate maps of where people go (heatmap), global leaderboards.

### 1c. Surf and outdoor analogues

| Mechanic | Where | What happened | Evidence |
|---|---|---|---|
| Session log (watch-tracked, camera clips) | Surfline Sessions, 2019 | Premium plus Apple Watch plus a cam at your break. Surfline later added a manual log (date, spot, 1 to 5 stars, times). No visible reward layer. I found no public data on usage. | [company] Surfline release notes; [press] Gear Patrol, Engadget 2019 |
| Catch log with location privacy | Fishbrain | Launched without privacy options and earned the "spot burner" label. It now offers per-catch Share Exact Spot / Share Water / Secret Spot, plus private waypoints (2020) and a "100% location privacy" Pro logbook. Their blog post about it is literally titled "Fishbrain: The 'spot burner' app?". | [company] Fishbrain help centre and blog |
| Checklists + personal lists | eBird | Rosenblatt et al. 2022 [study]: survey linked to submissions, n = 28,926. The most specialised birders contribute the most. Achievement motivation predicts more checklists. Appreciation motivation doesn't. Wiggins 2011 [study]: birders change their practice to fit eBird because it pays them back with "checklists and graphs and maps." | [study] |
| Review network | eBird | Automated regional filters flag about 4 to 5% of records. Over a thousand volunteer local reviewers check them. Records are never edited, only validated or not, and the history is kept. About 57% of reviewed records are validated. | [company] eBird support; Zenodo BISS paper |
| Research Grade | iNaturalist | An observation becomes research grade when at least two IDs exist and more than 2/3 agree. It can lose the status if later IDs disagree. iNaturalist's own test found about 1% of research-grade records wrong. | [study] / [company] |
| Participation shape | Citizen science generally | The 90-9-1 skew shows up in citizen science too. Grady et al. found casual and heavy contributors' data equally valuable, and in some cases complementary. | [commentary] SciAm; [study] Florida Museum / Grady |

I couldn't find any surf app with a durable reward layer on session logging. Dawn Patrol and the small surf-log apps turned up nothing citable on retention. **That gap is the finding:** nobody has shown that gamified surf logging lasts, and the one big player (Surfline) ships a plain log.

### 1d. The surf-culture constraint

This is the strongest evidence in the whole brief, and it's consistent.

- **Shipwreck Bay, Ahipara, NZ (2016):** a subscriber cam was vandalised 20 ft up, the property owner who hosted it was threatened, and the operator took it down to avoid a "dangerous" escalation. [press] NZ Herald, Newstalk ZB
- **Winki Pop, Victoria, AU:** a removal petition with 2,500+ signatures, and the shire investigated the private camera. [press] The Inertia
- **Rincon, CA:** a petition asking Surfline to remove the cam. [primary] change.org
- **Windansea, San Diego (2025):** a petition against a Surfline cam installed in April 2025 without community input. [primary] change.org
- **Australian Privacy Foundation surf-cam report (2023)** treats surf cams as a surveillance issue in its own right. [commentary/advocacy]
- **Lunada Bay / Palos Verdes:** the canonical case of localism enforced physically. Not about tech, but it shows how far the defence goes. [press] CBS LA, Stab

No surf source documents an app dying specifically from spot-burning. Fishbrain is the nearest case: an app that had to rebuild around privacy after the label stuck. The persona panel produced the mechanism directly. Milo said he'd answer "Packed Zoo" every time to protect his break, and Dana said "crowd forecasts burn breaks." Those are personas, not people. But they agree with every real-world case above.

**Verdict on the brief's "presumed guilty" rule: upheld.** Nothing in the record acquits a public presence, ranking or live-crowd mechanic at a surf break. Strava's heatmap adds a second count: even aggregate, anonymous presence data leaks.

### 1e. Accuracy as the reward

| System | Reward for | What happened | Evidence |
|---|---|---|---|
| Google Local Guides | Volume (10 pts a review, +10 over 200 chars, 1 pt a rating; level 4 at 250 pts) | Lots of contributions, plenty of them low quality. Google reports removing hundreds of millions of fake or policy-violating reviews a year. Points for removed content get clawed back. **Paying for frequency buys frequency.** | [company] Google help and transparency report; [commentary] Search Engine Land |
| Waze map editors | L1 to L3 mostly edit count; **L4+ gated on quality, mentoring and community review** | A poor record blocks promotion "despite having more than the required edit count." Status equals trust to edit more of the map. | [company/community] Waze wiki and forum |
| Stack Overflow | Votes from peers; badges | Anderson et al. 2013 (WWW) [study]: badges steer some users near thresholds. A 2021 follow-up says the steering doesn't hold for much of the population. Voting rings are a known fraud type, and Sami et al. found 60 to 80% of flagged accounts later had reputation removed. | [study] |
| eBird | Nothing explicit; reviewers are volunteers picked for local expertise | Quality through review, not reward. Reviewers give observers feedback. | [company] |
| iNaturalist | Agreement (research grade) | Agreement among independent identifiers works as a quality signal, and status can be lost. | [study/company] |

**The pattern.** Where the reward is a counter, you get counted things. Where the reward is *being trusted*, and someone else checks you, quality holds. In every working case, "right" is decided by an outside check (reviewers, instruments, independent identifiers), never by the contributor.

**What it means for us.** SoCal Coast has an outside check most apps don't: buoys, CDIP nearshore model values, county samples, the archive. Size can be graded. Water can be partly graded, against county samples and against other reporters. A crowd answer can't be graded by anything.

---

## 2. Transfer table

| Mechanic | Relay into a surf ground-truth check-in? | Form | Why |
|---|---|---|---|
| Check-in as the core act | **Kept** | Manual from the spot page (C), with a same-day card when a location is already known (B) | The persona panel's verdict. It's also the only trigger whose privacy claim people believe. |
| Points | **Dropped** | n/a | Foursquare's own reason: arbitrary. Local Guides: buys volume, not truth. |
| Badges / stickers | **Dropped** | n/a | Novelty decay. And a badge for "10 Salt Creek check-ins" is a little map of where you surf. |
| Mayorship / Local Legend | **Inverted to private, then mostly dropped** | At most a private count in the logbook ("12 sessions at Doheny this season"). No title, no marker. | Every public version is a presence broadcast. The panel found the private "regular" marker meaningless (Milo "cringe," Marcus "means nothing"). The count is just a logbook fact. |
| Leaderboard (any scope) | **Dropped** | n/a | Ranks people at a break. Even friends-only boards fail the presumed-guilty test once screenshots leave the app. |
| Streaks | **Dropped for v1** | If ever: monthly, with freezes, private | The ocean breaks streaks (Milo). Duolingo itself had to add slack. 4/4 panel no. |
| Lifelog / history | **Kept, and it's the centre** | On-device logbook: date, break, what we called, what you said, what the instruments saw | The only Foursquare mechanic with a decade of survival behind it. 4/4 panel yes. |
| Flyby / who's here / live crowd | **Dropped, permanently** | n/a | Strava turned it off by default. Surf cams get vandalised for less. |
| Heatmap / aggregate presence | **Dropped, permanently** | Not even "N reports this week at X" in public | Strava 2018: aggregates leak. A count of check-ins per break is a crowd proxy. |
| Accuracy status (Waze, eBird reviewer) | **Kept in form, private** | "The tally": your size calls vs the instruments, shown only to you | Status for being right is the one reward that serves the dataset. Private, because the panel found a public level unwanted (3/4) and because public accuracy invites farming. |
| Research-grade agreement (iNaturalist) | **Kept, server-side only** | Reports gain weight in the archive when they agree with instruments or other reporters | It's a data rule, not a game. Users never see other people's reports. |
| Reviewer feedback (eBird) | **Kept, automated** | The logbook shows what the buoy and county saw next to your answer | eBird's payback to contributors is feedback on their own data. That's free to build here. |
| Coins / currency | **Dropped** | n/a | Nothing to spend them on, and it would be noise. |
| Friends / social graph | **Dropped** | n/a | No accounts (logged-out forever), and a friend graph is a who-surfs-with-whom map. |

---

## 3. The v1 proposal

**Name of the loop: Log, then Learn.** You log a session, and later the app tells you how your read compared with the instruments. Over a season you build a private record of your own surfing and your own eye.

### What the user does
1. Opens a spot, taps "Surfing here? Check in when you get out" (C). Or sees the same-day card on next open (B, only with a location already granted).
2. Answers Q1 with the call shown ("We said: Pick your window, 2 to 3 ft, 6 AM. Better than that / About right / Worse than that"). **One tap is a complete check-in.**
3. Optionally answers size (ordered small to big, with feet) and water (multi-select, "Looked normal" first).
4. Optionally opts in to the 48-hour follow-up (off by default).

### What they get, right away
- The entry in their logbook, on the device.
- A one-line receipt showing exactly what was sent (Dana's trust fix, panel #14).

### What they get, later (the payoff that compounds)
- **Within a day:** the entry fills in what the buoy and the CDIP nearshore model actually read for that break and hour. "You said waist to chest. Nearshore model: 2.6 ft. Buoy: 3.1 ft at 13 s."
- **Over a season, *the tally*:** a private, plain-language readout of your size calls. "This season, 14 of your 18 size calls landed in the same band as the nearshore model." Shown only after at least 5 graded calls, so early luck doesn't read as a verdict on you.
- **The season page:** sessions logged, breaks, a simple month strip. Marcus's "you surfed 19 times this year." Ray's truck notebook.

### What compounds
The logbook. It gets more valuable the longer you keep it, and it's yours. That's the Swarm lesson. Nothing depends on coming back on a schedule.

### Levels or markers
**None in v1.** The tally is a sentence, not a rank. If a season of logbook use shows people opening the tally, a level can be tested on top (see kill criteria, the reverse case). That's the panel's position too, and it costs Dana nothing now, because the tally gives her the substance she asked for.

### What is NEVER public
Rule, then the failure it guards against:

| Never public | Guards against |
|---|---|
| Any individual check-in, at any delay | Presence broadcast; spot burning (surf cams, Fishbrain) |
| Any count of check-ins per break, per day or per season, including "N surfers reported" | Aggregate presence leaking as a crowd proxy (Strava heatmap) |
| Any crowd answer (and we don't ask one) | Poisoned data from protective locals; crowding (panel, Milo and Dana) |
| The tally, the logbook, any score about a person | Status competition, farming for rank (Local Guides, mayorship wars) |
| Water clarity reports as a water verdict | Clarity mistaken for safety (Dana's sinus case). Clarity goes into the model as graded input, never onto the Water block. |
| Health answers, at any aggregation, until there's a reviewed method with minimum cell sizes | Re-identification at small breaks (spot + hour + device ID, Dana) |

### Anti-gaming rules
A check-in you can grade can be farmed. With nothing public, there's little *reason* to farm, since you'd only be lying to yourself. But the dataset can still be poisoned, by bored taps, by protective locals, or by one device spamming. So the design watches the data, not the person.

1. **One check-in per break per local day per device**, editable until midnight. (Swarm's fix for the mayorship farm: one per venue per day.) Edits replace, they don't add.
2. **Time plausibility.** The session hour has to be in the past and within 24 hours. B's card expires the next morning (panel #9).
3. **The tally grades only what instruments can check**, and only in bands: size against CDIP nearshore at that break and hour when available, and the buoy otherwise, with a tolerance of one band. Water is never graded for the user. Graded water would turn the logbook into a water verdict.
4. **Grading is shown after submit, never before.** The size question doesn't show the buoy reading. Otherwise people copy the instrument and the tally measures copying. (Q1 shows our call. That's the thing being graded, and the panel showed people can't answer without it.)
5. **Server-side weighting, never shown:** a report's weight in the archive rises when it agrees with the instruments or with other independent reports for the same break and hour (iNaturalist's agreement rule, eBird's filters). A device that has answered "About right" to every one of 15+ calls gets down-weighted on Q1. Zero variance is the signature of a default tap (panel finding #1). So does a device whose size answers sit two or more bands off the instruments at a high rate.
6. **Outlier flags, eBird-style.** An answer far outside what the buoy allows ("Overhead+" on a 1 ft day) is kept but flagged. It's never deleted, and the record's history is kept (eBird practice). The flagging rules get written down and dated in `research/scoring-rules.md` before they're applied, the same way scoring is pre-registered.
7. **Nothing to win means nothing to buy.** No external reward of any kind: no merch, no prizes, no unlockable features. The Arnold study paid $20 per four surveys and that works for a funded cohort. Paying here would invite farming and change who answers.

---

## 4. The data contract

The game serves the dataset. It may only use what the dataset already needs, and it may never make an optional answer feel required.

### The game is allowed to need

| Field | Required? | Why the dataset needs it |
|---|---|---|
| Break (self-selected; in B, confirmed by the user with "Somewhere else" / "Didn't surf") | Required | Every graded comparison is per break |
| Local date + hour bucket | Required | Matches buoy, CDIP and archive rows |
| Q1, call vs reality (with the call shown, and the call's verdict, size and hour stored with the record) | Required | Feeds Rule 4 verdict calibration in the archive |
| Q2, size band | Optional | Grades our size calls; the tally's only input |
| Q4, water (multi-select) | Optional | Graded input to the runoff outlook's live scoring. Never displayed as a verdict. |
| Random device ID | Implicit | Needed for one-per-day and for weighting. Disclosed in plain words: "A random ID on your phone links your answers. No name, no account." |

### The game must never demand
- **A crowd answer.** Not asked, ever (panel, and section 1d).
- **GPS coordinates on the wire.** B uses the location the app already reads to *suggest* a break on the device. Only the break name is sent.
- **An account.** Accounts are optional forever (Phase 3 rule).
- **Free text or photos in v1.** Both carry identity and location metadata we'd have to scrub.
- **Any optional field in exchange for progress.** A one-tap check-in fills the logbook exactly as much as a full one. The tally can only grade calls with a size answer, and it says so plainly ("add size to see how your eye compares"). That's the one nudge allowed, and it's informational, not a reward.
- **Age, board, skill, gender, home location.** Not needed for any graded comparison.

### The 48-hour health follow-up

**What the closest study learned.** Arnold et al. 2017 [study] is the San Diego surfer cohort, the most directly relevant work there is.
- **Who:** 654 surfers over two winters, recruited at the beach and through Surfline ads and Surfrider's newsletter.
- **How they asked:** a short weekly survey every Tuesday by text or email, covering the previous 7 days. Exposure and illness were asked in separate modules on purpose, "to inhibit systematic reporting bias."
- **What they asked about:** plain symptom labels (diarrhea, sinus pain or infection, earache or infection, infected wound, eye infection, rash, fever).
- **What they paid:** a $20 gift certificate per 4 weekly surveys completed.
- **How long people stayed:** mean follow-up was 51 days. Missed weeks were dropped from the analysis. The paper doesn't report a completion rate.
- **What they found:** wet-weather exposure raised earache or infection about 3.3x and infected wounds about 5x against no exposure. GI was elevated but its interval crosses 1. They name self-report bias directly: surfers who over-report illness after exposure push results away from the null.

**Broader compliance record** [study]: in paid ecological momentary assessment studies, pooled compliance runs about 75 to 82%. Incentives are the one factor consistently linked to higher compliance. The number of prompts per day mostly isn't. **Inference, not data:** an unpaid, anonymous, next-open prompt will run well below that. Plan for a minority of opt-ins answering, and design so the ones who do answer aren't only the sick ones.

**What that means for our ping:**
1. **Off by default, with one plain reason line** (panel #3). Consent you didn't notice giving is worse than no data.
2. **Lead with a one-tap "Feeling fine?"** The "fine" answers are the denominator, and without them the data is just a list of sick people. Arnold's own bias warning is exactly this.
3. **Ask about the symptom window, not the session.** The follow-up never repeats the user's water answer back to them (Arnold's separate-modules design). Showing "you said it smelled bad" would prime a symptom report.
4. **Plain symptom words:** ear, sinus, stomach, skin, eyes, a cut that got infected. Never "GI."
5. **Delivered on next open within 24 to 96 hours of the session, not by push.** No second permission. If the user doesn't open the app in that window, the follow-up quietly expires. Don't nag.
6. **The answer never enters the game.** No tally, no logbook flourish for answering. Rewarding health answers would skew who gives them. The logbook may show "you answered the follow-up" as a plain fact, nothing more.
7. **Minors (panel #18) is Kevin's decision, and it blocks this.** Options: an 18+ confirmation on the opt-in (Arnold required 18+), or no health follow-up until that's settled. I'd ship the 18+ line. It's the simplest honest answer, and it matches the only comparable study.

---

## 5. Kill criteria

One season means the coming wet season, **Dec 2026 to Apr 2027**, or the first full wet season after the check-in ships if it ships later. Write these into the repo with a date *before* launch, the same way `research/scoring-rules.md` was pre-registered. Then nobody (me included) gets to move the goalposts in April.

**What we can measure without new tracking.** Only from the check-in records themselves (device ID, break, hour, answers). Measuring logbook or tally opens would need a new anonymous counter. That's a lockdown-adjacent change, so it needs Kevin's say before launch, not after. If he says no, criteria 2 and 5 below drop out, and that's fine.

**Baseline:** the current "Was it?" tap's records in `data/feedback/` from now until the check-in ships. Repeat rate per device, and the share of "Right."

**Strip the game layer back to the plain tap if, after the season:**
1. **No repeat lift.** The share of check-in devices with 3+ check-ins is not higher than the plain tap's share at the same point in its life. The logbook exists to bring people back. If it doesn't, it's decoration.
2. **The payback isn't looked at.** (Needs the counter.) Under a quarter of devices with 5+ graded calls ever open the tally.
3. **The game made the data worse.**
   - Optional-question completion (size, water) drops compared with the first month. That suggests people learned that one tap counts the same, and the logbook didn't make the rest feel worth it.
   - Or the "About right" share on Q1 exceeds the plain tap's baseline by 10+ points.
4. **Gaming shows up despite nothing to win.** More than 10% of check-ins come from down-weighted devices (zero variance, or persistently off-instrument). That would mean the sheet is being tapped through, and a game on top of it only hides that.
5. **Health follow-up fails on its own terms.** Fewer than 30% of opt-ins answer any follow-up, or fewer than half of the answers are "fine." That smells like sick-only response, and the data can't support the outlook. This kills the follow-up, not the logbook. They're judged separately.
6. **Immediate, no season needed:** any credible report that something from the check-in exposed a person or a break. A screenshot of a logbook used to out a spot counts. Fix or pull the same week.

**The reverse case, so this isn't only a kill list.** If after the season more than half of the devices that reached 5 graded calls open the tally more than once, that's the evidence to *test* a private level (Dana's want). Same rules: private, graded on being right, never on frequency.

These thresholds are my judgment, not derived from any study. Their job is to be written down first. Kevin should adjust them before launch if they feel wrong. Afterwards is too late.

---

## Where the record is thin

- **No Foursquare postmortem with numbers exists.** The volume story is assembled from press, and the "why" is commentary.
- **The Duolingo streak figures are company claims, and correlational.**
- **No surf-app retention data exists publicly.** The case against public mechanics at breaks rests on camera fights and one fishing app, all well documented but none of them a controlled result.
- **Arnold et al. report no survey completion rate.** The 75 to 82% compliance figures come from paid EMA research, not unpaid apps.
- **Anderson et al. (badges steering behaviour) I know only through papers citing it.** I didn't read the original.

---

## Sources

Foursquare / Swarm
- TNW, "Ahead of Swarm's release, Foursquare freezes mayors" (May 2014): https://thenextweb.com/news/ahead-swarms-release-next-week-foursquare-freezes-mayors-time-loses-ousting-option
- TNW, "RIP Foursquare check-in points" (May 2014): https://thenextweb.com/news/rip-foursquare-checkin-points
- VentureBeat, "Foursquare's new Swarm app means the death of badges, mayors": https://venturebeat.com/ai/foursquares-new-swarm-app-means-the-death-of-badges-mayors/
- Next Conference, "The de-gamification of Foursquare" (2014): https://nextconf.eu/2014/08/the-de-gamification-of-foursquare/
- TechCrunch, "As Users Tire Of Mayorship Wars…": https://techcrunch.com/?p=814121
- change.org petition to restore points, badges, mayorships: https://www.change.org/p/foursquare-restore-check-in-points-badges-and-mayorships-to-foursquare
- TNW, "Foursquare finally relents, mayorships are coming back in Swarm" (May 2015): https://thenextweb.com/news/foursquare-finally-relents-mayorships-are-coming-back-in-swarm
- Engadget, "Foursquare is bringing mayorships back for Swarm" (2015): https://www.engadget.com/2015-05-05-foursquare-swarm-mayorships.html
- TechCrunch, "Swarm gets back into the game with leaderboards" (Aug 2015): https://techcrunch.com/2015/08/20/swarm-gets-back-into-the-game-with-leaderboards/amp/
- TechCrunch, "Swarm now lets you spend those coins on upgraded stickers" (Dec 2015): https://techcrunch.com/2015/12/09/swarm-now-lets-you-spend-those-coins-on-upgraded-stickers
- Engadget, "Swarm turns your check-in history into a detailed lifelog" (2016): https://www.engadget.com/2016-03-24-swarm-4-0.html
- Engadget, Foursquare killing City Guide to focus on Swarm (2024): https://www.engadget.com/social-media/foursquare-is-killing-its-city-guide-app-to-focus-on-the-check-in-app-swarm-191054153.html
- Fast Company on Swarm (2025, Sensor Tower MAU estimate): https://www.fastcompany.com/91628350/foursquare-swarm-infillion
- Yu-kai Chou, "Why Foursquare failed": https://yukaichou.com/gamification-examples/why-foursquare-failed/
- Centrical, "What Foursquare's evolution can teach us": https://centrical.com/what-foursquares-evolution-can-teach-us-about-enterprise-gamification/

Gamification research
- Hamari, Koivisto, Sarsa, "Does Gamification Work?" HICSS 2014: https://www.lescahiersdelinnovation.com/wp-content/uploads/2019/06/2014-hamari_et_al-does_gamification_work.pdf
- Gamification Research Network summary: https://gamification-research.org/2013/09/does-gamification-work-a-look-into-research/

Strava, Duolingo, Untappd
- DC Rainmaker, Strava Local Legends (2020): https://dcrainmaker.com/2020/06/strava-legends-feature.html
- Cycling Weekly, Local Legends: https://cyclingweekly.com/news/latest-news/strava-unveil-new-segment-feature-that-lets-you-a-top-leaderboards-without-being-fastest-457564
- DC Rainmaker, Strava Flyby (2020): https://dcrainmaker.com/2020/10/strava-flyby-feature.html
- Cycling Weekly, "Strava removes automatic flybys after safety concerns": https://cyclingweekly.com/news/latest-news/strava-removes-automatic-flybys-after-safety-concerns-472797
- TechCrunch, US military reviews tech use after Strava heatmap (2018): https://techcrunch.com/2018/01/29/us-military-reviewing-tech-use-after-strava-privacy-snafu
- The Register, Strava heatmap and military bases (2018): https://www.theregister.com/2018/01/29/strava_heatmap_military_base_locations/
- Duolingo, "How the Duolingo streak builds habit": https://blog.duolingo.com/how-duolingo-streak-builds-habit
- Duolingo, "Improving the streak": https://blog.duolingo.com/improving-the-streak
- Untappd, "New badges for 2021": https://untappd.com/blog/new-badges-for-2021/1213
- Beer Nouveau (Apr 2024): https://beernouveau.co.uk/2024/04/

Surf and outdoor
- Surfline release notes, "The next chapter of Sessions": https://www.surfline.com/lp/whatsnew/releases/the-next-chapter-of-sessions
- Engadget, Surfline Sessions on Apple Watch (2019): https://www.engadget.com/2019-07-31-surfline-sessions-apple-watch-hands-on.html
- Fishbrain, "Fishbrain: The 'spot burner' app?": https://fishbrain.com/blog/fishbrain/fishbrain-the-spot-burner-app
- Fishbrain help, location privacy settings: https://fishbrain.helpshift.com/hc/en/3-fishbrain---social-fishing-forecast-app/faq/398-how-can-i-manage-the-location-privacy-settings-of-my-trip
- NZ Herald, "Live camera sparks surf wars": https://www.nzherald.co.nz/nz/live-camera-sparks-surf-wars/JRJ535VNMVEWC2SIZP66BXBIIU/
- NZ Herald, property owner who hosted surf cam receives threats: https://nzherald.co.nz/nz/property-owner-who-allowed-live-camera-to-broadcast-surf-conditions-receives-threats/AQ7BTL4T7J2TF6QRCAFFXJTCKE
- Newstalk ZB, surf camera vandalised in Shipwreck Bay: https://newstalkzb.co.nz/news/surf-camera-vandalised-in-shipwreck-bay
- The Inertia, Winki Pop surf cam petition: https://www.theinertia.com/surf/winki-pop-surf-cam-sparks-debate-petition-for-removal/
- change.org, Rincon camera removal: https://www.change.org/p/surfline-we-surfers-both-local-and-worldwide-request-that-surfline-remove-the-rincon-camera
- change.org, Windansea cam: https://www.change.org/p/petition-to-oppose-the-new-windansea-cam
- Australian Privacy Foundation, surf cam report (2023): https://privacy.org.au/wp-content/uploads/2023/11/0513_SurfCam-Report_04.pdf
- CBS LA, Palos Verdes surf turf wars: https://cbsnews.com/amp/losangeles/news/hidden-camera-footage-captures-surf-turf-wars-off-palos-verdes-peninsula

Citizen science and reputation
- Rosenblatt et al. 2022, "Highly specialized recreationists contribute the most to eBird," Ornithological Applications: https://www.usgs.gov/publications/highly-specialized-recreationists-contribute-most-citizen-science-project-ebird
- Wiggins 2011, eBird practice change: https://citsci.syr.edu/sites/default/files/Wiggins2011iConference.pdf
- eBird support, data quality and review: https://support.ebird.org/support/solutions/articles/48000795278
- eBird expert reviewer network (BISS): https://zenodo.org/records/1252570/files/BISS_article_25394.pdf
- iNaturalist research grade (GBIF dataset description): https://gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7
- iNaturalist forum on the >2/3 rule: https://forum.inaturalist.org/t/2-3-identifiers-agree-but-observation-not-research-grade/4363/2
- Florida Museum, casual and heavy contributors' data equally valuable: https://www.floridamuseum.ufl.edu/science/highly-and-casually-active-citizen-scientists-contribute-equally-valuable-data/
- Scientific American guest blog, citizen science and the 1% rule: https://www.scientificamerican.com/blog/guest-blog/zen-in-the-art-of-citizen-science-apps-for-collective-discovery-and-the-1-percent-rule-of-the-web/
- Google, Local Guides points, levels and badging: https://support.google.com/maps/answer/6225851?hl=en
- Search Engine Land, "Good guides gone bad": https://searchengineland.com/good-guides-gone-bad-how-googles-local-guides-program-fails-businesses-and-consumers-326724
- Google transparency report, Maps content protections: https://transparencyreport.google.com/maps-content/protections?hl=en
- Waze forum, editing levels: https://www.waze.com/discuss/t/editing-levels/375451
- Waze forum, your rank and points: https://www.waze.com/discuss/t/your-rank-and-points/377943
- Sami et al., "Reputation Gaming in Stack Overflow": https://arxiv.org/abs/2111.07101
- Badge steering on Stack Overflow, "One Size Does Not Fit All": https://ar5iv.arxiv.org/html/2008.06125

Health follow-up
- Arnold et al. 2017, "Acute Illness Among Surfers After Exposure to Seawater in Dry- and Wet-Weather Conditions," Am J Epidemiol 186(7): https://pmc.ncbi.nlm.nih.gov/articles/PMC5860265/
- EMA compliance meta-analysis, JMIR 2021: https://jmir.org/2021/3/e17023
- EMA compliance meta-analyses (PMC): https://pmc.ncbi.nlm.nih.gov/articles/PMC9999286 , https://pmc.ncbi.nlm.nih.gov/articles/PMC6492133
