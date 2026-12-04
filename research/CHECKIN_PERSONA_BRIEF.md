# Brief: persona-test the post-session check-in concept

Run this in a fresh Claude Code session in the socal-coast repo. It is
a CONCEPT test, not a live-site test: the feature does not exist yet.
Use the four persona skills in .claude/skills/ (surf-persona-milo,
surf-persona-dana, surf-persona-marcus, surf-persona-ray) and the
panel orchestrator (surf-persona-panel), adapted as described below.
Do not build anything. Do not edit app code.

## The concept under test

SoCal Coast would detect that a user spent time at a surf break and,
when they leave, offer a short post-session check-in. The sheet (from
Kevin's mock, described in full because the panel cannot see images):

- Title: "3-Sec Session Check". A Close button.
- Header: "Post-Session Ground Truth · Salt Creek". Sub-line:
  "Anonymous, zero GPS trace stored. Compounds spot accuracy
  Surfline cams can't see."
- Q1 "How was our call?" Buttons: Better / Right / Worse. (This is
  the shipped verdict feedback tap, promoted into the sheet.)
- Q2 "Actual lineup size": Knee-Waist / Chest-Head / Overhead+ /
  Flat-Ankle.
- Q3 "Crowd vibe": Empty / Workable / Packed Zoo.
- Q4 "Water clarity & runoff": Crystal-Clean / Murky-Foam /
  Runoff Smell / Trash-Plume.
- A toggle, ON in the mock: "48-Hour Water Health Check-In. Ping me
  in 48h to ask if I stayed 100% healthy or caught ear/sinus/GI
  symptoms. Stored anonymously by spot + hour only."
- Submit button: "Save Ground-Truth Check-In".

Trigger variants to test as separate storyboards, because the
platform decides which are even possible:

- A (native app): a geofence exit fires a notification minutes after
  leaving the beach: "How was Salt Creek?" Tapping opens the sheet.
- B (web app): no background location exists on the web, so nothing
  fires on exit. Instead, the NEXT time the user opens the app, a
  card says "You were at Salt Creek earlier. How was it?" and opens
  the same sheet. The location was read once, on device, while the
  app was open at the beach.
- C (no location at all): the sheet is offered from the spot page
  itself ("Surfing here? Check in when you get out"), no permission
  ask, no detection. The user self-selects the spot.

Gamification layer to test on top (from the companion research
brief; assume this shape): check-ins build a private logbook and a
contributor level. Nothing is posted publicly, no map shows who is
where, crowd answers are never shown in real time. Levels rise when
your reports agree with what the buoys, the county, and other
reports later confirm. Streaks for weeks with at least one check-in.
A "home break regular" marker after N check-ins at one break,
visible only to you.

## What each persona does

Run each persona cold and fully in character, in the panel's usual
order (Milo, Dana, Marcus, Ray). Each persona walks all three
trigger storyboards and the sheet itself, and answers, in their own
words and from their own life:

1. The permission moment. Variant A/B need a location permission
   ("allow location while using the app" / "always"). Do you grant
   it? What exactly do you think it does? What would make you revoke
   it?
2. The prompt moment. It arrives when you are leaving the beach,
   or on next open. Is that welcome, ignorable, or annoying? How
   many times before you turn it off?
3. The sheet. Work through Q1 to Q4 as if answering for a real
   session you had. Where do you hesitate, misread, or give up?
   Time yourself honestly: is this 3 seconds, 30, or never?
4. The health toggle. Do you leave it on? When the 48h ping comes,
   do you answer it? What do you think happens to that answer?
5. The gamification. Does a private level/streak make you more
   likely to check in next time? Does anything about it feel like
   it could burn a spot or summon a crowd? Would you ever want
   anything from this to be public?
6. Trust. The sheet says "anonymous, zero GPS trace stored." Do
   you believe it? What, if anything, would prove it?

Personas stay within their hard limits (Milo does not suddenly know
what runoff is; Ray does not become comfortable with accounts or
location asks because the design is nice). Where a persona's answer
depends on the trigger variant, give it per variant.

## Panel consensus

Write the four reports to research/persona-tests/ as
checkin-<name>-<YYYY-MM-DD>.md, then the consensus to
research/persona-tests/checkin-consensus-<YYYY-MM-DD>.md, in the
panel's usual shape (findings by how many personas hit them,
productive disagreements with a named side, a ranked recommendation
list, a "what not to build" section). The consensus must end with a
clear build / build-smaller / do-not-build recommendation for each
trigger variant (A native, B web next-open, C manual), and call out
separately: the crowd question (Q3), the health follow-up, and the
gamification layer. If the panel's answer differs by variant, say
so per variant rather than averaging it away.
