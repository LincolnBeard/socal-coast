# Spot View Build Brief (2026-12-18)

Governing brief for the pitched spot-view mode. Written after Kevin reviewed the
standalone prototype at prototypes/pitched-spot-view/ (screenshots and README
there are the visual reference). Frontend only: no API changes, no scoring
changes, no new data sources. The mode renders values the app already has
(/api/mop bulk hs_m, tp_s, dp_deg per break).

## What spot view is

Planning stays flat. Experiencing a break is pitched. Tapping a break pin (or
the break row) opens the spot sheet as today; spot view is an explicit mode
entered from the sheet (button labeled "Spot view"), never the default camera
and never entered implicitly. Exit returns to the exact flat camera state the
user left (center, zoom, bearing 0, pitch 0). One break at a time.

Camera in spot view:
- Pitch 55 degrees.
- Bearing derived per break, not eyeballed: local shoreline bearing from the
  COAST polyline segment nearest the break pin, minus 90 degrees, so land is
  up and ocean is down with the shoreline near horizontal at the selected
  break. Prototype reference: Blackies shoreline bearing 116.8 degrees,
  camera bearing 26.8 degrees. The coast bends; one bearing cannot flatten a
  whole stretch, and that slope is accepted, not corrected per-frame.
- Zoom about 13.2, centered so the selected break sits in the lower third.
- Camera transition uses the shared motion tokens (curve
  cubic-bezier(.32,.72,.24,1), 340 ms). Reduced motion: instant cut.

## Crest field

- Crest lines in map space, orientation perpendicular to swell direction
  (bearing dp + 90), spaced by true deep-water wavelength L = 1.56 * Tp^2
  meters, using the selected break's MOP tp_s. Spacing is never faked to look
  better; the density treatment below handles short periods by fading, not by
  respacing.
- Line weight and color by model height hs_m using the existing swell color
  language (SW_STOPS / SW_STOPS_LIGHT). Small-height legibility on dark water
  was weak in the prototype; a minimum alpha floor for crest strokes in spot
  view is allowed as a display choice, stated in code, and must not change
  the color stops themselves.
- Motion: crests translate shoreward (travel direction dp + 180) at a labeled
  time scale, 20x unless implementation finds a reason to change it, stated
  on screen with the model values. Reduced motion: static crests.
- Hard clip: crests never draw on land, bay water, or harbor water. Clip
  against the water side of the COAST polyline (162-point CDIP backbeach
  trace already in surf.js), same mechanism as the swell wash. Shore fade:
  crest alpha fades inside 180 m of the coast so crests dissolve before the
  backbeach line instead of terminating in a visible cut.
- Density treatment for short period (the prototype's venetian-blinds
  failure at 79 m spacing): distance fade strengthens as wavelength shrinks,
  so the compressed far field fades out before moire forms. Parameters are a
  display choice; the requirement is that a 7 s windswell day and a 17 s
  groundswell day both read cleanly at 390 px, verified by screenshot, with
  spacing still wavelength-true in the near field. If fading alone cannot do
  it, stop and report rather than respacing crests.

## Pins, labels, chrome

- Neighboring break pins remain visible along the coast; labels fade with
  distance from the selected break. Pins that fall out of frame are simply
  out of frame; do not shrink zoom to keep them.
- Pin clustering (audit P-2) is not in scope for this brief. If pitched pins
  collide badly at a specific break, record it in the results note; do not
  build clustering inside this change.
- Liquid Glass rule stands: glass only in the functional layer. The spot-view
  info card is a content surface, matte near-opaque, showing model height,
  period, direction, wavelength, and time scale, labeled as model values.
  No clean, safe, or all-clear water wording anywhere in the mode. Water cap
  state for the selected break remains visible in the sheet; spot view does
  not hide or soften it.
- Attribution stays visible and uncovered (prototype covered it; production
  must not).

## Honesty constraints (binding)

- Wavelength, direction, and motion derive from measured bulk parameters.
  Amplitude is encoded in weight and color, never in fake 3D relief. No
  displaced mesh, no specular sheet on the map.
- Time scale is labeled on screen. Model values are labeled as model values
  with age, consistent with the existing MOP line.
- No set grouping, no set timing, no implied rhythm beyond period. Crest
  frequency is period; nothing in copy or motion may suggest sets.
- The mode shows one break's model point. It must not imply measured
  conditions across the whole visible water; the info card names the break
  whose values drive the field.

## Implementation notes

- Build on branch claude/spot-view. Frontend only: docs/surf.js,
  docs/glass.css, docs/index.html version bumps as needed (surf.js, glass.css,
  sw.js cache). No server, collector, scorer, or rules changes.
- Crest layer redraw must not add a second repaint loop; integrate with the
  existing fronts/play-loop rendering path and its zoom gates. Spot view is
  entered at fixed zoom, so gate behavior inside the mode is constant.
- Prototype code at prototypes/pitched-spot-view/index.html is reference, not
  production code to copy wholesale; it lacks app state, sheet integration,
  and the play loop.

## Pass tests

1. Screenshots at 390x844 and 440x956: Blackies pitched on a short-period
   day and a long-period preset, flat comparison, clip verified (zero crests
   on land, Peninsula, bay), shore fade visible, labels legible, attribution
   uncovered.
2. Entry and exit: camera state restored exactly on exit; sheet and water
   cap state unchanged by entering or leaving the mode.
3. Reduced motion: static crests, instant camera cut.
4. Kevin phone frame-rate check is the performance pass test. Emulator
   captures are software-rendered and do not settle it. Ship behind the
   explicit button so a janky mode never degrades the default map.
5. Existing layers unchanged: fronts toggle, crest ticks, wash clip, and
   glyph render as before in flat mode.

## Out of scope

Pin clustering, Swift implementation, silk-surface tile in the sheet (separate
idea, not approved), any change to scoring, verdicts, or water logic.
