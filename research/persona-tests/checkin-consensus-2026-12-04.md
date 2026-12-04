# Check-in concept test: panel consensus, 2026-12-04

Reports: [milo](checkin-milo-2026-12-04.md), [dana](checkin-dana-2026-12-04.md), [marcus](checkin-marcus-2026-12-04.md), [ray](checkin-ray-2026-12-04.md). Brief: [CHECKIN_PERSONA_BRIEF.md](../CHECKIN_PERSONA_BRIEF.md). Section numbers below (S1 to S6) match the brief's six questions: permission, prompt, sheet, health toggle, gamification, trust.

**Method notes.**
- This was a concept test. The feature doesn't exist and nothing was rendered. Each persona got the sheet copy and the three trigger storyboards as text, since the mock is an image. So nobody saw layout, type size or the toggle's actual styling. Ray's "is green on?" (S3) is a claim about toggles in general, not about this mock.
- Each persona answered for a real session from their own life at their own break (Newport, Huntington Cliffs, San Onofre, Doheny) and swapped that name into the "Salt Creek" header.
- Ray's run was read aloud by his nephew, which matches how his persona file says he got the app. He'd have been slower and stuck sooner reading it alone.
- A fact from the code that changes variant B: the app already calls `getCurrentPosition` once per session on cold open (`docs/surf.js:195`, the "Prompt once per session" block). B needs no new permission ask. It can reuse a location the app already reads, only when the user has already granted it.

## Found by all four, or three of four

**Universal defects**

