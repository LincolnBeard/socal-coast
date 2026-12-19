# Waves decisions, Batch C (items 11 to 14)

Date drafted: 2026-12-18
Status: **PENDING KEVIN SIGN-OFF on every default below. Nothing in this
document is adopted, built, or claimed yet.**
Scope: Kevin approved drafting items 11 to 14 on 2026-12-18. Item 15
(monetization) was a no and is excluded. This is a docs-only draft: no code
edits, no `docs/` UI edits, no edit to `CLAUDE.md`, no push.

Sources read for this draft:

- `~/memory/topics/waves.md` (standing state and honesty limits)
- `research/swarm-review-1.md`, ranked items 6, 13, 14, the originality
  section, and "Decisions for Kevin" items 3, 5, 6, 7
- `research/scoring-rules.md`, Rule 7 and the Rules v3 restatement
  (especially clauses 5, 13, 14)
- `CLAUDE.md` at repo root

Numbering note: 11 to 14 are the Batch C item numbers. Each section names
the swarm-review item it comes from so the two numberings do not get
confused later.

## Sign-off summary (what Kevin is being asked to approve)

| Item | Recommended default | Kevin decision needed |
|---|---|---|
| 11a Face label | Headline reads "Most sets"; full estimand "reported most-sets face height"; "model estimate, uncalibrated" until Rule 7 passes | Approve exact strings, or pick an alternative in section 11 |
| 11b Interval level | 80% central predictive interval as the declared nominal level for the shadow face model | Approve 80%, or pick 50% / 90% |
| 11c Sharpness cap | Display cap 2 ft (midpoint under 5 ft) / 3 ft (midpoint 5 ft and up); over cap, degrade the display, never silently narrow the scored interval | Approve cap values and the degrade-not-truncate rule |
| 12 Swift architecture | Server-canonical only in the shipped app; personal layer parked (not built, no data collected for it), revisit triggers named | Approve canonical-plus-parked, or canonical-only-forever |
| 12b Stale water | Water state expires 3 hours after server issue (or at `valid_until`, sooner); stale never renders green | Approve 3 hours, or set another age |
| 13 Claims ban | Paste block in section 13, placed as a new "Claims discipline" section in `CLAUDE.md` after "Water honesty and feedback" | Approve paste block and placement; parent/Kevin applies the edit |
| 14 Demand test | 12 OC surfers, choice threshold 8 of 12, unprompted-return threshold 6 of 12 at a second rain event; below threshold, water-first is a values posture, not a market claim | Approve thresholds, screener, script, and recruiting |

Until Kevin signs off, the current labels and rules stand unchanged. In
particular, face output keeps the Rule 7 label "model estimate of face
height (CDIP MOP model input, uncalibrated)", and no demand, accuracy,
calibration, only, or first claim is made anywhere.

---

## 11. Face label, interval level, sharpness cap

Origin: swarm-review-1 ranked item 6 (statistic-identity face model in
shadow) and "Decisions for Kevin" item 3. The estimand is already settled
by the swarm and by Rule 7: the predictive distribution of **reported
most-sets face height**. Rule 7 truth is one person's eye on "most sets",
recorded in the check-in Q2 size band ("What size were most sets?"), and
labeled "reported size", never "observed height". What is open is only how
that statistic is named on screen, what nominal interval level the shadow
model is scored at, and how sharp a displayed range is allowed to look.
There are 0 Rule 7-matched check-ins that clear the floor today, so every
default below is a pre-registration for a shadow model, not a description
of current performance.

### 11a. Headline statistic label

**Recommended default (pending sign-off):**

- Card / headline label: **"Most sets: 3 to 4 ft"** (range values are
  illustrative formatting only).
- Full estimand, used in the spot sheet, methodology copy, scoring
  reports, and anywhere the number is explained: **"reported most-sets
  face height"**.
- Until a fit passes Rule 7 out of sample, every surface that shows the
  range also carries **"model estimate, uncalibrated"**, consistent with
  the existing Rule 7 labeling rule. The sheet-level version keeps the
  input credit: "model estimate of reported most-sets face height (CDIP
  MOP model input, uncalibrated)".
- Results are always labeled "vs reported size (check-ins)" per Rule 7.

Rationale:

- "Most sets" is the exact question the check-in asks, so the forecast
  label and the truth label name the same statistic. That identity is the
  whole point of swarm item 6; a label that drifts from the question
  reopens the statistic-identity problem in copy form.
- "Reported" in the full estimand keeps the honesty boundary visible: this
  is a prediction of what a surfer would report, not a measured wave
  height, not Hs, and not a set maximum.
