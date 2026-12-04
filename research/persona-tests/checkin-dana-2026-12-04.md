# Dana, 24: post-session check-in concept test, 2026-12-04

Concept test, from the storyboards and sheet copy in research/CHECKIN_PERSONA_BRIEF.md. Nothing rendered, no mock image. I answered for a real session: Tuesday dawn patrol at Huntington Cliffs, 6:15 to 7:40 AM, chest-high sets at about 13 s, light offshore going slack around 7:15, maybe fifteen people spread over three peaks. I checked the app (well, Surfline and this) in the lot at 5:55.

## 1. The permission moment

**A (native, geofence exit).** A geofence exit needs Always location. That's the honest name for it, whatever the prompt says. I already give Always to exactly one thing, my Garmin's companion app, and only because it's logging the session I'm already recording. Surfline doesn't have it and doesn't need it. So: While Using yes, Always no.

What I think it does: the OS watches a polygon around each break and wakes the app when I cross it. Which means the app does know, at least on the device, every time I'm near Cliffs. "Zero GPS trace stored" might be true on the server. It isn't true of the phone.

Revoke trigger: one notification I didn't expect, or seeing it in the iOS location list with the hollow arrow when I wasn't at a beach.

**B (web, next open).** While Using, read once while the app is open at the beach. Fine. I'd grant it. But here's the catch I'd hit on day one: I check the app in the Cliffs lot, then sometimes walk down to Goldenwest because the Cliffs peaks are closed out. Or I check from the lot and decide to drive to the pier. The app read one location at 5:55. It doesn't know where I surfed. It knows where I parked and looked at my phone.

**C (manual).** No ask. My favorite on trust grounds, by a lot.

## 2. The prompt moment

**A.** Minutes after leaving, I'm driving up PCH. I don't touch my phone driving. By the time I'm at work it's buried. I'd answer it at lunch maybe half the time. I would not turn it off quickly, because I'd actually want to give this data. Turning it off would happen the first time it fires when I wasn't surfing. Like a walk on the bluff with my dog, which I do. "How was Huntington Cliffs?" I didn't surf, I walked Pancho.

**B.** Next open is usually that evening or the next pre-dawn. Welcome, actually. That's a calm moment. Two conditions. It has to name the break it thinks I surfed and let me fix it ("Not here" or a quick picker). And it should go away by itself after a day. A card asking about Tuesday on Friday is a guess I'm grading from memory, and that's bad data you'd be storing as ground truth.

**C.** I'd do it. I'm the person who logs sessions on a watch for fun. The risk with C is purely that I forget. A reminder on the next open ("Log Tuesday?") would basically turn C into B without any location at all. I'd take that trade.

## 3. The sheet

- **"3-Sec Session Check."** It isn't. It's four questions and a consent toggle. Being honest in the title would read better: "Quick session check, four taps."
- **"Post-Session Ground Truth."** I know what ground truth means. Calling a surfer's eyeball estimate "ground truth" is a stretch. It's an observation. The buoy is closer to truth than I am.
- **"Compounds spot accuracy Surfline cams can't see."** Cams see size and crowd fine. What cams can't see is water quality and how the call held up. Say that. The dig as written is a little cheap, and partly wrong.
- **Q1 "How was our call?"** I need to see the call. What did you say for Cliffs at 6 AM Tuesday: verdict, height, period, wind? Surfline's session rewind pairs the clip with the forecast at the time, which is exactly what makes grading it possible. Without the call on the sheet, "Better / Right / Worse" is me grading from memory against whichever app I looked at last. I'd probably be grading Surfline's call by accident.
  Also: better than what? Better conditions than called, or the call was better than reality? I read Better as "it surfed better than you said." Someone else will read it the other way.
- **Q2 "Actual lineup size."** Knee-Waist / Chest-Head / Overhead+ / Flat-Ankle. Out of order (Flat-Ankle last). And the bins are uneven. Chest-Head covers roughly 4 to 6 ft faces, and Overhead+ is everything from 6 ft to triple. Tuesday's chest-high sets with a few head-high ones sit right at the boundary inside a single bin. Fine. But a waist-to-chest day, which is the most common OC winter day there is, has no home. I'd want five ordered bins: Flat-Ankle, Knee-Waist, Waist-Chest, Chest-Head, Overhead+. And say whether it's set waves or average. I hesitated here maybe 5 seconds.
- **Q3 "Crowd vibe."** I won't answer this. Not "I'd skip it." I wouldn't want it to exist. Even if you swear it's never shown live, an aggregate like "Cliffs is usually Workable before 7" is a crowd forecast, and crowd forecasts burn breaks. This is the one question that makes me trust the rest of the sheet less. If it stays, I need "Skip" visible and the question explicitly optional.
- **Q4 "Water clarity & runoff."** This is the reason I'd use any of this. But it's single-choice and the options aren't exclusive: murky with a smell is a normal post-rain combination. And clarity isn't safety. Crystal-clear water can carry enterococcus, and brown water after a swell can be fine. If this data ever surfaces as "surfers say: clean," that's the exact mistake that got me sick in 2024. I want multi-select, a "Looked normal" option, and a promise in the copy that this is an observation, not a health call. Tuesday: looked normal, no smell. There was no option for that, so I'd pick Crystal-Clean, which overstates it.
- **Submit "Save Ground-Truth Check-In."** Fine.

