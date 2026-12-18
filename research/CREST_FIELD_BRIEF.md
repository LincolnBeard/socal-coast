# Crest Field Brief (2026-12-18)

Governing brief: replace the flat-map wave-fronts scallop layer with the
crest field prototyped at prototypes/flat-crest-field/ (README and screenshots
there are the reference; Kevin approved building it in on 2026-12-18).
Frontend only, data from the live /api/partitions endpoint shipped the same
day. No scoring, verdict, water, or API changes.

## What replaces what

- The fronts layer rendering (grid crest arcs) is replaced by the crest
  field. The Layers toggle, its label updated to "Crest field", and the
  persisted localStorage key "socal-lyr-fronts" stay, so existing users keep
  their preference. Default on/off state unchanged from fronts today; making
  it the default swell representation remains Kevin's separate open call.
- Flat-map MOP crest ticks become redundant once the field draws; remove
  ticks from flat mode. Spot view keeps its own crest rendering unchanged.
- Legend line updates to state: crest spacing is model wavelength, values
  from nearest break blended, motion time scale. No clean, safe, or
  all-clear wording. No set implication.

## Rendering rules (from prototype, binding)

- Crest lines water only: hard clip at COAST polyline water side, shore fade
  inside about 180 m, offshore fade 9-12 km. Zero crests on land, Peninsula,
  bay, harbor, verified by screenshot.
- Components from /api/partitions only, served values only. Spacing
  wavelength-true L = 1.56 * Tp^2 m, orientation dp + 90, weight/color by
  hs_m in SW_STOPS language. Two components draw two crossing families.
  Bulk fallback components render as one family and the legend state covers
  it; never invent a split client-side.
- Spatial assignment: nearest-break values blended at boundaries (prototype:
  100 m grid, signed coast distance, four nearest breaks, softmax weights,
  temperature 400 m). Implementation may refine, but boundaries must not show
  hard seams and overlap zones must not get busier than the prototype.
  Improving the woven overlap read is welcome; respacing crests is forbidden.
- Density fade: short-period spacing fades to fine texture at coast zoom
  rather than moire. Never respace. Countable windswell crests resolving only
  from about zoom 12.5 is accepted behavior, stated in the results note.
- Motion shoreward at phase speed, labeled 6x time scale in legend, reduced
  motion static. Integrate with existing flow/play-loop rendering; no second
  repaint loop. Zoom gates: field draws at coast zoom and in; below that it
  fades out rather than aliasing.
- Partitions fetch failure: field hides and legend says model crest field
  unavailable; map, pins, sheet, spot view, and tile behavior unaffected.
  Tile already has its own bulk fallback; do not break it.

## Pass tests

1. Screenshots 390x844: coast-wide Huntington to Newport and near Blackies /
   low 30s, clip verified, texture contrast between regimes visible, pins
   and labels legible, attribution uncovered.
2. Toggle off/on and persisted preference survive reload; spot view, mesh
   tile, sheet, wash, and glyph unchanged.
3. Reduced motion static. Fetch-failure state exercised and labeled.
4. Version bumps per discipline; sync shared files from remote main before
   editing.
5. Kevin phone frame rate is the performance pass test. Emulator captures
   are software-rendered and do not settle it.

## Out of scope

Default-on decision, pin clustering, Swift implementation, scoring changes,
any shaded 3D relief on geography.