- The short headline stays scannable at card size; the long form does the
  precision work where there is room.

Alternatives considered:

1. "Face height: 3 to 4 ft" alone. Rejected as the headline: it does not
   say which statistic (most sets, biggest sets, average), and it invites
   comparison against Hs-style numbers from other products as if they were
   the same quantity.
2. "Sets: 3 to 4 ft" or "Set waves". Rejected: "sets" reads as the
   biggest waves of the session, which is a different, larger statistic
   than most-sets, and Rule 7 explicitly records set height without
   scoring it because no truth measures sets.
3. "Wave height" / "Surf height". Rejected: generic, statistic-free, and
   the exact ambiguity the swarm flagged.
4. Full estimand on the card ("Reported most-sets face height: 3 to 4
   ft"). Honest but too long for card, chip, and search-row surfaces;
   kept for sheet and methodology instead.

Hard rules that hold under any label Kevin picks: never "observed height"
for check-in truth; never present the range as Hs; never drop
"uncalibrated" before a Rule 7 out-of-sample pass; the current scored
headline quantity in `CLAUDE.md` (total height at the break, rounded to
the nearest half foot) is a separate quantity and is not renamed by this
decision.

### 11b. Nominal interval level

**Recommended default (pending sign-off): 80% central predictive interval**
(10th to 90th percentile of the predictive distribution of reported
most-sets face height) as the single declared nominal level.

- Scoring follows swarm item 6: Winkler interval score at 80%, empirical
  coverage against its binomial interval, and mean width reported jointly.
  Ranked probability score is computed only from an explicit band
  probability distribution, never reverse-engineered from the interval.
- It is a **predictive interval for a reported size**, never called a
  confidence interval, and never described as "80% accurate".
- The percentage is not shown in product copy until the shadow model has
  actually been scored at that level. Before that, the range is an
  uncalibrated model estimate with no coverage claim attached. Declaring
  the nominal level now is a pre-registration act, not a performance
  claim.
- If a percentage is ever shown, the plain-language form is "likely range
  (about 4 times in 5)", with the one-miss-in-five expectation stated, so
  a miss reads as the interval working as declared rather than as a
  broken promise.

Rationale:

- 50% (interquartile) misses half the time by construction. For a
  planning number a surfer checks before driving, that miss rate reads as
  "usually wrong" and trains people to ignore the range.
- 90% or 95% at this sample scale produces intervals that span multiple
  check-in bands (bands are roughly 1 to 2 ft wide, open at the top),
  which is honest but close to useless for choosing a spot or a board,
  and coverage at 95% cannot be distinguished from 85% or 100% on any
  sample Rule 7 will see for seasons. It also collides head-on with any
  sharpness cap on larger days, which is the contradiction the swarm
  warned about.
- 80% is the conventional forecast-interval compromise: wide enough to
  mean something, narrow enough to act on, and its coverage is checkable
  sooner because misses are frequent enough to count.

Alternatives: 50% if Kevin wants the headline to be a "typical" range with
misses expected and explained; 90% if he wants the range to function as a
planning envelope and accepts multi-band widths. Either is defensible;
what is not defensible is scoring at one level and displaying at another,
or changing the level after seeing coverage. The level, once signed off,
changes only by dated amendment before the next scored period, per the
scoring-rules discipline.

### 11c. Sharpness display cap

**Recommended default (pending sign-off):**

- Displayed interval width is capped at **2.0 ft when the interval
  midpoint is under 5 ft, and 3.0 ft when the midpoint is 5 ft or up**,
  measured after rounding endpoints outward to the nearest half foot
  (rounding never narrows the interval).
- **Over-cap intervals are degraded, not truncated.** If the scored 80%
  interval is wider than the cap, the product does not silently narrow it
  to fit. It shows a coarser, band-level statement plus a wide-range flag,
  for example "Most sets: about 3 to 6 ft, wide range" or, at the top
  band, "Most sets: 6 ft and up, wide range". The exact degraded strings
  are a copy decision for Kevin at build time; the rule being signed off
  here is degrade-never-truncate.
- The archived and scored interval is always the full uncapped 80%
  interval from the face archive. The cap is a display choice only,
  scored separately if at all, and is never a promotion gate (swarm item
  6). Displayed-width statistics, if ever reported, are labeled as
  display width and never substituted for scored width.
- The cap applies to the face range only. It does not change the scored
  headline total-height number, the verdict, or the water cap.

Rationale:

- A hard truncation cap manufactures sharpness: the display would claim a
  tighter range than the model believes, coverage of the displayed range
  would fall below nominal exactly on the larger, higher-consequence
  days, and the archive would no longer match what the user saw. That
  breaks the archive-as-issued discipline the face archive was built for.
- Degrading instead keeps the uncertainty visible while still refusing
  false precision. A 1 to 4 ft "range" in small surf is not information;
  "under 3 ft, wide range" is the same honesty at the resolution the
  model actually has.
- The two-step cap roughly tracks the check-in band widths (about 1 to
  2 ft below 6 ft, open above), so the displayed range is never much
  sharper than the truth instrument can grade.

Alternatives:

1. Single absolute cap of 3.0 ft at all sizes. Simpler to explain; allows
   near-useless 3 ft-wide ranges in small surf.
2. No cap at all; always show the full interval. Maximum honesty, but
   wide ranges on uncertain days will read as the product not knowing
   anything, and there is no guard against a future model buying coverage
   with width unseen (Rule 7 already reports width beside hit rate for
   this reason).
3. Hard truncation at the cap, scored as displayed. Rejected above; listed
   so the rejection is on record.

**Item 11 sign-off needed:** exact headline and estimand strings, 80%
nominal level, cap values (2 ft / 3 ft) and the degrade-not-truncate rule.
None of this ships or is claimed before sign-off, and the shadow model
still has to pass its pre-registered gates (simulation-based calibration,
out-of-sample RPS against constant-band and persistence baselines,
coverage inside its binomial interval) before any calibrated label
replaces "uncalibrated".

---

## 12. Swift architecture: server-canonical, personal layer parked

Origin: swarm-review-1 ranked item 13 and "Decisions for Kevin" item 5.
Kevin decided Dec 5, 2026 to rebuild Waves in Swift for the App Store.
This section recommends how scoring authority is split in that build.

**Recommended default (pending Kevin call): server-canonical only in the
shipped app, with the personal layer explicitly parked.** "Parked" means
not built, not stubbed with data collection, and not promised in copy. The
only concession to a future personal layer is keeping two seams clean: the
server payload is versioned, and the on-device logbook stays separate from
canonical state. If Kevin prefers canonical-only-forever, the same build
ships; the difference is only whether the revisit triggers below exist.

Tradeoff, stated plainly: parking delays any personalization (for example
"your spots run a foot bigger than the call") by at least a season, and a
competitor could ship a personal layer first. Building it now would spend
the native build's budget on an unvalidated calibration (Rule 7 has no
publishable cell and no matched-record base to fit against), create a
second place where numbers are computed, and open privacy surface before
the canonical product has proven demand (item 14). The recommendation
takes the delay.