1. **Q1 grades a call the sheet never shows.** (4/4, S3) Nobody remembered what the app said, so the answer is a guess, or it defaults to "Right."
   - Milo: "What WAS your call? … I tapped Right because that's the safe one. So that answer is fake, basically."
   - Dana: "I'd probably be grading Surfline's call by accident."
   - Marcus: "I don't know what you called… I'd tap Right."
   - Ray: "What call? Nobody called me." He'd leave it blank.
   - This hits the shipped feedback tap too, which already landed badly on Dec 3 (consensus #15, "Was it?").
2. **Q4 has no answer for an ordinary day, so all four picked a wrong one.** (4/4, S3) The usual winter OC water isn't on the list.
   - Milo picked Murky-Foam for "normal… greenish brown, like always."
   - Dana picked Crystal-Clean, "which overstates it."
   - Marcus picked Murky-Foam: "That's probably wrong."
   - Ray picked Crystal-Clean: "that's not right either. There's no button for 'normal.'"
   - Two personas pushing normal water toward "clean" and two pushing it toward "murky" makes Q4's raw data unusable without a "looked normal" option. This is the question that feeds the outlook model.
3. **The health toggle ends up on for people who never decided.** (4/4, S4)
   - Milo "left it on by not looking."
   - Marcus "left it on because it was on."
   - Ray won't touch "switches I don't understand."
   - Dana, the one persona who'd turn it on herself: "A health follow-up has to be opt-in."
   - The mock's default turns a consent question into a surprise 48 hours later. Milo: "That's when I find out I agreed to it."
4. **"3-Sec" overpromises.** (4/4, S3) Measured honestly: Milo 10 to 12 s (about 30 if he tried to be accurate), Dana 25 to 30 s, Marcus about 15 s, Ray a few minutes. Milo: "That's like a Google Form." Ray: "don't tell me three seconds."
5. **Variant A's "Always" permission doesn't survive.** (4/4, S1)
   - Milo, Dana and Ray refuse it at the prompt. Milo: "My mom already has me on Life360."
   - Marcus grants it without reading, then revokes it when iOS shows the background-location map: "the map has my kids' school on it."
   - No persona ends up with a working A.
6. **The sheet's header and subline don't land.** (4/4, S3)
   - Milo: "Ground truth sounds like a science class… Compounds what."
   - Dana: an eyeball estimate "is an observation," not ground truth.
   - Marcus: "Didn't read it."
   - Ray: four unknown words in one sentence (ground truth, compounds, Surfline, cams).
7. **Q2's size options are out of order and ambiguous.** (3/4, S3)
   - Flat-Ankle comes last. Milo, Dana and Ray all looked for it first.
   - Milo called the waist-plus day "a coin flip."
   - Dana: no Waist-Chest bin, "the most common OC winter day there is."
   - Ray thinks in feet: "Is two to three foot knee-waist? On me?"
   - Marcus was the only one with no trouble (knee-waist San O is unambiguous). Even so, Q2 was the best-liked question.
8. **B's "earlier" is wrong whenever the next open isn't the same day.** (3/4, S2)
   - Milo: "earlier is weird if it's the next morning."
   - Marcus: "Earlier? That was two Saturdays ago… That's not data."
   - Dana: the card should "go away by itself after a day."
9. **C is never seen at the moment it's needed.** (3/4, S2)
   - Milo: "after I surf I'm not looking at the spot page."
   - Marcus: "I'd never find it twice."
   - Dana: "The risk with C is purely that I forget."
   - Ray is the exception. He'd sit down at the kitchen table to do it on purpose.
10. **Weekly streaks punish the irregular and mean nothing to the regular.** (4/4, S5)
    - Milo: "a streak that breaks when it's flat for a week… That's the ocean's fault."
    - Marcus: "I deleted my language app."
    - Dana: "streak fatigue."
    - Ray: "Doesn't matter to me."
11. **"GI" isn't a word people know.** (3/4, S4) Milo ("What's GI"), Ray ("a soldier"), Dana (wants "ear, sinus, stomach, skin" checkboxes).

**Universal wins**

- **The private logbook.** (4/4, S5)
  - Milo: "Strava for surfing, without my mom seeing."
  - Dana wants it to show her reports against past calls.
  - Marcus: "you surfed 19 times this year."
  - Ray: "I used to keep one, in the truck."
- **C's "no ask" is the one trust claim everyone believes.** (4/4, S6)
  - Dana: "In C, I believe it, because nothing asked."
  - Ray: "What would prove it: not asking."
  - Milo: proof would be "if it worked with location off."
  - Marcus only loses trust when "my phone shows me a map," which happens only in A.
- **Q2, once ordered, is the easiest question on the sheet.** (3/4, S3) Marcus: "The one question I didn't have to think about." Ray answers it, given feet. Dana answers it, given a fifth bin.
- **Nothing public.** (4/4, S5) Every persona said no to public profiles, levels or presence. Milo's ceiling is "a screenshot" to his crew.

## Found by two

- **B has no location to work with for the occasional, phone-in-the-truck surfer.** Marcus ("At the beach I'm unloading a 9'6" and a cooler") and Ray ("my phone is in the truck in the glove box"). Segment: older and time-poor. B only works for people who open the app at the break, which describes Milo and Dana.
- **The health ping arrives where nobody can act on it, or reads as a scare.** Ray ("That would worry me. Why are they asking? Did something happen at Doheny?") and Milo ("Swipe. And now I'm annoyed"). It's the opposite end from Dana, for whom it's the best part.
- **A's notification lands while driving.** Dana ("I don't touch my phone driving") and Marcus ("in the car with the kids"). So A's timing advantage is smaller than it looks.

## Found by one

- **Dana: "spot + hour only" can't be literally true** if the 48 h ping is linked back to the session. "A random device ID is still an ID." At a small break with fifteen people in the water, spot + hour + device comes close to identifying someone. Credibility.
- **Dana: how does a "ping" reach a web app with no account?** Either it's another notification permission, or it's shown on next open. The copy should say which. Credibility.
- **Dana: Q4 is single-choice, but murky water with a smell is a normal post-rain combination.** She wants multi-select. Depth.
- **Dana: clarity isn't safety.** Clear water can carry bacteria, so surfacing clarity reports as "clean" repeats her 2024 sinus infection. Credibility, and the highest-stakes single finding in the panel.
- **Dana: "Better" reads both ways** (surfed better than called, or the call was better than reality). Legibility.
- **Dana: B attributes the session to where you parked and opened the app,** not where you surfed (Cliffs lot, then Goldenwest). Credibility of the data.
- **Dana: A fires on non-surf visits** ("I didn't surf, I walked Pancho"). Credibility of the data.
- **Dana: the Surfline tagline is partly wrong.** Cams do see size and crowd. What they can't see is water and how the call held up. Credibility.
- **Milo: "Nobody asked how old I am."** He's 16. Out of character: the health follow-up collects health data from minors with no age gate. That's a legal and ethical question for Kevin, not a UX one, and the personas can't settle it.
- **Ray: the toggle state is unreadable to him** ("I don't know if green means on or off"). Legibility.
- **Ray: "Overhead+, plus what?", "vibe", "plume", "lineup."** Vocabulary. Legibility.
- **Marcus: B's card blocking the screen** he opened for tomorrow's call: "I'm annoyed every single time." Speed.

## Productive disagreements

- **Q3, the crowd question: Marcus vs Milo and Dana.**
  - Marcus wants crowd info and would answer honestly ("San O is a zoo after 8 on Saturdays" is useful to him).
  - Milo would deliberately answer "Packed Zoo" every time to protect his break. Dana refuses the question outright: "crowd forecasts burn breaks."
  - Ray answers, indifferent, because Doheny is no secret.
  - **Side with Milo and Dana.** The people at the breaks a crowd answer could burn are exactly the ones who'll poison it. The brief already forbids showing it, so Marcus's reason for wanting it can't be served anyway. Then it's a question nobody can grade (Dana S5), that one segment lies on, and that costs Dana's trust in the whole sheet. That's all cost and no product.
- **The health follow-up: Dana vs Ray.**
  - Dana: "the feature I've wanted since the sinus thing." She'd answer every time.
  - Ray: the 48 h question "would scare me more than help me."
  - **Side with Dana on building it and with Ray on how it asks.** Off by default. When it's offered, it says why in one plain line ("We ask so the next person knows if this water made anyone sick"). The follow-up opens with "Feeling fine?" and a one-tap yes. That's the one-tap answer Marcus said he'd give, too.
- **Contributor level: Dana vs the other three.** Dana calls accuracy-graded status "the first gamification I've seen in a surf app that I'd care about." Milo, Marcus and Ray wouldn't look at it. **Side with the three for v1.** The logbook can carry Dana's real want ("your last 20 Cliffs reports vs what the app called") without a level, and that version reaches Ray and Marcus too.
- **B vs C as the default trigger: Dana and Milo vs Ray and Marcus.** B fits people who open the app at the beach. C fits people who do it deliberately at home. **Build C as the base and let B appear on top of it** only when a same-day location already exists. Neither group loses anything.
- **The Surfline jab: Milo vs Dana and Ray.** Milo likes it. Dana finds it cheap and partly wrong. Ray doesn't know the name. **Drop it.** It costs credibility with the persona who knows Surfline, and it's noise to the one who doesn't.

## Ranked recommendation list

Universal first, then by how many personas hit it, then by whether it blocks the check-in outright.

| # | What's broken | Evidence | Smallest change | Type |
|---|---|---|---|---|
| 1 | Q1 asks for a grade without showing the call | 4/4, S3 | Show the call above Q1: "We said: Pick your window, 2 to 3 ft, 6 AM." Label the buttons by outcome ("Better than that / About right / Worse than that"). Apply the same fix to the shipped "Was it?" row. | credibility |
| 2 | Q4 has no "normal" and forces wrong picks | 4/4, S3 | Add "Looked normal" first. Make it multi-select. Use plain words ("Clear / Looked normal / Murky or foamy / Smelled bad / Trash in the water"). | credibility |
| 3 | Health toggle is on by default | 4/4, S4 | Default off. Offer it with one plain reason line. | credibility |
| 4 | "3-Sec" overpromises | 4/4, S3 | Retitle honestly ("Quick session check"). Make everything after Q1 skippable, so one tap really does finish it. | credibility |
| 5 | A's Always permission | 4/4, S1 | Don't build A (see verdicts). | (scope) |
| 6 | Header and subline jargon | 4/4, S3 | "How was Doheny this morning?" One subline: "No name, no account. Only the beach and the hour are sent." Drop "ground truth," "compounds" and the Surfline line. | legibility |
| 7 | Weekly streaks | 4/4, S5 | Don't ship streaks in v1. | (scope) |
| 8 | Q2 out of order, ambiguous bins, no feet | 3/4, S3 | Order small to big. Add Waist-Chest. Show a foot range under each body label ("Knee-Waist, about 1 to 3 ft"). Say "most sets." | legibility |
| 9 | B's "earlier" is stale | 3/4, S2 | B's card is same-day only and expires by the next morning. Say the day ("this morning," "yesterday"), never "earlier." | credibility |
| 10 | C is never seen when it matters | 3/4, S2 | On the next open after a manual "Surfing here?" tap, show one dismissible line ("Log this morning at Doheny?"). No location needed. | speed |
| 11 | "GI" | 3/4, S4 | Plain words: ear, sinus, stomach, skin. | legibility |
| 12 | B has no location for the phone-in-the-truck surfer | 2, S1/S2 | Accept it. C covers them. Don't add a location ask to rescue B. | (scope) |
| 13 | Health ping alarms or annoys | 2, S4 | The follow-up leads with "Feeling fine?" and a one-tap "Yes, fine." Say why it's asking. Deliver it on next open, not as a push. | legibility |
| 14 | "Spot + hour only" vs a linked 48 h follow-up | 1 (Dana), S4/S6 | Say the true thing: "A random ID on your phone links the two answers. No name, no account." After submit, show the exact record sent. | credibility |
| 15 | "Ping" mechanism unstated on web | 1 (Dana), S4 | Covered by #13: next-open, stated in the copy. | credibility |
| 16 | Clarity could be read as safety | 1 (Dana), S4 | Never display clarity reports as a water verdict. Use them only as graded model input. Put that in the outlook spec, not just the UI. | credibility |
| 17 | B attributes the session to the parking spot | 1 (Dana), S1 | B's card names the break and offers "Somewhere else" and "Didn't surf." | credibility |
| 18 | Health data from minors | 1 (Milo), S4 | Kevin's decision, outside UX: an age line on the health opt-in, or no health follow-up until that's settled. | credibility |
| 19 | "Better" reads both ways | 1 (Dana), S3 | Covered by #1's button labels. | legibility |
| 20 | Toggle state unreadable | 1 (Ray), S4 | Put a word on the control ("Off" / "On"). | legibility |
| 21 | Vocabulary (vibe, plume, lineup, Overhead+) | 1 (Ray), S3 | Covered by #2, #6, #8, and by dropping Q3. | legibility |
| 22 | B card blocks the screen | 1 (Marcus), S2 | Card sits below the home strip and never covers the verdict. | speed |

## What not to build

- **Variant A**, for now and probably for good. It needs a native app that doesn't exist and an Always permission that no persona kept. It also misfires on walks and lands while people are driving.
- **Q3, the crowd question,** in any form. It's poisoned at the source (Milo), it can't be graded (Dana), it's forbidden from display by the brief's own rules, and it costs trust in the rest of the sheet.
- **Weekly streaks.** 4/4 found nothing in them, and two found something punishing.
- **A contributor level in v1.** Only Dana wants it, and the logbook can give her the substance.
- **A "home break regular" marker.** Milo called it cringe, Ray called it "a little funny," Marcus said it "means nothing to me," and Dana called it "pleasant, irrelevant."
- **Any public surface.** No profile, no presence, no leaderboard, no "surfers say clean." 4/4.
- **A push notification for the health follow-up on web.** It'd be a second permission for the touchiest question in the app.

Protect these: no account (4/4, again), a logbook kept on the device (4/4), and an entry path that asks nothing (C, 4/4 on trust).

## Verdicts

**By trigger variant.** The panel splits by variant, so these aren't averaged.

- **A, native geofence: do not build.** 0/4 end up with the permission it needs: three refuse Always, and Marcus revokes it within weeks. There's also no native app. Revisit only if a native app ships for other reasons, and even then the panel's evidence says the prompt lands while people are driving.
- **B, web next-open: build smaller.** It works for the two personas who open the app at the break (Milo "sometimes," Dana "welcome… two conditions"). It does nothing for Marcus and Ray, and it should never ask a new permission to try. Build it only as a layer on C:
  - It uses the location the app already reads on cold open (`docs/surf.js:195`), and only when the user has already granted it.
  - The card is same-day only, names the break, and offers "Somewhere else" and "Didn't surf."
  - It never blocks the screen.
- **C, manual from the spot page: build.** It's the only variant all four can use, the only one Ray can use at all, and the only one whose privacy claim everyone believes. Its weakness, being forgotten (3/4), is fixed without location by a one-line reminder on the next open (#10).

**The sheet: build smaller.** Q1 with the call shown, Q2 reordered with feet, Q4 with "Looked normal" and multi-select. Every question after Q1 is skippable, so one tap is a complete check-in. No Q3.

**The crowd question (Q3): do not build.** See What not to build. This is the one place the panel's strongest voices (the local and the data reader) agree outright, and Marcus's reason for wanting it can't be served under the no-display rule anyway.

**The 48-hour health follow-up: build smaller, and not first.**
- It's the most valuable data on the sheet. Dana would answer every time, and Marcus would one-tap "fine," which is the denominator the outlook needs.
- It's also the easiest part to get wrong. Two of the four ended up with it on and no idea they'd said yes (Milo, Ray), and it scared Ray.
- Ship it only when it's:
  - off by default, with a plain reason line;
  - delivered on next open, not by push;
  - led by a one-tap "Feeling fine?";
  - written in plain symptom words;
  - honestly described as linked by a random on-device ID.
- Settle the minors question (#18) before it ships.

**The gamification layer: build smaller.** Ship the private on-device logbook, which 4/4 valued. Have it show each report next to what the app called and what the buoy later saw. That's the accuracy loop Dana wants, without a level. Don't ship levels, streaks or the regular marker in v1. If the logbook gets used for a season, a level can be tested on top of it. If it doesn't, a level wouldn't have saved it.

## Panel verdict

Kevin, the idea behind the check-in holds up. All four would tell you how the session was, and Dana would give you exactly the water and health data the outlook needs. But the mock asks for too much, too confidently, from too many angles. Three of its six parts (the Always trigger, the crowd question, the default-on health toggle) cost more trust than they collect. Build C with a light B on top, cut the sheet to one required tap plus optional questions, and treat the logbook as the whole game. The data you'd get from that version is the data you can actually use.
