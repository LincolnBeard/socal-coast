# SoCal Coast: project notes for Claude Code

## What this is
SoCal Coast is a surf conditions web app for the Orange County, CA coast: live buoys, swell/wind flow on a map, a 5-day playable forecast lever, spot verdicts, and a runoff (water quality after rain) engine. It began as a fork of LA Rain (pachterlab/larain, BSD 2-Clause; LICENSE is retained and upstream files are modified, not replaced).

NAME (Dec 4, 2026): the product's display name is Waves (wordmark "Waaves" with a wave ligature; assets in docs/icon.svg, docs/logo-wordmark.svg, docs/logo-lockup.svg). The repo name, the github.io URL, the API host, localStorage keys, env names, and code identifiers keep the socal-coast name. Only display strings changed; historical records (research/, dated notes) keep the old name.

## Layout
- `docs/` is the static site, served by GitHub Pages from the main branch. Live: https://lincolnbeard.github.io/socal-coast/
- `server/` is a Python API on Vercel (project socal-coast-api): /api/spots, /api/grid, /api/health, /api/icon. `server/coast.py` is the engine, `server/coast_server.py` and `server/api/*.py` are the HTTP layer.
- `tokens/` holds the Apple iOS 26 design tokens (Figma exports in tokens/src) and the Style Dictionary config that generates `docs/tokens-dark.css` and `docs/tokens-light.css`. Never hand-edit the generated token files.
- `shots/` holds Playwright verification scripts used by the maintainer's agent.

## Key files
- `docs/surf.js`: all surf logic (spots, scoring, flow field, lever, sheet, search, layers). A standalone IIFE layered over upstream app.js.
- `docs/app.js` and `docs/style.css`: upstream LA Rain code with small, marked patches (map exposed as window.__socalMap, popupPoint and hoverReadout neutralized).
- `docs/glass.css`: the SoCal design layer loaded after style.css. Liquid Glass only in the functional layer (capsules, lever, cards); content surfaces stay matte.
- `docs/sw.js`: service worker. Navigations network-first, versioned statics cache-first, cross-origin never intercepted.