### 12a. Server-canonical scoring and runoff

- The server computes verdict, score, water cap, runoff state, outlook,
  and face range. The Swift client renders server values; it does not
  recompute them.
- **No third runoff engine.** The runoff engine currently exists twice
  (docs/surf.js and server/coast.py) under a parity hard rule. Swift does
  not become a third copy. The client carries no runoff thresholds, no
  outlook logic, and no scoring weights.
- Each server payload carries: engine version, issue time, `valid_until`,
  and per-source timestamps (buoy, county, gauge, model), so the client
  can render freshness honestly instead of guessing.
- Client-side computation is limited to presentation: favorites ordering,
  unit formatting, timeline selection of server-issued hours (nearest
  issued hour; no interpolated verdicts between hours), and the private
  on-device logbook and tally.
- A parameter or threshold change server-side is a new engine version,
  consistent with Rule 7 archive discipline (engine versions are separate
  sources, never pooled).

### 12b. Offline and stale water

**Recommended default (pending sign-off): water state expires 3 hours
after server issue, or at the payload `valid_until`, whichever is sooner.**

- Fresh: render as issued, with the checked-at time available in the
  water block.
- Stale: water renders **unknown**, in words: "Water: unknown, last
  checked [time]". A stale "no runoff flag" never renders as a green
  verdict, never keeps "Good to go" alive, and never lifts a cap. The
  last known state may be shown greyed and timestamped as history, clearly
  labeled last known, not current.
- Asymmetry, deliberate: if the last known state was dirty, raining,
  county-posted, or outlook-capped, the cap **stays** while stale (with
  the timestamp shown), because expiring a warning into silence is the
  unsafe direction. Staleness can only remove reassurance, never remove a
  warning. Only a fresh server payload can clear a cap.
- No fourth verdict label is invented for staleness. The three verdict
  labels stay exactly "Good to go", "Pick your window", "Skip it"; a
  stale-water spot simply cannot present "Good to go" on water grounds,
  and the stale banner explains why. If Kevin wants an explicit
  "check before you go" state, that is a separate copy decision.
