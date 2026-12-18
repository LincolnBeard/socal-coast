# Surface Field Brief (2026-12-18)

Governing brief: replace the flat-map crest-field line rendering (shipped
earlier 2026-12-18, bfdf93b) with the shaded superposition surface prototyped
at prototypes/surface-field/. Kevin rejected lines as graph paper against his
reference (mysimulator.uk superposition lab): surface reads better than lines
or scallops. Frontend only, data from live /api/partitions. No scoring,
verdict, water, or API changes. Spot view and mesh tile unchanged.

## What replaces what

- Crest-field canvas rendering is replaced by the surface heightfield shader.
  Toggle label becomes "Surface", same localStorage key "socal-lyr-fronts",
  same default state. Legend states: schematic model surface, height
  exaggerated x30, nearest break blended, motion 6x, model now. Loading and
  unavailable states labeled as before. No clean, safe, or all-clear wording.
  No set implication.
- Honesty guardrails, binding: legend labels it schematic model surface with
  stated exaggeration; values are served components only, blended between
  breaks; clip and fades keep it off land; wavelength never respaced;
  amplitude legibility is the point (small gentle, medium clear, large
  pronounced) at the stated fixed exaggeration, so size compares across days.

## Rendering rules (from prototype, binding)

- WebGL fragment heightfield in map space, h = sum A cos(k.r - omega t) over
  served components, max 3 per break, wavelength 1.56 Tp^2, phase speed
  1.56 Tp, dp coming-from. Nearest-break blending via signed coast distance
  grid, four nearest breaks, softmax 400 m, or refinement without hard seams.
- Shading: analytic normal, fixed light, diffuse plus soft specular,
  trough/base/crest color from SW_STOPS by total height. No wireframe.
  Relief amplitude period-weighted and contrast scales with total height as
  prototyped, so windswell reads gentle texture and groundswell broad
  undulation. Watch the large-day carbon-fiber specular read; soften specular
  on short-period components if it appears in verification.
- Hard clip COAST water side, shore fade about 180 m, offshore fade 9-12 km.
  Zero surface on land, Peninsula, bay, harbor, screenshot-verified.
- Motion shoreward 6x labeled, reduced motion static. Integrate with
  existing rendering; no second repaint loop. Zoom fade so coast zoom is
  present and below-coast zooms fade rather than alias.
- Wash interaction: surface mostly replaces basemap water at alpha about
  0.94. Dim or suppress the swell wash while surface is on so triple-layer
  density does not return; wind streaks remain user-controlled. State the
  choice in results.
- Fetch failure hides surface, legend unavailable, rest of app unaffected.

## Pass tests

1. Screenshots 390x844 coast-wide and near Blackies/low 30s: surface reads
   as undulating water not lines, clip verified, pins/labels legible,
   attribution uncovered.
2. Toggle persistence across reload; spot view, tile, sheet, glyph unchanged.
3. Reduced motion static; fetch-failure state labeled and contained.
4. Version bumps; sync shared files from remote main before editing.
5. Kevin phone frame rate is the performance pass test.

## Out of scope

Default-on decision, pin clustering, Swift, scoring changes.