## Rules that matter
- The runoff engine exists twice: in docs/surf.js and in server/coast.py. They must produce identical states for the same inputs. Any change to one must be mirrored in the other and the parity called out.
- Asset versions: every change to surf.js, glass.css, or app.js bumps its ?v=N query string in docs/index.html, and every deploy bumps the CACHE name in docs/sw.js.
- Public UI copy never uses the word "beginner". Verdict labels are exactly: "Good to go", "Pick your window", "Skip it".
- Data sources: NOAA tides station 9410580 (Newport), NDBC buoys 46222 (north spots + Crystal Cove) and 46224 (San Clemente), Open-Meteo marine/forecast grid served through /api/grid, NWS SGX surf zone forecast parsed client-side.
- Scoring (v2.0) thresholds live in surf.js and coast.py; do not retune them casually.
- The water cap (Dec 3, persona panel fix 1): while a spot's runoff is dirty or raining, or the county has an outlet spot posted, the score caps at 20 ("Skip it") and the water reason leads the why list. Client: waterCap in surf.js, applied in loadSpot and scoreForHour. Server: apply_water_cap in coast.py build(). Keep the two in step. Best windows (bestWinFor) count only daylight hours (sunTimes, NOAA approximation) and, for today, only windows that have not already ended; night hours render dimmed on the day bars.
- Runoff outlook (spec: research/outlook-model-spec.md; fitted parameters are private, never in this repo): BUILT and live Dec 3, 2026. Kevin's cap decision: the outlook caps the score at 20 when its level is "high" at any break, and also when "elevated" at creek/river-mouth (OUTLETS) breaks. The outlook only ever adds to the flat-rule cap, never lifts it. Server: outlook_for / all_outlooks in coast.py, /api/outlooks for the library breaks, core-spot outlooks ride the /api/spots document. Client: outlookCap in surf.js merges with the flat cap; the Water block shows the outlook line. Parameters reach the server three ways (SOCAL_OUTLOOK_PARAMS env, SOCAL_OUTLOOK_PARAMS_FILE env, or an outlook_params.json beside coast.py). STORM LEDGER (added Dec 4, 2026, fixing the day-3 truncation): the gauge feed's trailing windows forget a storm about 72 hours after the rain ends, so coast.py keeps a per-gauge storm ledger at data/storms/ledger.json (public, rain observations only): the largest storm total observed and the latest plausible rain end (observation time minus the dry-window bound, so ages count late, never early). Fitted breaks read the remembered storm for the curve's full 21-day horizon once the windows go quiet; partial breaks keep riding the flat engine alone. Writes go through the feedback store's GitHub token, best-effort, at most the material changes; a missing or failed ledger degrades the outlook to the old gauge-only behavior, never to an error. DEPLOY RULE: every Vercel redeploy must include the compact runtime parameters file as outlook_params.json, or the outlook silently disappears from production. There are two stagings, do not confuse them: Kevin's Mac staging (~/socal-coast-private-staging) holds the fit dataset, the fit and scoring scripts, and the full parameter files; the compact runtime projection deployed to Vercel lives in the agent-side private staging (~/workspace/socal-coast-private/model/outlook-params-runtime.json), built from the Mac's full file. The archive collector needs SOCAL_OUTLOOK_PARAMS_FILE set so the daily snapshot stores the outlooks for live scoring.
- Cold open and favorites (Dec 3, persona panel fixes 3-4): on load the map frames the whole coast (frameHome in surf.js; the favorites' extent instead when favorites exist), and a glass home strip (#homestrip) docked above the lever shows the favorites with live verdicts, or the best spot when there are none. Favorites also list at the top of the empty search state. Keep both: they are how the app answers with no tap and how favorites resurface.

## Phase 3: accounts and habit (plan: research/AUTH_PLAN.md)
- Kevin started Phase 3 on Dec 3, 2026, then put LOGIN ON HOLD the same evening ("lets hold on log in. work on other things"). The plan stands for when he resumes. Accounts are Firebase Auth, Google provider first (Apple later, it needs the paid developer account). Accounts are OPTIONAL FOREVER: no wall, no nag on the cold open, everything works logged out, localStorage stays the offline source of truth. The build order is accounts + favorites sync, then dirty-water alerts, then the 6 AM briefing, then local spot notes.

## Lockdown (Dec 3, 2026)
- The public repo is the receipt book: app code, the daily prediction archive, published results. Private material never enters it: fitted model parameters, the joined BeachWatch dataset and its successors, raw feedback exports, tokens. Those live server-side (Vercel env and functions) or in Kevin's private staging only.
- The runoff outlook model, when built, is server-side only. Client/server parity governs the threshold runoff engine, not the fitted model.
- API CORS is an allowlist (the github.io origin, localhost, "null") in every api/*.py, and /api/spots serves only the buoy fields the app renders. Do not widen either without Kevin's say.
- Licensing: NOTICE at the repo root. Upstream LA Rain portions are BSD-2 (LICENSE); all SoCal Coast additions are Kevin's, all rights reserved. Data and API terms live at docs/terms.html, linked from the Sources tab.

## Water honesty and feedback
- `OUTLETS` in surf.js lists the creek and river-mouth breaks (Santa Ana River, San Juan Creek, Aliso, Salt Creek, Poche, San Mateo, San Onofre). The BeachWatch backtest showed the flat 72h rule fails at these, so their Water block leads with live county status from `/api/county` (server: coast.county_status over ocbeachinfo.com) and phrases the countdown as guidance, never an all-clear. Do not extend the flat "clean" wording to outlet spots.
- Verdict feedback ("Was it? Better / Right / Worse") rendered in the spot sheet until 2026-12-04, when the check-in replaced it; its records are the frozen baseline for the check-in kill criteria. Records live on-device in localStorage `socal-feedback` and POST to `/api/feedback`; the server appends them to `data/feedback/feedback.jsonl` only when `SOCAL_FEEDBACK_GITHUB_TOKEN` is set. Anonymous by design: random device id, spot and hour only.
- Post-session check-in (spec: `research/checkin-build-spec.md`, shipped 2026-12-04) supersedes the feedback row in the sheet: Q1 restates the call and grades it, Q2 size band, Q4 water look. Records live on-device in localStorage `socal-logbook` (the user's private logbook) and POST to `/api/checkin` (same token gate, `data/checkins/checkins.jsonl`). One check-in per break per local day; saving again edits. No coordinates are ever stored or sent.
- Never public, in any version: individual check-ins at any delay, check-in counts per break or day (aggregate presence is a crowd proxy), the logbook or tally or any score about a person, health answers. There is no crowd question and there never will be one; it cannot be graded and protective locals poison it.
- Water clarity reports from the check-in are graded model input for the outlook, never a displayed water verdict. Clarity is not safety.
- `/api/count` is the app's only analytics: counts of logbook and tally opens, server-stamped by day, no device id. Adding a key needs Kevin's explicit approval.

## Verification archive
- `data/archive/<date>.json` is a daily snapshot (our verdicts and inputs, NWS surf zone text, Open-Meteo forecasts as issued, NDBC buoy obs, OC Beachinfo county status), written by `server/collect_archive.py`. It exists because public forecasts are overwritten and can only be scored later if they were saved at the time. Do not delete or rewrite past days. Surfline forecasts are deliberately not archived (terms unchecked).
- Scoring follows `research/scoring-rules.md` (v1 pre-registered 2026-12-04, before any scores existed) and is computed by `server/score_archive.py` into `data/archive/scores.json`. Never change a scoring rule without a new dated version in that file and a restatement of any published numbers.

## Working style
- Verify changes on the rendered page at a phone viewport (390x844), measuring computed styles and geometry, not just code.
- Keep changes scoped. This codebase has a long history of small, verified, single-purpose commits.