- Water copy rules are unchanged offline: never "clean", "safe", or
  "all-clear"; dry-day wording stays "No runoff flag" with the gauge
  total and 0.20 in threshold, and only while fresh.
- Pass test (from swarm item 13): airplane-mode stale test. Load fresh,
  go offline, advance past expiry: no green verdict from stale data, cap
  behavior as above, timestamps correct.

Rationale for 3 hours: rain onset and county postings move on hourly
scales, and a morning check should not still be vouching for water at
midday. Shorter (1 hour) would make the app feel broken on any commute
without signal; longer (6 to 12 hours) lets a pre-rain "no flag" outlive
the rain. Kevin can set a different age; the non-negotiable part is that
an age exists and stale never renders green.

### 12c. Personal calibration (parked layer rules, if ever unparked)

These rules are recorded now so a future unparking cannot quietly
renegotiate them. They authorize no build.

- Labeled personal, always: any personal adjustment renders beside the
  canonical value, never instead of it, with copy of the form "Your
  adjustment" next to "Waves call". The canonical number remains the
  scored, archived quantity.
- Never overrides the water cap, the outlook cap, or a county posting,
  and never changes water state, water copy, or the verdict ceiling the
  cap imposes. Personalization may move a surf-size expectation; it may
  not talk a user into dirty water.
- On-device by default. Personal calibration data (check-ins, logbook,
  tally) is never uploaded without separate, specific consent, distinct
  from check-in submission consent and from push consent. No consent, no
  upload, and the feature still works locally or not at all.
- Check-in privacy floors carry over unchanged: no individual check-ins
  public at any delay, no per-break or per-day counts, no crowd question
  ever, health answers never public, minors line on any health opt-in.
  Personal data is never used to infer or display anything about another
  person.
- Deletable: one action wipes the personal layer and its inputs from the
  device, and any consented server copy, with deletion verified the same
  way push opt-out deletion is verified below.
- Revisit triggers (both required before any build discussion): (1) a
  publishable Rule 7 cell exists, so there is a canonical baseline a
  personal layer could be evaluated against; and (2) a pre-registered
  evaluation design for the personal layer itself, with its own pass
  test, written before any fitting. Fitted parameters, if they ever
  exist, stay private under the existing lockdown rules.

### 12d. Anonymous push token privacy

Push is account-lite, not anonymous in any strong sense: an APNs token
plus a spot list is identifying in combination, and the privacy label and
copy must say so plainly rather than claiming anonymity.

Recommended defaults (pending sign-off):

- Collect the minimum: APNs token, followed spot IDs, alert preferences,
  and a coarse timezone. No name, no email, no account, no precise or
  background location, no advertising identifier, no device fingerprinting
  for identity.
- The token record is keyed by a random install ID generated on device,
  not by anything derived from the user. Spot lists are never published,
  aggregated into counts, or shown to anyone; a followed-spot list is a
  presence and habit signal and is treated with the same care as check-in
  counts.
- Transition-only alerts with hysteresis and cooldowns, so a flapping
  state yields exactly one push (swarm item 13 pass test: flap simulation
  produces one push). No geolocated push; alerts are about followed spots'
  state changes, not about where the user is.
- Lifecycle: opt-out deletes the token record and spot list server-side,
  with deletion verified, not just flagged. Records with no successful
  push and no app contact for 180 days are deleted. Token rotation
  replaces, never accumulates, records.
- No sale, no sharing for advertising, no use for calibration or demand
  measurement. Push consent is separate from check-in and personal-layer
  consent; declining push degrades nothing else.
- App Store privacy label and in-app copy describe this accurately:
  identifiers (push token) linked to followed spots, used only to send
  the alerts the user asked for. If that sentence cannot be said
  truthfully, the feature does not ship.

**Item 12 sign-off needed:** canonical-plus-parked versus
canonical-only-forever; the 3-hour stale age; push data-minimization and
180-day deletion defaults. Nothing here authorizes a build; it settles the
architecture question so the Swift build does not relitigate it mid-flight.

---

## 13. Only/first claims ban: policy text ready to paste

Origin: swarm-review-1 "Decisions for Kevin" item 6 and the originality
section. The adversary pass left exactly four narrow originality
survivors, and stated that no only, first, or transparent claim survives,
that incumbent absence claims are unverified, and that other OC water
products exist. This section turns that into a standing rule.

**Instruction: paste block only. `CLAUDE.md` is not edited by this draft.**
Recommended placement, after Kevin approves the text: a new section
titled "Claims discipline" in `CLAUDE.md`, immediately after "Water
honesty and feedback" and before "Verification archive", so it sits with
the other honesty rules. Parent/Kevin applies the edit.

