# Wave mesh tile prototype (2026-12-18)

Standalone prototype, not production. Open index.html; toggle Blackies /
Newport, low 30s. Query params: ?preset=low30s, ?t=<seconds> freezes phase.

Data honesty: /api/spots serves buoy swell height/period/compass direction and
wind-wave height only (no wind period/direction, no secondary swell), and
/api/mop serves bulk hs/tp/dp per break. No full partition split is served, so
each preset draws ONE component: the MOP bulk, labeled as such. Nothing is
invented. Page refetches /api/mop live; baked fallback values are from
2026-12-18T21:26Z (model time 20:00Z).

Render: raw WebGL (no CDN), 150x108 grid, tray 900x650 m, height x100 stated
in the gauge, motion 20x, wavelength 1.56*Tp^2, phase speed 1.56*Tp,
direction relative to MOP_NORMALS shore normal (OC427 221.97, OC447 215.96),
shore edge at front, oblique camera about 40 deg elevation with -18 deg yaw.
Reduced motion freezes the mesh. Frame rate on Kevin's phone is the eventual
pass test; captures are software-rendered (SwiftShader).
