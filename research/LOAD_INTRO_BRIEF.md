# Load Intro Brief (2026-12-04)

Build a cold-open intro screen for Waves, the way Hearth got its
intro: a short brand moment over the already-loading app, then out
of the way. Use the /motion-design skill's guidance. One branch,
`claude/load-intro`, one commit per numbered item. Do not push.

## The concept

Full-screen splash on the app icon's ocean gradient (vertical,
#07335F top, #0B5FA5 at 55%, #0E8DB8 bottom). Centered: Kevin's wave
mark (the two paths already inlined in the brand capsule, drawn
white), the Waaves wordmark under it (his outlined paths, already in
the capsule), and one thin swell line under the wordmark.

Beats:

1. The mark rises in: translateY(12px) to 0, scale .96 to 1,
   opacity 0 to 1, about 500 ms on the sheet curve.
2. The wordmark's paths stagger in left to right, small rises,
   about 60 ms apart, finishing by about 900 ms.
3. The swell line draws across once (a single SVG path, stroke
   draw, echoing the wave-front lines on the map), about 600 ms.
4. Hold about 400 ms, then the splash fades out over 340 ms,
   revealing the map already loaded beneath. Total about 2.2 s.

## Rules

- Cold open only. It never replays on a visibility return, a tab
  switch, or a soft reload inside the session.
- Tap anywhere skips straight to the fade-out.
- Reduce Motion: no beats. The static mark and wordmark show for
  about 600 ms, then the same fade. Nothing moves.
- The splash never gates the app. Boot and data loading run
  underneath on their normal path; the splash exits on its own
  schedule even if data is slow, and the map it reveals is whatever
  state the app has reached.
- Transform and opacity only. The swell line's stroke draw is the
  one exception, and it is a stroke, not layout.
- Use the app's shared motion tokens (--dur-2 / --dur-3 and --ease
  from glass.css). No new easing curves, no new libraries, no
  Lottie, no animation framework. Hand-rolled CSS / Web Animations,
  like everything else in this app.
- The splash is brand content, not chrome: it does not change the
  Liquid Glass rules for the functional layer, and it adds no glass.
- Text sizes and the mark render at the same sizes as the capsule
  artwork's proportions; the wordmark is Kevin's outlined paths, no
  webfont.
- Version bumps: surf.js, glass.css, index.html asset queries, and
  the service worker CACHE, per repo convention.

## Verification (yours is code-level; rendered checks are done from
the other side)

- The splash element exists once, is removed or fully hidden after
  the fade, and never intercepts taps after it exits.
- With prefers-reduced-motion emulated in code review terms: the
  beats are skipped by the same REDUCED flag the app already keeps
  live; confirm the intro reads that flag, not a load-time copy.
- A second open in the same session (the sessionStorage or in-page
  flag you choose) does not replay it.

## Out of scope

- No change to boot order, data loading, or the loadSurf path.
- No sound, no haptics (the web app has none), no progress bar or
  percentage: the intro is timed, not a loading indicator, and it
  must never claim the app is still loading when it is not.

## Changed Jan 1, 2027 (Kevin's call: the intro plays in full before the app shows)

- The splash now waits for the map. It leaves when every beat is done, the
  lockup has held 400 ms and the map has drawn, or at 6 s at the latest.
  This replaces "the splash never gates the app" and "exits on its own
  schedule" above. It still does not wait for forecast data.
- The lockup sits in index.html and plays from the first paint in CSS, so a
  slow connection no longer shows a bare gradient and skips the beats.
- While the map is still loading after the hold, the swell line rides gently.
- The app's own reload after a deploy keeps the splash up and the next page
  resumes it where it stopped.
- The swell line is uncovered by a sliding box, not a stroke draw, so every
  beat is transform and opacity.
- Check with shots/intro/run.js.