Exact paste block:

```markdown
## Claims discipline (adopted [DATE OF KEVIN APPROVAL])

- No claim of uniqueness, priority, transparency, accuracy, calibration,
  or demand is made anywhere (product copy, App Store listing, README,
  portfolio, LinkedIn, press, investor or partner material, research
  summaries) without primary verification of the exact claim, its
  geography, and its date, recorded with its source before the claim is
  used. Banned without that verification, including synonyms: only,
  first, sole, unique, no one else, nobody else, best, most accurate,
  proven, validated, calibrated, transparent, surfers want, surfers
  need, demand, market, moat.
- Internal documents are not primary verification. Persona tests are
  synthetic and verify nothing about demand. Swarm reports, briefs, and
  this file verify what we built and decided, never what competitors do
  or what users want. Competitor absence is verified against the
  competitor's own current product or primary source, with the check
  date recorded; an unchecked absence is stated as unchecked or not
  stated at all.
- Accuracy claims exist only where `research/scoring-rules.md` says a
  cell is publishable, and then only with the rule, truth source, lead
  bin, sample size, and interval attached. Below a rule's minimum
  sample, the only honest statement is counts (where counts are
  publishable) or "not enough reports yet". Calibration language
  ("calibrated", "uncalibrated" dropped, any coverage percentage) is
  used only after the relevant rule's out-of-sample pass, and names the
  rule. Model-as-truth inputs (for example CDIP MOP) are never described
  as observations.
- Transparency claims must name what is public and what is not. The face
  archive is hash-committed and private with delayed coarsened reveal;
  public reproducibility of exact values is explicitly not claimed, and
  fitted parameters are private. Copy that implies otherwise is a
  claims violation, not a simplification.
- Demand claims require primary research with method and n attached
  (for example the pre-registered demand test in
  `research/DECISIONS_2026-12-18.md` section 14). Until such a result
  exists and clears its pre-registered threshold, water-first is
  described as a design posture and values choice, never as a market
  finding, moat, or evidence of demand.
- Water copy rules are unchanged and stricter: never "clean", "safe",
  or "all-clear" as assertions about water, at any break, in any
  surface.
- When a claim cannot be verified, rewrite it as posture or intent:
  "designed to", "built to", "we aim to", "our rule is". Example
  rewrites: "the only water-first surf app" becomes "Waves caps the
  surf score when water is flagged; that is a design choice". "Most
  accurate face forecast" becomes "face ranges are model estimates,
  uncalibrated, scored against reported size under Rule 7". "Surfers
  want water warnings" becomes "we are testing whether post-rain water
  state changes surfers' choices".
- A verified claim expires. Re-verify before reuse in a new surface or
  after 90 days, whichever comes first, and record the new check date.
  Quoting someone else's claim about Waves or a competitor counts as
  making the claim.
```

Notes for Kevin (not part of the paste block):

- The 90-day re-verification window and the surface list are defaults for
  sign-off; tighten or loosen as he likes, but keep an expiry, because
  competitor products change and a once-true "first" rots silently.
- The block deliberately does not ban describing what Waves does. "Caps
  the score at 20 when runoff is dirty" is a verifiable statement about
  our own product and needs no competitor check. The ban is on comparative
  and superlative claims about the world, plus accuracy, calibration, and
  demand claims about ourselves that outrun the scoring rules.
- If Kevin approves, the parent applies the paste and fills in the
  adoption date. Until then this policy is a recommendation, and the
  swarm's narrower survivors are the only originality language available:
  pre-registered rules with restatement discipline, water-first as
  posture, the statistic-identity question, and archive-as-issued
  discipline, each stated without only/first framing.

**Item 13 sign-off needed:** paste block text as written (or edits),
placement after "Water honesty and feedback", and the 90-day expiry
default.

---

## 14. Demand test pre-registration plan

Origin: swarm-review-1 ranked item 14 and "Decisions for Kevin" item 7.
No primary demand evidence exists; persona results are synthetic. This
plan is ready for Kevin to recruit from once he approves the thresholds.
It is a pre-registration: thresholds, screener, script, and stop rules are
frozen before the first recruit, and any change after that is a dated
amendment recorded with the results, never a silent edit.

### 14a. Question and posture rule

Question: among OC surfers who recently faced a post-rain surf decision,
does water-first information change what they choose, and do they come
back for it unprompted at the next rain?

**Posture rule (the point of the test):** if results fall below the
thresholds in 14d, water-first remains a values posture and design choice.
It is not described as a market claim, moat, differentiator, or evidence
of demand in any surface, per section 13. Passing the test licenses one
narrow claim with method and n attached (see 14h), nothing broader. This
test measures 12 recruited surfers' behavior; it does not estimate market
size, willingness to pay, or demand among OC surfers generally, and no
percentage-of-market language may be derived from it.

