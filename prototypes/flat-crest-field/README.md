# Flat-map crest field prototype (2026-12-18)

Standalone prototype, not production. Open index.html via a local server;
`?view=coast|near`, `?t=<seconds>` freezes phase for screenshots.

- Live data: page fetches /api/partitions and /api/mop from
  socal-coast-api.vercel.app (CORS allowed it in capture); baked fallback
  snapshot fetched 2026-12-18T21:50Z, model time 2026-12-18T20:00Z,
  labeled in the legend when used.
- 36 unique break locations (duplicate names at identical coords merged);
  32 single-component, 6 two-component in the live snapshot.
- Crest spacing wavelength-true L = 1.56*Tp^2 m, orientation dp+90,
  color/weight by hs_m via SW_STOPS, motion 6x shoreward at phase speed,
  reduced motion static.
- Spatial assignment: static 100 m grid over the coast storing signed
  coast distance (positive = water, calibrated on a known offshore point)
  and the four nearest breaks with softmax distance weights
  (temperature 400 m), normalized. Each break's crest family draws with
  its weight, so boundaries crossfade instead of seaming. Hard clip:
  signed distance <= 0 draws nothing; shore fade inside 180 m; offshore
  fade 9-12 km from coast.
- Density: alpha fades as on-screen crest spacing approaches ~1 px
  (7 s windswell, L = 79 m, is ~1.4 px at zoom 11.2). Crests are never
  respaced.
- Screenshots: coast-390x844.png (zoom 11.2), near-390x844.png
  (zoom 13, Blackies / low 30s), frozen at t=2.5 s, tiles loaded,
  no console errors. Capture: capture.py, Playwright + relay proxy,
  SwiftShader (software-rendered; phone frame rate unverified).
- template.html is the source; index.html is generated with the COAST
  polyline and snapshot inlined.
