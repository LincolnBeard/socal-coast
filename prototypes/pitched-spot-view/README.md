# Pitched spot-view prototype (2026-12-18)

Standalone experiment, not production. Open `index.html` via any static server.
URL params: `?mode=flat|pitched&preset=blackies|low30s|st54`.

- MapLibre GL 5.24.1, app dark style (tiles.openfreemap.org/styles/dark).
- Pitched mode: pitch 55, bearing 27 (derived from COAST polyline shoreline
  bearing 116.8 deg near Blackies, minus 90 so land is up, ocean down),
  zoom 13.2, center slightly offshore of Blackies.
- Crest field on a canvas overlay, projected with map.project so pitch is
  handled by MapLibre. Spacing = deep-water wavelength L = 1.56 * Tp^2 m.
  Orientation perpendicular to dp (coming-from). Travel shoreward at group
  speed cg = g*Tp/(4*pi), time scale 20x, labeled on screen.
  prefers-reduced-motion freezes phase.
- Hard clip: crest segments drawn only on the water side of the CDIP COAST
  backbeach polyline (extracted from docs/surf.js, 162 points), signed-distance
  test per segment; alpha fade within 180 m of coast plus far-field fade.
- Color/weight from SW_STOPS (docs/surf.js) by model height in feet.
- Live values baked in from /api/mop fetched 2026-12-18T20:56Z, model time
  19:00Z: Blackies 0.359 m / 7.1 s / 233 deg (L = 79 m); low 30s 0.755 m /
  16.7 s / 198 deg (L = 435 m); 54th 0.747 m / 18.2 s / 202 deg (L = 517 m).

Screenshots: flat-390x844.png, pitched-390x844.png,
pitched-low30s-390x844.png, pitched-440x956.png (Playwright, software GL;
frame rate on a real phone is unverified).