### 14b. Participants and screener

Target: **12 OC surfers** who surfed or seriously considered surfing
within 7 days after rain, recruited after a qualifying rain event (14c).
18 or older. Report results as counts out of 12, never as population
percentages.

Composition targets (recruiting aims, not analysis strata; n is too small
for subgroup claims): roughly 4 each from north, central, and south OC
home breaks; a mix of experience levels; at most 3 participants from
Kevin's direct personal network, to limit friendliness bias. Recruit
through channels where posting is permitted (shop boards, club or forum
posts with moderator permission, in-person asks). No scraping, no
purchased lists, no recruiting inside the product.

Screener (exact questions; eligibility in brackets):

1. "Are you 18 or older?" [Must be yes.]
2. "Do you surf in Orange County at least a few times a month in
   season?" [Must be yes. Record home-break region only: north, central,
   or south OC. Do not record exact home spot.]
3. "In the last 7 days, after it rained, did you surf, or seriously
   consider surfing and decide either way?" [Must be yes. Record which:
   surfed, considered and went, considered and skipped.]
4. "What did you check before deciding, if anything?" [Open text,
   recorded verbatim. This is a screening and baseline item; do not
   prompt with water, runoff, or Waves.]
5. "Are you willing to do a 20-minute interview this week, try a surf
   conditions app, and possibly be contacted once after the next rain to
   close out?" [Must be yes.]
6. "Do you know Kevin personally, or have you used Waves before?"
   [Record both. Personal-network cap of 3 applies. Prior Waves users
   are eligible but flagged; if more than 3 of the 12 are prior users,
   note it as a limitation in the report.]

Exclusions: under 18; no post-rain decision in the window; anyone Kevin
would be unable to hear a negative answer from comfortably (close
friends, family, business partners). Compensation, if any, is fixed,
disclosed up front, and not contingent on answers or on returning.

### 14c. Qualifying rain event definition

A qualifying rain event is a day on which either (a) OC Beachinfo posts a
rain-related advisory or closure affecting OC breaks, or (b) the relevant
county rain gauge records at least 0.20 in in 24 hours (the product's
existing runoff threshold, reused so the test and the product mean the
same thing by "rain"). Event dates are logged from the county posting or
gauge record, not from memory. The first qualifying event opens
recruiting and baseline interviews; the second qualifying event after a
participant's baseline opens their unprompted-return window. If the two
events blur into one multi-day storm, they count as one event; a second
event requires at least 3 consecutive days with no qualifying rain between
event end and next event start.

### 14d. Pre-registered endpoints and thresholds

Two primary endpoints. Both are decision rules fixed in advance, not
statistical tests; with n of 12 no significance or population claim is
made either way.

| Endpoint | Definition | Pass threshold | Below threshold |
|---|---|---|---|
| Choice | In the standardized choice task (14e, step 3), participant picks the water-first briefing over a surf-only briefing carrying the same surf information, for their next post-rain session | At least 8 of 12 choose water-first | 7 or fewer |
| Unprompted return | At the second qualifying rain event, participant opens Waves on their own initiative, with no reminder from Kevin, within 7 days after rain onset and in connection with a surf decision, evidenced by a participant-initiated diary entry (14f) | At least 6 of 12 return unprompted | 5 or fewer |

Outcome rules, frozen:

- **Both pass:** water-first may be described, narrowly and with method
  and n, as something this recruited group chose and returned for (exact
  licensed language in 14h). This still is not a market-size or
  willingness-to-pay claim.
- **One passes, one fails (mixed):** water-first stays a posture. The
  passing endpoint may be reported descriptively with counts; the failed
  endpoint is reported beside it, same prominence. A follow-up test may
  be proposed, with new pre-registration; thresholds from this test do
  not carry over as "close enough".
- **Both fail:** water-first is a values posture, full stop, until new
  primary evidence exists. Product copy and portfolio language are
  checked against section 13 within two weeks of closeout.
- Denominators are all 12 enrolled participants. Attrition after baseline
  counts as not returned for the return endpoint. A completers-only count
  may be reported as a secondary descriptive line, clearly labeled, and
  never replaces the primary denominator.
- Secondary descriptive items (reported as counts and verbatim reasons,
  never as pass/fail): how many mentioned water quality unprompted at
  baseline before any prompt; how many, in the scenario task, changed
  spot or timing because of a water flag; stated reasons for choice and
  return or non-return.

