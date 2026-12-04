# Post-session check-in: build spec v1

Written 2026-12-04, from the two research runs of the same day: the persona
concept test (`research/persona-tests/checkin-consensus-2026-12-04.md`) and
the gamification study (`research/checkin-gamification.md`). Where this spec
and those documents disagree, this spec is the build instruction and the
disagreement should be flagged, not silently resolved.

Status: approved to build by Kevin, 2026-12-04, in the order: (1) the
"Was it?" row fix (shipped same day, surf.js v70), (2) this check-in,
(3) the outlook calibration refit.

## What this is

A manual post-session check-in on the web app. The user logs a session at a
break, grades our call, and optionally reports size and water. Reports are
stored on the device as a private logbook and sent to the server as graded
model input. The game layer is the logbook itself plus one private accuracy
readout, the tally. Working name for the loop: **Log, then Learn**.

## What this is not

- No geofence trigger. A web app cannot fire one, and the panel showed the
  native version's "Always" permission gets revoked anyway (variant A,
  do not build).
- No account. Accounts are optional forever (Phase 3 rule); the check-in
  works logged out, like everything else.
- No crowd question, in any form, ever. It cannot be graded and protective
  locals poison it at the source (Milo, on purpose).
- No public surface of any kind. See the never-public list below.
- No levels, streaks, markers, badges, points, or leaderboards in v1.
- No health follow-up in v1. That is phase 2; see its section below.

## Entry points

### C: manual, from the spot sheet (primary)

A button in the spot sheet, below the card: "Surfing here? Check in when
you get out." Tapping it opens the check-in sheet for that spot. This is
the only entry point every user can reach, including users who never grant
location.

When the check-in ships, the "Was it?" feedback row in the card is
retired. Q1 of the check-in replaces it, and the feedback records
collected up to ship day are the frozen baseline for the kill criteria.

### B: the same-day card (secondary, light)

On cold open only, and only when all of these hold:

- the app already has a position (the existing once-per-session read in
  `askLocation()`, or the 1-hour `socal-geo` cache; never a new permission
  request, never a second read for this feature),
- the nearest known spot (core, custom, or library) is within 1.0 km,
- no check-in exists for that spot today, and the card was not dismissed
  today.

The card sits below the home strip, never over the map's first screen,
and reads: "Log today at {spot}?" Buttons: "Log it" (opens the check-in
sheet for that spot), "Somewhere else" (dismisses the card; the user
navigates on their own), "Didn't surf" (dismisses for the day). It
expires at local midnight; nothing about it survives to the next morning,
and its copy never says "earlier" about a past day. Dismissal state is
on-device only (`socal-checkin-card`, {date, state}).

## The sheet

Title: **Quick session check**. Sub-line: the break name and "Today".
Nothing else in the header. The words "ground truth", "compounds", and
any comparison to Surfline do not appear anywhere in this feature.

Everything after Q1 is optional and skippable. One tap on Q1 is a
complete check-in. A single Save/ Done button closes the sheet; partial
answers save as-is. There is no required-field state anywhere.

### Q1: the call, graded (required to count as a check-in)

Above the question, the call exactly as the card showed it:

> We said: {verdict}, {size} ft.

Then: "How was it?" Buttons: **Better than that / About right / Worse
than that**. Stored as `rating`: `better` / `right` / `worse` (same
vocabulary as the feedback records). The call's verdict, size, and hour
are stored with the record, because grading needs to know what was
called, not just how it landed.

### Q2: size (optional)

"What size were most sets?" Ordered small to big, body labels with feet
under them:

| Label | Feet | Band for grading |
|---|---|---|
| Flat to ankle | under 1 ft | 0 |
| Knee to waist | about 1 to 3 ft | 1 |
| Waist to chest | about 3 to 4 ft | 2 |
| Chest to head | about 4 to 6 ft | 3 |
| Overhead and up | 6 ft and up | 4 |

The question never shows the buoy or model reading. Showing it would
measure copying, not the user's eye.

### Q4: water (optional, multi-select)

"What did the water look like?" Options, in this order:

- Looked normal
- Clear
- Murky or foamy
- Smelled bad
- Trash in the water

"Looked normal" and "Clear" are exclusive (selecting either clears the
rest); the other three combine freely. Plain words only. These answers
are graded model input for the runoff outlook. They are never displayed
back as a water verdict, anywhere, to anyone: clarity is not safety.

