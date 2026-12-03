# Audit brief (paste the line below into Claude Code in this repo)

Read CLAUDE.md first, then audit this codebase and write your findings to research/audit-findings.md. Audit only, do not fix anything in this pass.

Cover, in this order:

1. Correctness in docs/surf.js: the scrub/play state machine, pin rendering (an emulator run once counted 193 .maplibregl-marker elements where about 34 were expected; find out whether markers duplicate and why), the spot sheet, search (library matching, Nominatim fallback, the in-capsule morph), favorites and custom spots in localStorage, and the flow field (wash renderers, fronts, particles).
2. Runoff parity: prove or disprove that the runoff engine in docs/surf.js and server/coast.py returns the same state for the same gauge inputs. Test the edge cases: a gauge publishing 72h as null, a gauge reporting all zeros, rain inside the last hour, and a storm total exactly at the 0.25 in threshold.
3. Dead upstream code: LA Rain systems still reachable from the surf UI (rain drops canvas, burn scars, power layers, the hover readout, drawer internals). List each with the path that reaches it, or state that it is unreachable and why.
4. The server: server/coast.py and server/api/*.py for error handling, upstream failure behavior (NDBC, NOAA, Open-Meteo down), and cache headers.
5. Web quality: service worker caching correctness, the asset version bump discipline, accessibility basics (44pt targets, 11pt text floor, focus visibility), and anything that would break in the iOS in-app WKWebView or Safari.

For every finding: severity (high, medium, low), the file and line, the evidence (what you ran or read), and the smallest fix you would propose. Separate confirmed defects from suspicions. If a section comes back clean, say so plainly.