Why these thresholds: 8 of 12 is a two-thirds supermajority, chosen so a
bare majority of a friendly recruited sample cannot license a claim. 6 of
12 returning unprompted is a deliberately demanding bar for a behavior
with no reminder, no streak, and no notification doing the work; if half
the group comes back on their own at the second rain, that is a habit
signal worth taking seriously, and if fewer do, the honest read is that
the posture is ours, not yet theirs. Kevin may set different numbers
before recruiting starts; after the first baseline interview, they are
frozen.

### 14e. Interview and choice-task script

One baseline session, about 20 minutes, in person or video call.
Research interviews are separate from the product: nothing said here
enters the check-in system, calibration, or any product dataset, and
participants are told so.

Consent opening (read verbatim, adjust only the bracketed parts):

> "Thanks for doing this. I'm testing whether post-rain water information
> changes how surfers decide to surf. There are no right answers, and
> negative answers help me as much as positive ones. I'll take notes
> [and, with your permission, record audio so I quote you accurately].
> Your answers are reported as counts and anonymous quotes, never with
> your name, and they are not entered into the app. You can stop or skip
> anything at any time. After today I'll give you access to the app.
> I won't remind you to use it. After the next rain, once the window has
> closed, I'll contact you once to wrap up. Is that okay?"

Step 1, baseline recall (no prompting; do not mention water, runoff,
county postings, or Waves until step 3):

- "Walk me through the last time in the past week you surfed or thought
  about surfing after rain. What did you check? What did you decide?
  What almost changed your mind?"
- "Where do you usually check conditions? What do you trust or not trust
  about it?"
- Code, from the transcript, whether water quality was mentioned
  unprompted. Do not ask about it directly in this step.

Step 2, scenario task (behavioral, before any product pitch):