Time: about 25 to 30 seconds, mostly Q2 hesitation, refusing Q3 and reading the toggle. Not 3. Would I do it four or five times a week? Probably three times a week for a month, then whenever there's been rain.

## 4. The health toggle

I would turn this on myself. This is the feature I've wanted since the sinus thing. If something like it had existed in 2024, I would have reported, and the next person would have known Salt Creek was a problem two days out. So I'm the target user here, and I still have problems with it.

- **It's ON by default in the mock.** A health follow-up has to be opt-in. Defaulting it on is the kind of thing that, once people notice, poisons the whole feature. Off by default, and I'll turn it on.
- **"Stored anonymously by spot + hour only" can't be completely true.** To ping me in 48 hours and connect my answer to the Tuesday session, something has to link my device to Cliffs at 6 AM. A random device ID is still an ID. Spot + hour + device at a small break is close to identifying when there are fifteen people in the water. I'd believe "no name, no account, a random ID on your phone links the two answers, here's what's sent." I don't believe "spot + hour only."
- **How does the ping even arrive** on a web app with no account? If it's a notification, that's another permission. If it's on next open, say so. Don't say "ping me."
- **When it comes:** I answer. "Fine" takes one tap, and that matters as much as "sick," because the denominator is the whole point. If it asks me to describe symptoms, I want plain checkboxes (ear, sinus, stomach, skin), not "GI."
- **What happens to my answer:** I'd assume it goes into the outlook model as a ground-truth label. I'd want to be told that, and told it's never shown per spot until there are enough answers that no single person stands out.

## 5. The gamification

Levels that rise when my reports agree with the buoy and the county later? Honestly, that's the first gamification I've seen in a surf app that I'd care about. It's status for being right, not for being there a lot. I like that it's graded.

But:
- **What it grades has to be gradeable.** Size against the buoy, yes, with some slack for the buoy being 20 miles off. Water against the county sample, yes. Crowd, no way. Nothing can grade it, and it shouldn't exist anyway.
- **Streaks:** I already have streak fatigue from Garmin and from my language app. Weekly is gentle enough that I'd keep it, but it adds nothing for me.
- **Home break regular:** pleasant, irrelevant. I'd rather see "your last 20 Cliffs reports vs. what the app called," which is my logbook doing something useful.
- **Burning spots:** private-only is the right line. The moment there's a public profile, people farm levels at breaks they don't surf. And a level that shows publicly at a break is localism with a UI.
- **Public anything?** No. The only thing I'd ever want out is aggregate accuracy for the app itself ("the call was right 71% of mornings at Cliffs this month"). That's about the app, not me.

## 6. Trust

"Anonymous, zero GPS trace stored." In C, I believe it, because nothing asked. In B, I mostly believe it if the location read is visibly one-shot and turned into a spot name on device. In A, I don't believe the spirit of it, even if the letter is true.

What would prove it:
- After I submit, show me the exact record that left the phone. Spot, hour, answers, random ID. If that's all, I'm convinced.
- A line in the Sources/terms page that matches that record.
- The repo being public helps me, specifically. I can read what /api/feedback stores. Most people can't, and that shouldn't be the proof for them.

## Per variant

| | Grant? | Prompt | Data quality |
|---|---|---|---|
| A native | Always: no | I'd answer half, wrong-fires on dog walks | High timeliness, real false positives |
| B web next-open | While Using: yes | Welcome if it names the break and expires | Spot attribution is a guess from where I parked |
| C manual | Nothing | I'd do it, I'd forget it | Cleanest. Volume is the problem |

## Where it beats Surfline

- Surfline doesn't ask me anything after a session except to buy a rewind. A post-session water report is something no forecast app has, and it's the thing I'd pay attention to.
- Grading my reports for accuracy rather than counting them. Nobody does that.
- No account to give this. If the device-only story holds.

## Where it isn't in Surfline's league

- Surfline's session tools are built on the forecast at the time. This sheet grades a call without showing it.
- Size bins are coarse and out of order.
- Cams do see crowd and size; the sheet's own tagline undersells what it's competing with.

## The water feature, judged hard

Q4 plus the 48-hour follow-up is the most valuable idea here and the easiest to get dangerously wrong. Clarity reports must never be presented as an all-clear. If the app ever says "surfers report clean water" at an outlet, that's a 2024 sinus infection waiting to happen. As an input to the model, graded against county samples, it's great. Would I act on it? On my own reports plus the county, yes. On anonymous clarity reports alone, no, and neither should anyone.

## Verdict

Variant C with a next-open reminder earns a place, and I'd use it for months, mostly after rain. B is fine if it names the break and lets me correct it. A, I'd decline at the Always prompt and never see again. The sheet needs work before I'd trust what it collects: show the call, fix the size bins, multi-select water with a "normal" option, health off by default, and lose the crowd question. Ship it like the mock and I'd fill it out twice, notice the health toggle was on for me, and stop.

## One thing I'd tell the person who made it

Show me what you called before you ask me to grade it, and drop the crowd question before it costs you the locals who'd give you the best data.
