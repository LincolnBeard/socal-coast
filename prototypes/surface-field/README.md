# Shaded superposition surface prototype (2026-12-18)

Standalone prototype, not production. Open index.html via a local server;
`?view=coast|near`, `?preset=large` (synthetic large day), `?t=<seconds>`
freezes phase for screenshots. template.html is the source; build.py inlines
the COAST polyline and a baked live snapshot into index.html (page refetches
live /api/partitions + /api/mop and labels the source in the legend).

- WebGL fragment-shader heightfield in map space:
  h = sum over components A·cos(k·r − ωt), wavelength L = 1.56·Tp²,
  phase speed 1.56·Tp, direction dp coming-from, components from
  /api/partitions per break (max 3 drawn), nearest-break blended
  (100 m grid, signed coast distance via point-in-polygon against the COAST
  trace closed offshore, four nearest breaks, softmax weights, 400 m).
- Shading: analytic gradient normal, fixed NW light, diffuse + soft
  specular (pow 26), trough/base/crest color from SW_STOPS by total height.
  No wireframe. Height exaggeration ×30 for shading, stated in legend;
  relief amplitude weighted toward longer period (clamp Tp/14, 0.22–1.15)
  and shading contrast scales with total height, so small short chop stays
  gentle, medium groundswell shows clear relief, and the synthetic large
  preset (2.0 m swell + 0.8 m wind sea, labeled not live) is pronounced and
  pale at the same scale.
- Hard clip water side of COAST polyline, shore fade 180 m, offshore fade
  9–12 km. Motion 6× shoreward, labeled; reduced motion static.
- Density: fine-component amplitude fades as on-screen wavelength shrinks
  (floor 0.05); wavelength never changes. Coast zoom still shows ribbed
  texture NW where 11 s secondary swell dominates; near zoom reads as broad
  silk undulation.
- Screenshots 390×844 (deviceScaleFactor 2): coast-390x844.png (zoom 11.2),
  near-390x844.png (zoom 13), large-390x844.png (synthetic preset, zoom 13),
  frozen t=2.5 s, tiles loaded, no console errors. Capture: capture.py,
  Playwright + relay proxy, SwiftShader software-rendered; phone frame rate
  unverified and remains the pass test.