### The receipt

On save, one line showing exactly what was sent, in plain words, e.g.:
"Sent: Blackies, today, call graded About right, size Waist to chest,
water Looked normal. A random ID on your phone links your answers. No
name, no account." The receipt is part of the trust design, not a
confirmation nicety.

## Data contract

### On device

- `socal-logbook`: the array of check-in records (cap 500, oldest dropped
  past the cap, same discipline as `socal-feedback`). This is the user's
  logbook; it is never uploaded as a whole.
- `socal-device`: the existing random device ID, reused.
- `socal-checkin-card`: the B-card dismissal state, above.

### The record

```json
{
  "v": 1,
  "ts": "ISO timestamp of save",
  "device": "random device id",
  "spot": "Blackies / Newport Pier",
  "date": "2026-12-04",
  "hour": 9,
  "call": { "verdict": "Pick your window", "swell_ft": 2.4 },
  "rating": "right",
  "size_band": 2,
  "water": ["normal"],
  "instruments": { "buoy_ft": 2.6, "buoy_period_s": 11, "mop_ft": 2.9 }
}

`size_band` and `water` are absent when unanswered. `instruments` is the
snapshot the app already holds for that spot at check-in time (buoy WVHT
and period, CDIP MOP Hs converted to feet), or absent when it holds none.
Water values: `normal`, `clear`, `murky`, `smell`, `trash`.

Rules:

- **One check-in per break per local day per device.** Saving again the
  same day edits the existing record (replace, never append a second).
- The session hour is the hour of the check-in. v1 does not ask the user
  to pick an hour; people check in when they get out.
- No GPS coordinates are ever put in a record or sent. The B card uses
  position on the device only, to choose which break to name.
- No free text, no photos, no age, board, skill, or home location fields
  exist in this contract.

### On the server

New endpoint `server/api/checkin.py`, a clone of `feedback.py` (same CORS
allowlist, same Vary: Origin, same storage gate): appends one JSON line
per record to `data/checkins/checkins.jsonl` via the GitHub contents API,
only when `SOCAL_FEEDBACK_GITHUB_TOKEN` is set. Without the token the
endpoint accepts and discards, exactly like feedback today, and the
on-device logbook is unaffected. Fire-and-forget from the client; a
failed POST never blocks or errors the sheet.

Server-side weighting (agreement with instruments and with independent
reports, down-weighting zero-variance devices) is archive-side analysis,
not endpoint work. It ships with the scorer, not with v1, and its rules
get written into `research/scoring-rules.md`, dated, before first use.

### The counter (approved by Kevin, 2026-12-04)

Two kill criteria need to know whether the logbook and the tally get
opened. Approved form: counts only. New endpoint `server/api/count.py`,
same clone pattern, appends `{"d": "2026-12-04", "k": "logbook"}` lines
to `data/counts/counts.jsonl`. The client sends `{k: "logbook"}` when
the logbook view opens and `{k: "tally"}` when the tally line is
rendered. No device ID, no spot, no timestamp beyond the server's day.
This is the only analytics the app has, and adding a third key needs the
same explicit approval this one got.

## The logbook

Reached from the settings drawer, a new section above Layers: "Your
logbook", with the season line when entries exist ("You have surfed 19
times this season.") and a View button opening the logbook sheet.

The logbook sheet lists entries newest first. Each entry shows:

- date and break,
- "We said {verdict}, {size} ft. You said {rating in words}.",
- size and water answers when given,
- the instrument line when a snapshot exists: "Buoy read 2.6 ft at 11 s.
  Nearshore model 2.9 ft." (This is the eBird payback: feedback on your
  own data, from instruments, not from other users.)

Empty state: "No sessions logged yet. Your logbook lives on this phone
only."

### The tally

Shown at the top of the logbook sheet once a user has 5 or more graded
size calls (a size answer plus an instrument snapshot). One plain
sentence, no rank, no level:

> So far, 14 of your 18 size calls landed in the same band as the
> instruments.

A call lands when the instrument height (buoy WVHT preferred, MOP when
no buoy snapshot) falls in the band the user picked. Adjacent-band calls
are not counted as landed; the sentence reports only landed of graded.
The tally is computed on the device from the logbook. It is never sent
anywhere; the counter records only that it was rendered.

### Grading honesty

The v1 snapshot is what the instruments read at check-in time, which is
after the session, not during it. The logbook labels it as the reading
at check-in, not as the session's conditions. Re-grading entries against
the daily archive (buoy and CDIP for the session's own hours) is v1.1
work, specced here so it is not forgotten: a `/api/grades` read over
`data/archive/` that fills the same instrument fields with settled
values and marks the entry graded. Until then, no entry claims more
than the snapshot supports.

## Never public (standing rule, applies to every future version)

- Any individual check-in, at any delay.
- Any count of check-ins per break, per day or per season, including
  "N surfers reported". Aggregate presence is a crowd proxy.
- Any crowd answer (and the question is never asked).
- The tally, the logbook, or any score about a person.
- Water clarity reports presented as a water verdict.
- Health answers at any aggregation until a reviewed method with
  minimum cell sizes exists.

## Anti-gaming (v1 client rules; analysis rules pre-registered later)

- One check-in per break per day; edits replace (above).
- Grading is computed after submit and never previewed in the sheet;
  Q2 shows no instrument reading (above).
- Nothing external is ever awarded for a check-in: no merch, prizes,
  unlocks, or features. The logbook is the whole reward.
- Outlier answers (a size band the instruments rule out) are kept and
  flagged in analysis, never deleted, with the record's history intact.

## Phase 2: the 48-hour health follow-up (not in v1)

Build only after a season of check-in data, and only in this form
(panel + Arnold et al. 2017, the San Diego surfer cohort):

- Opt-in on the check-in sheet, **off by default**, one plain reason
  line: "We ask so the next person knows if this water made anyone
  sick."
- **Minors decision (Kevin, 2026-12-04): the opt-in carries an 18+
  line** ("I am 18 or older"), matching the cohort study's cutoff.
  No line, no follow-up. Settled; not to be relitigated at build time.
- Delivered on next open 24 to 96 hours after the session, never by
  push. If the app is not opened in the window, it expires quietly.
- Opens with a one-tap "Feeling fine?" The fine answers are the
  denominator; without them the data is a list of sick people.
- Symptoms in plain words: ear, sinus, stomach, skin, eyes, a cut that
  got infected. Never "GI".
- The follow-up never repeats the user's water answer back to them
  (the study separated exposure and illness questions on purpose).
- Answering earns nothing in the logbook; the logbook may note "you
  answered the follow-up" as a plain fact only.

## Kill criteria (draft for Kevin's edit; to be dated and frozen in
`research/scoring-rules.md` before the check-in ships)

Season: the first full wet season after ship (Dec to Apr). Baseline:
the "Was it?" feedback records collected until ship day.

Strip the game layer back to the plain tap if, after the season:

1. The share of check-in devices with 3 or more check-ins is not higher
   than the plain tap's repeat share at the same point in its life.
2. Under a quarter of devices with 5 or more graded calls ever open the
   tally (needs the counter).
3. Optional-question completion (size, water) drops versus the first
   month, or the "About right" share on Q1 exceeds the baseline by 10
   or more points.
4. More than 10 percent of check-ins come from devices the weighting
   rules flag (zero variance, or persistently off-instrument).
5. (Phase 2, judged separately) Fewer than 30 percent of health opt-ins
   answer any follow-up, or fewer than half of answers are "fine".

Immediately, no season needed: any credible report that something from
the check-in exposed a person or a break. Fix or pull the same week.

Reverse case: if more than half of devices that reach 5 graded calls
open the tally more than once, that is the evidence to test a private
level. Private, graded on being right, never on frequency.

## Build order

1. Sheet + record + on-device logbook + POST (C entry point).
2. Logbook view + tally.
3. B card.
4. Server endpoints (`checkin.py`, `count.py`) and a Vercel redeploy.
   The redeploy payload must include `outlook_params.json` (standing
   rule) alongside the new endpoint files.
5. Retire the "Was it?" row in the same client release that ships
   step 1.

Client changes follow the standing discipline: asset version bumps in
`docs/index.html` and a service worker cache bump in `docs/sw.js`.
Verification is on the rendered page at phone width, per the repo's
rules, including a cold open with the B card eligible and one with it
dismissed.

## CLAUDE.md additions at build time

- The never-public list, as a standing rule.
- Clarity reports are graded model input, never a displayed verdict.
- The check-in record shape and the one-per-day rule, next to the
  feedback section.