- Show two spot cards for a hypothetical post-rain morning, order
  counterbalanced across participants: Spot A has the better surf and a
  water flag ("runoff flag: rain in the last 72 hours, county advisory
  posted"); Spot B has slightly worse surf and no water flag. Surf
  numbers, wind, and tide are otherwise comparable, and the cards are
  labeled as hypothetical.
- Ask: "It's tomorrow morning. Where do you go, or do you skip? Talk me
  through it."
- Record choice and verbatim reasoning. Do not argue, explain the flag,
  or reveal which answer the test favors.

Step 3, choice task (primary choice endpoint):

- Show two briefing formats for the same hypothetical post-rain day with
  identical surf information: Briefing 1 is surf-only (size, wind, tide,
  verdict). Briefing 2 is water-first (same surf information, plus water
  state leading, score capped where flagged, water reason first).
  Counterbalance which is shown first; label them neutrally ("Briefing A"
  and "Briefing B"), not with product names.
- Ask: "For your next session after rain, which of these would you want
  on your phone? Why? What, if anything, would you give up to have the
  other one?"
- Record the pick and verbatim reason. A pick counts toward the endpoint
  as recorded; reasons are reported descriptively and never used to
  reclassify a pick after the fact.

Step 4, handoff and close:

- Give app access and a one-line explanation of what Waves is, now that
  baseline and tasks are done. Show where the water block lives. Do not
  ask for notifications to be enabled as part of the test; if the
  participant enables them on their own, log it, because a push-assisted
  return is not unprompted (see 14f).
- Give the diary instructions (14f) and the closeout expectation.
- Debrief in one sentence: "The thing I'm testing is whether the water
  information changes choices and brings people back after rain. Please
  don't perform for the test; use it or ignore it exactly as you
  normally would."

Prohibited in the script, at every step: any crowd question (how crowded
a spot was, is, or will be), in the interview exactly as in the product;
health questions; exact spot-and-time logging of the participant's own
sessions; leading framings ("don't you wish apps warned you about dirty
water?"); any suggestion that returning helps Kevin personally.

### 14f. Unprompted-return measurement and privacy

- Each participant gets a pseudonymous code (P01 to P12). Contact details
  live in a separate list, used only for scheduling and the single
  closeout contact, and are deleted at closeout.
- Return evidence is a participant-initiated diary entry: a short form or
  message the participant sends when they open Waves in connection with a
  post-rain decision, containing only their code, the date, and one line
  on what they decided. No tracking links, no per-participant analytics
  IDs, no location, no session spot or time beyond the date they choose
  to report.
- Kevin sends **no reminder, nudge, or check-in** between baseline and the
  close of the return window (7 days after second-event rain onset).
  Silence is the instrument. The single closeout contact happens after
  the window closes and asks whether they returned; a return first
  reported at closeout, without a diary entry inside the window, is
  recorded as "reported at closeout" and does not count toward the
  primary endpoint.
- If a participant enabled push notifications and a push preceded their
  return, the return is logged as push-assisted and does not count as
  unprompted. It is reported descriptively.
- Reporting is aggregate counts and anonymous verbatim reasons only. No
  per-break or per-day breakdowns (the same crowd-proxy logic as
  check-ins), no quotes attributed beyond code, no quote used in public
  copy without the participant's explicit permission at closeout.
- Recordings, if consented to, are deleted after transcription and
  coding. Notes carry codes, not names.

### 14g. Timeline and stop rules

Relative timeline (dates set when Kevin approves and the first qualifying
rain occurs):

| Phase | Window | Notes |
|---|---|---|
| Freeze | Before any recruiting | Kevin signs off thresholds, screener, script. This section is dated and frozen. |
| Recruit | First qualifying rain event, days 0 to 7 | Screener applied as written. Stop at 12 enrolled. |
| Baseline | Within 7 days after each participant's post-rain decision, and within 10 days of the event | Script as written; counterbalancing logged. |
| Quiet period | Baseline to second qualifying event | No contact except responses to participant-initiated messages, logged. |
| Return window | Second event rain onset to onset plus 7 days | Diary entries only; no reminders. |
| Closeout | Within 14 days after return window closes | One contact per participant; code, count, write up with deviations. |
| Hard stop | 10 weeks after last baseline, or 2027-04-30 (scoring season end), whichever is earlier | If no second qualifying event by then, the return endpoint is inconclusive, not failed. |

Stop and deviation rules:

- Recruiting stops at 12 enrolled. Replacement is allowed only for a
  participant who withdraws **before** baseline; after baseline, no
  replacements, and attrition is reported.
- If fewer than 8 baseline interviews complete within the recruit window,
  the test is inconclusive and stops. Do not lower thresholds or widen
  the screener mid-test to rescue it; a redesigned test gets a new
  pre-registration.
- No interim analysis that changes copy, thresholds, script, or product
  behavior. Kevin may look at counts for logistics (for example, diary
  entries arriving) but may not act on them until closeout; any action
  taken is logged as a deviation.
- If a product bug, wrong water state, or outage affects participants
  during the return window, pause the window clock, log the incident
  with dates, and resume when fixed. If the incident covers the whole
  window, the return endpoint is inconclusive.
- One extension is permitted only if no second qualifying event has
  occurred, declared in writing before the hard stop, extending to the
  next qualifying event or 2027-04-30, whichever is earlier. No second
  extension.
- Stop immediately, regardless of phase, if continuing would compromise
  participant privacy or safety, or if recruiting channels withdraw
  permission. Report what exists, labeled partial.

### 14h. Reporting and licensed language

Closeout report (filed in `research/`, dated): enrollment and attrition,
both endpoint counts against thresholds, secondary descriptive counts,
verbatim reasons (anonymous), deviations and incidents, and the outcome
rule that fired. All 12 participants are accounted for; no result is
reported without its denominator.

Licensed language if both endpoints pass, and only in this shape:

> "In a pre-registered test with 12 recruited Orange County surfers who
> had surfed or considered surfing within a week after rain, [X] of 12
> chose a water-first briefing over a surf-only briefing with the same
> surf information, and [Y] of 12 returned unprompted at the next rain
> event. Thresholds (8 of 12 and 6 of 12) were set before recruiting."

Anything stronger (market demand, surfers in general, willingness to pay,
moat) requires new primary evidence and a new pre-registration. If the
test is mixed, failed, or inconclusive, the report says so in its first
paragraph, and water-first language everywhere stays at posture level per
sections 13 and 14a.

**Item 14 sign-off needed:** thresholds (8 of 12 choice, 6 of 12 return),
screener and script as written, qualifying-rain definition, hard stop,
and go-ahead to recruit. Recruiting does not start before sign-off and a
qualifying rain event.

---

## Boundaries held in this draft

- No monetization content (item 15 excluded per Kevin's no).
- No invented metrics, demand figures, or fitted parameters. Every number
  above is either sourced from the files listed at the top, an existing
  product constant (0.20 in runoff threshold, score cap of 20), or a
  proposed decision default explicitly pending Kevin sign-off.
- Honesty limits preserved: face output uncalibrated until Rule 7 passes;
  water never "clean", "safe", or "all-clear"; stale water never green;
  check-in privacy floors and the no-crowd-question rule apply to the
  research interviews exactly as to the product.
- `CLAUDE.md` untouched; section 13 is a paste block for Kevin/parent to
  apply after approval. No code, UI, or push changes made or authorized
  by this document.
