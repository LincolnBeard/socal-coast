# SoCal Coast audit findings

Audit only. Nothing in the repo was changed except this file. Date: 2026-12-03. HEAD: `7c4279b`.

## How this was checked

- I read all of `docs/surf.js`, `server/coast_server.py`, `docs/sw.js`, `docs/index.html`, and the relevant parts of `docs/app.js`, `docs/glass.css` and `docs/style.css`.
- **Runoff parity harness.** I took `runoffStatus`/`stormTotal` verbatim out of `surf.js`, ran them in Node, and ran `runoff_status` imported from `coast_server.py` in Python. Both got the same 21 gauge fixtures, and I diffed the results.
- **Live data probes.** I fetched `api.larain.info/api/gauges` (451 gauges), `/api/manifest` and the rain packs, plus `socal-coast-api.vercel.app/api/{spots,grid,health,icon}`, including response headers.
- **Rendered checks.** I used headless Chrome through the DevTools protocol, emulating a 390x844 device at DPR 3 with touch and an iPhone UA. I ran the live site (GitHub Pages) and a local copy of `docs/`, and measured marker counts, hit-target rects, computed font sizes, play/scrub behaviour and search results.
- **Git history.** I scripted a pass over every commit touching `surf.js`, `glass.css`, `app.js` and `style.css` to check the `?v=` and `CACHE` bumps.

Scratch scripts are in the session scratchpad and are not committed.

## Scope problem to know first

**The server named in CLAUDE.md and in the brief is not in this repo.** `server/coast.py`, `server/api/*.py` and `shots/` do not exist, and git history never had them (`git log --all -- server/coast.py 'server/api/*' shots` is empty). The repo has only `server/coast_server.py`, a stdlib `http.server` app that serves `/api/spots` and `/api/health`. The live Vercel API also serves `/api/grid` and `/api/icon`, and none of that code is here.

So:
- Section 2 (parity) was tested against `coast_server.py`. The live `/api/spots` output has the same schema and reproduces a `coast_server.py` bug byte-for-byte (finding S1), so the deployed engine is very likely the same code. I can't prove that without the source.
- Section 4 covers `coast_server.py` by reading it, and the deployed API only as a black box.
- **Fix:** commit the deployed Vercel source (`server/coast.py`, `server/api/*.py`, `vercel.json`) and the `shots/` scripts, or correct CLAUDE.md. Until then, the parity rule in CLAUDE.md can't be enforced.

---

## 1. Correctness in `docs/surf.js`

### Pin rendering: the 193-marker question

**Answered: surf pins do not duplicate.** The extra markers are upstream LA Rain DOM markers that are hidden but still in the DOM.

- **Evidence.** A live site run at 390x844 gave 197 `.maplibregl-marker` elements:
  - 5 `.pin` (core spots)
  - 29 `.lpin` (library)
  - 123 `.mk.lsr` (storm reports), hidden
  - 28 `.lm` (landmarks), hidden
  - 12 `.mk.chp` (CHP incidents), hidden

  That is 34 surf pins plus 163 upstream markers with `display:none`. The local run (upstream feeds don't load on localhost) gave exactly 34. After three play ticks, which call `paintSpots`, then `paintPins`, it was still 34.
- **Why there is no duplication.** `paintPins` (`surf.js:584-619`) is synchronous, removes every tracked marker first (`:587`), and is the only place that creates `.pin`/`.lpin`.
- **Why the count changes between runs.** `app.js:addMarker` (`app.js:1002-1008`) creates landmark, CHP and storm-report markers even when their layers are off, and only sets `display:none`. The storm-report count follows the weather, which is why one emulator run saw 193 and this one saw 197.
- **Severity: low** (DOM weight, about 160 hidden nodes that move on every map frame).
- **Fix:** in `addMarker`, skip creating markers when the layer is off. For surf, simplest is to not load the `lsr`/`chp` feeds at all (see section 3).

### Confirmed defects

**1.1 Medium: the Escape listener is added again on every `loadSurf()`.** `surf.js:1170-1175`
- `loadSurf` runs on boot, on the 30-minute refresh (`:1190`), after geolocation, and after every add, save or remove of a spot. Each call adds another `keydown` listener, so they pile up over a session.
- Today the effect is idempotent, but this is a leak.
- **Fix:** move the listener out of `loadSurf` and register it once at module scope.

**1.2 Medium: a `loadSurf()` re-entrancy race can drop a newly added spot.** `surf.js:1167-1189`
- Nothing serializes calls. If the 30-minute refresh is in flight when the user adds a spot, the older call can resolve last and overwrite `lastAll` without the new spot. The card and dot vanish until the next load.
- **Fix:** keep a load token: `const t = ++loadSeq; …; if (t !== loadSeq) return;` before `lastAll = all`.

**1.3 Medium: the spot-preview race reopens a stale sheet and can close the wrong one.** `surf.js:78`
- `loadSpot(spot).then(d => openPreviewSheet(d)).catch(() => closeSheet())` doesn't check that this preview is still the one showing. Close the sheet or open another spot before the fetch resolves, and the old preview pops back open. On failure, it closes whatever sheet is open now.
- **Fix:** capture a token or the spot name, and only apply the result if `previewData && previewData.spot === spot`.

**1.4 Medium: the play loop repaints everything every 650 ms.** `surf.js:520-525` → `paintSpots` → `paintPins`, `renderSheet`, `updateChip`
- Each tick does all of this:
  - rebuilds every card's `innerHTML`
  - deletes and recreates all 34 MapLibre markers
  - re-renders the open sheet, which loses its scroll position and focus
  - resets the chip: `updateChip` sets `chipIdx = 0` and restarts its 4.2 s timer, so the chip never rotates during play
- The chip also always shows live `swellFt` (`:1272`), even while a forecast hour is selected.
- **Fix:** during play, update only the per-hour fields (verdict class on pins, card numbers) and leave the chip alone. Feed `updateChip` the `spotView` values.

**1.5 Medium (latent crash): the glance card calls `.toFixed` on a possibly missing 24h value.** `surf.js:1161`
- `best.gauge.in["24h"].toFixed(2)` has no null check. `renderSpot` guards the same field (`:1107`).
- If the best spot's gauge ever publishes `24h: null` or omits it, `paintSpots` throws. Then `loadSurf`'s catch replaces the whole panel with "Surf data could not load".
- Today all 451 live gauges carry `24h`, but the feed already omits `72h` on 318 of them, so a missing window is a known shape.
- **Fix:** `(best.gauge.in["24h"] ?? 0).toFixed(2)`, or check for a number.

**1.6 Low: Reduce Motion users lose the flow field after the first pan.** `surf.js:816-823`, `:809`
- With `REDUCED`, `startFlow` draws one frame after 350 ms. `movestart` then clears the canvas, and nothing redraws: not on `moveend`, and not on scrub.
- **Fix:** under `REDUCED`, call `drawFlow()` on `moveend` and from `syncScrub`.

**1.7 Low: the flow canvas reallocates every frame at fractional DPR.** `surf.js:857`
- The size check compares against `Math.round(W*dpr)`, but the assignment `c.width = W*dpr` truncates. At DPR 1.25 or 1.5 (common Windows laptops) with an odd width, the check fails every frame.
- The canvas is then reallocated and cleared each frame, which kills the comet trails and costs GPU memory churn.
- **Fix:** assign `Math.round(W*dpr)` and `Math.round(H*dpr)`.

**1.8 Low: the coastline mask treats Catalina and Palos Verdes as water.** `surf.js:693-705`
- Checked with the real `isWater`: Avalon, Catalina's interior, the PV hills and Pt Vicente all return `water`. All of them sit inside `FLOW_BOX`, so wash, particles and fronts are drawn over land there.
- **Fix:** add a small land polygon list (Catalina, PV) to `isWater`, or extend `COAST` around PV.

**1.9 Low: the wind dial never uses its cross-shore color.** `surf.js:1086` vs `:192`
- The dial checks for `label === "Sideshore"`, but `windClass` returns `"Cross-shore"`, so cross-shore wind always draws gray instead of amber.
- **Fix:** compare against `"Cross-shore"`.

**1.10 Low: missing wind speed is scored as "Light".** `surf.js:189`, `:355`
- `windClass(dir, null)` returns `{label:"Light", good:1}` because `null < 6` is true. That happens if Open-Meteo returns `current` with a null speed: the spot gets an offshore-quality bonus line and "light wind at 0 mph".
- `coast_server.py:150` handles this correctly, so the two scorers differ here.
- **Fix:** `if (mph == null) return null` before scoring wind.

**1.11 Low: the scrub knob drifts while the selection is "Now".** `surf.js:439`
- `syncScrub` only writes `r.value` when `selIdx != null`. While on "Now", the knob stays at the load hour as the day goes on.
- Separately, `nowIdx()` is device-local hours, but the series is indexed in `America/Los_Angeles` (`timezone=` in `:325-326`). Outside Pacific time, "now" points at the wrong hour.
- **Fix:** set `r.value = nowIdx()` in the null branch, and compute `nowIdx` from an LA-zone `Intl.DateTimeFormat`.

**1.12 Low: the play button's `aria-label` never changes.** `surf.js:510`, `:518`
- Measured: while playing it still reads "Play the forecast".
- **Fix:** set `aria-label` to "Pause"/"Play" (and `aria-pressed`) in `startPlay`/`stopPlay`.

### Search: library matching, Nominatim fallback, in-capsule morph

**1.13 Medium: the `aka` match is two-way, which causes false positives.** `surf.js:68`
- `n.includes(a)` means any query that merely contains an alias matches. Measured: the query `east street` returned T-Street (eas**t street**) first. `1204 Main St` matches 204s.
- **Fix:** match aliases one way (`a.includes(n)`), or on word boundaries (`new RegExp("\\b" + a + "\\b")`).

**1.14 Medium: Nominatim results are not limited to the region.** `surf.js:659`, `:1372`
- Measured: `east street` returned Somerset (UK), Kendall County (TX), St Croix and London. A pick then opens a "preview" with Open-Meteo marine data for that location.
- **Fix:** add `&countrycodes=us&viewbox=-118.65,33.95,-117.2,33.1&bounded=1`.

**1.15 Low: in the add-spot form, a Nominatim failure throws away library matches.** `surf.js:658-679`
- The `try` wraps both the fetch and the rendering, so a geocoder error shows "The address lookup did not answer" even when `libMatch` had hits. `runSearch` (`:1372`) handles this correctly.
- It also calls `syncSearchCard()` (`:655`), which belongs to the other search UI.
- **Fix:** copy `runSearch`'s `try { rs = … } catch {}` pattern.
- **Note:** this form lives in `#tab-surf`, whose tab button is hidden (`glass.css:360`), so it is effectively unreachable now. It could be deleted instead.

**1.16 Low: concurrent searches can race.** `surf.js:1363-1387`
- Two quick Enters: a slower first Nominatim answer can overwrite the second.
- **Fix:** guard with a sequence token.

**1.17 Low: the in-capsule search field has no accessible name.** `surf.js:1254`
- Measured: `.so-in` has `aria-label=null` and only a placeholder. Its font is 16px, so the iOS focus zoom is correctly avoided.
- **Fix:** add `aria-label="Search for a spot"`, `type="search"` and `enterkeyhint="search"`.

**Morph itself:** clean. `openSearch` and `closeSearch` toggle `#brand.searching`, and Escape and Cancel both close it. Measured: the header buttons hide while searching and come back on close.

### Favorites and custom spots (localStorage)

**1.18 Medium: there is no de-duplication, and spots are keyed by name.**
- Where: `surf.js:571` (map tap), `:666`, `:674` (add form), `:1326` (sheet save).
- Problems:
  - Adding the same place twice gives duplicate entries, cards and pins.
  - A custom spot can reuse a core name (`"Huntington Pier"`). Then `serverSpots[spot.name]` gives it buoy data, `favs` collide, and `removeCustomSpot` (`:630`) deletes every spot with that name.
  - The map tap always defaults the name to "My spot", so the second "My spot" collides with the first.
- **Fix:** give custom spots an `id` and key favorites and removal on it. Reject or auto-suffix names that are already taken.

**1.19 Low: stored values aren't shape-checked.** `surf.js:626`, `:684`
- `JSON.parse` output isn't checked to be an array. A corrupted value (`{}`) makes `allSpots()` or `favs.includes` throw on boot.
- **Fix:** `Array.isArray(x) ? x : []`.

**1.20 Low: the library-pin favorite style is dead code.** `surf.js:614`
- A library spot can only become a favorite by being saved as a custom spot. Saving it suppresses its library pin (`:611`), so `.lpin.fav` never renders. Harmless.

### Spot sheet

Opening, closing, the scrim, Escape, the × button (44x44, measured), the all-spots rows (44pt min) and saving from a preview all work. The only issues are 1.3, 1.4 and two small ones:

- **Low: the sheet never opens after adding from a map tap.** `surf.js:575` sets `sheetName` but doesn't open the sheet, so a successful map-tap add has no visible confirmation besides a new dot.
- **Low: extra verdict strings.** "Loading" and "No data" are shown in the verdict slot (`surf.js:77`, `:198`). CLAUDE.md says verdict labels are exactly the three. These are states rather than verdicts, but they render in the same pill. Flagging the rule, not proposing a change.

### Flow field (wash renderers, fronts, particles)

Covered by 1.6, 1.7 and 1.8. Otherwise clean on reading:
- All four wash modes render from the same field, and the feather is applied once per `(idx, mode)`.
- Fronts are skipped below z8.3, and particles respawn off-box or on land.
- `vec()` averages unit vectors before normalising, which is correct for direction interpolation.
- I could not check that `/api/grid` orders points the way `flowAt` expects (y-major, x-minor, 9x6), because that server code is missing. The live grid has 54 points, which matches 9x6.

**Suspicion:** if `fetchFlow()` fails (server down and Open-Meteo rate-limited), `flowGrid` stays null and nothing retries until reload (`surf.js:708-731`).

---

## 2. Runoff parity: `docs/surf.js` vs `server/coast_server.py`

**Result: the states match on every edge case the brief asks about. There are two real divergences on other inputs, and both engines share one serious defect.**

### Harness output

Each cell is state / hours_left / storm total.

| Case | Python | JS | Match |
|---|---|---|---|
| 72h published as `null`, wet 24h/48h | dirty / 66 / 0.6 | dirty / 66 / 0.6 | yes |
| 72h `null`, dry | clean / – / 0.2 | clean / – / 0.2 | yes |
| 72h key absent (the live feed's real shape) | dirty / 71 / 0.3 | dirty / 71 / 0.3 | yes |
| All windows zero | clean / – / 0 | clean / – / 0 | yes |
| All windows `null` | clean / – / 0 | clean / – / 0 | yes (both questionable, see P3) |
| Rain in last hour, 1h = 0.01 | dirty / 71 | dirty / 71 | yes |
| Rain in last hour, 1h = 0.015 | dirty / 72 | dirty / 72 | yes |
| Rain in last hour, 1h = 0.02 | raining | raining | yes |
| Last-hour rain but storm < 0.25 | clean | clean | yes |
| Storm total exactly 0.25 (72h) | dirty / 66 | dirty / 66 | yes |
| Exactly 0.25 only in 48h, 72h null | dirty / 71 | dirty / 71 | yes |
| 0.2499 | clean | clean | yes |
| 0.25000000000000006 | dirty / 72 | dirty / 72 | yes |
| Dry 48h, wet 72h | dirty / 24 | dirty / 24 | yes |
| String values (`"0.5"`) | clean | clean | yes |
| Negative sentinel (-9999) | clean | clean | yes |
| 7d garbage only | clean | clean | yes |
| Non-monotonic: 1h wet, 3h dry | raining | raining | yes |
| **Empty window dict `{}`** | **unknown** | **clean** | **no** |
| **Boolean value (`"1h": true`)** | **raining** | **dirty / 72** | **no** |
| `in: null` | unknown | (not rendered) | equivalent |

The 0.25 threshold is inclusive in both engines (`<` clean). It is exactly representable, so there is no float edge at the boundary.

### Divergences

**P1. Medium: an empty window dict is "unknown" on the server but "clean" in the browser.**
- Where: `coast_server.py:127` (`if not gauge_in`) vs `surf.js:253` (`if (!g)`), reached from `surf.js:1098` (`d.gauge && d.gauge.in`, and `{}` is truthy).
- A gauge with no windows shows "clean. 0.00 in over the last 72 hours" in the app and `unknown` in the API.
- **Fix (both, keep parity):** treat a dict with no numeric 24h/48h/72h value as `unknown`. Then the JS call site renders "unknown" instead of hiding the block.

**P2. Low: booleans count as numbers in Python.**
- Python's `isinstance(True, (int, float))` is true, so `_present` counts `true` as 1.0. JS `typeof === "number"` rejects it.
- The live feed has no booleans, so this is theoretical.
- **Fix:** `isinstance(v, (int, float)) and not isinstance(v, bool)` in `coast_server.py:111`.

### Shared defect (parity holds, both are wrong)

**P3. High: the engine clears early when a gauge has no 72h window, which breaks its "never early" promise.**
- Where: `coast_server.py:114-121`, `surf.js:220-227`.
- **What the live feed actually publishes:** `72h` is absent on 318 of 451 gauges, while `96h` is present on all 451. `stormTotal` uses only 24h/48h/72h.
- **Failure:** on a gauge without 72h, rain that fell 48 to 72 hours ago is invisible. Storm total reads 0 and the spot is called "clean" while still inside the 72-hour advisory.
- **Live example:** Fremont Canyon (one of San Clemente's three candidate gauges) reads 48h = 0.02 and 96h = 0.25. Whether that rain fell inside 72h can't be known, and the engine assumes it didn't.
- **Fix (both, same commit):** when `72h` is absent or null, use `96h` as the storm total. Cumulative totals are non-decreasing, so 96h ≥ 72h, which clears late rather than early. Add `96h` to the dry-window list too.
- This shifts `clean`/`dirty` outcomes, so it needs the parity note CLAUDE.md requires.

**P4. Medium: "no data" reads as "clean" in both engines.** All windows `null`, all zero, or negative sentinels all return `clean`.
- **"All zeros" is the brief's named case.** Both engines call it clean. The wettest-of-three gauge pick (`pick_gauge` / `pickGauge`) mostly hides this: Newport Yacht Basin, the nearest gauge to every north spot, is an all-zeros water-level station and loses to its neighbours.
- **But if all three are dead or zero,** the app tells a surfer the water is clean.
- **Fix:** return `unknown` when no 24h/48h/72h/96h value is a finite number ≥ 0. Optionally exclude gauges whose `season` is 0 while neighbours are wet.

### Notes

- **The frontend never reads the server's runoff.** `surf.js:344-352` takes only `srv.buoy`, and `runoffStatus` always runs client-side against `api.larain.info`. So the server's runoff values only reach API consumers, and parity drift wouldn't show in the app.
- **The clock anchors differ.** The server computes `clears_at` from `build()` time and caches it for up to 10 minutes. The client computes from `Date.now()`. Same state, `hours_left` can differ by under 1 h.
- **Gauge distance ignores latitude scaling.** `pick_gauge` and `pickGauge` rank on raw degrees² (`coast_server.py:239`, `surf.js:237`). It's identical in both, and harmless at this latitude, but San Clemente's three candidates are all inland gauges more than 25 km away (Silverado Canyon, Newport Yacht Basin, Fremont Canyon). That is a coverage problem, not a parity one.

---

## 3. Dead upstream code still reachable from the surf UI

| System | Reachable? | Path / reason |
|---|---|---|
| **Raindrops canvas** (`#drops`, `app.js:1301-1335`) | **Yes, can turn on automatically** | `surf.js:142-153` `autoDrops()` checks the "drops" layer box when any coastal gauge shows rain. The only off switch, Layers → "Falling raindrops", is hidden by `glass.css:310` (`#tab-layers > :not(.surf-layers)`), so on a rainy day the user gets drops with no visible way to turn them off. Separately, `animateDrops` runs `requestAnimationFrame` every frame forever (`app.js:1668`), returning early when the layer is off. **Medium.** Fix: drop `autoDrops`, or add a Raindrops toggle to `.surf-layers`. |
| **Rain frames / manifest** (`app.js:1542`) | **Yes, network** | `loadManifest()` at boot and every 30 s downloads all radar, nowcast, HRRR and hourly packs whether or not the rain layer is on. Measured: about 965 KB per cold load (radar 171 KB, hourly 693 KB, hrrr 49 KB, nowcast 52 KB), plus re-syncs on every manifest change. **Medium** for battery and data on phones. Fix: skip `syncKind` while `!layerOn("rain")` and load lazily when "Classic radar" is turned on. |
| **Burn scars** | No (UI); yes (network) | `PRESETS.surf.burn = 0`, and the toggle is hidden by CSS. `?view=flood` maps to `applyPreset("surf")` (`surf.js:1488`), and `#modes` is `display:none !important` (`glass.css:237`). The feed is still fetched every 30 min (`app.js:1677`) and `updateBurn` computes cells. **Low.** |
| **Power outages** | No (UI); yes (network) | Same pattern: preset 0, toggle hidden, polled every 5 min (`app.js:1676`). **Low.** |
| **CHP, storm reports, landmarks** | No (UI); yes (DOM and network) | Hidden markers are still created (section 1). Storm reports and CHP are polled every 2 to 5 min. **Low.** |
| **Hover readout** | No | `hoverReadout` returns on its first line (`app.js:1282`) and `#hover` is `display:none !important` (`glass.css:303`). The desktop `mousemove` handler (`app.js:1275`) still runs `queryRenderedFeatures` on every move, which costs a little but shows nothing. |
| **Rain cell popup** (`popupPoint`) | No | It returns immediately (`app.js:1215`). Side effect: NWS alert polygons (`alerts-f`, which the surf preset turns on) are drawn but can't be tapped for details, because their click path goes to `popupPoint`. **Low.** |
| **Upstream keyboard shortcuts** (`app.js:1645-1656`) | **Yes** | The global `keydown` handler is still live (desktop and hardware keyboards): **T** starts the TV tour through the hidden button, flying the map between "wettest spots" every 11 s (`app.js:1495`). **Space** fires the hidden rain play, and its `preventDefault()` stops Space from activating a focused surf button (star, play, sheet rows), because only `input, textarea` are exempt. **←/→** step the hidden rain clock. **U/C/M/N** change hidden state. **Medium** (keyboard accessibility). Fix: return early from that handler when `document.body.classList.contains("surf-on")` or always, or exempt `button, [role=button], a`. |
| **Drawer internals** (Live tiles, feed, ASOS table, Forecaster AFD) | No (UI) | The tab buttons are hidden (`glass.css:238`). `showTab("live")` is called for non-surf modes, but `showTab("layers")` follows at boot (`surf.js:1493`). `updateTiles`, `updateFeed` and `updateAsosTable` still render into hidden DOM on every feed load. **Low.** |
| **Season, flash index, palette, units, `#lever`** | No (UI except keyboard) | `#lever` and `#btn-units`/`#btn-tv` are `display:none !important` (`glass.css:260-261`). The only path is keyboard: see the shortcuts row. |

---

## 4. Server (`server/coast_server.py`, and the deployed API as a black box)

### Confirmed defects

**S1. Medium: the tide is wrong on any non-Pacific host, and this is live in production.** `coast_server.py:245-258`
- `next_tide()` builds `begin_date` from the host's local date and parses NOAA's `lst_ldt` local time with `.astimezone()`, which uses the host zone.
- **Reproduced:**
  - `TZ=UTC` gives `{'kind':'Low','ft':1.416,'when':'2026-12-03T23:15:00+00:00'}`.
  - `TZ=America/Los_Angeles` gives `{'kind':'High','ft':3.615,'when':'2026-12-03T17:49:00-08:00'}`.
- **Live `/api/spots` returns exactly the UTC (wrong) value**, so Vercel runs this bug.
- On a UTC host, `begin_date` also rolls to tomorrow after 4 PM PT, the same bug `surf.js:308-310` already fixed client-side.
- The app doesn't display the server tide, but the API is public.
- **Fix:** `ZoneInfo("America/Los_Angeles")` for both `now` and the parse. Begin yesterday.

**S2. Medium: a total upstream failure replaces the last good response.** `coast_server.py:261-305`, `:315-326`
- Every source in `build()` has its own `try/except`, so `build()` never raises. When NDBC, NOAA, Open-Meteo and the gauges are all down, it returns spots with `buoy: null` and "No data" verdicts.
- `spots_body` caches that response, overwriting the last good one for 10 minutes. The docstring and README promise the opposite ("served stale rather than an error").
- **Fix:** have `build()` raise, or return a "degraded" flag, when buoys and gauges are both empty, so `spots_body` keeps the previous body. Better, merge per source: keep the last good buoy, gauge set and tide independently.

**S3. Medium: requests serialize behind a lock that can be held for minutes.** `coast_server.py:316-321`
- `_lock` is held across `build()`, which makes about 12 sequential fetches (3 buoys, gauges, tide, 2 NWS, 5 Open-Meteo), each with a 20 s timeout. That's up to about 240 s with every request queued behind it.
- Under Vercel the function timeout will cut it off first, and the response becomes a platform 504, not this handler's JSON 502.
- **Fix:**
  - Fetch in parallel (`ThreadPoolExecutor`) with 5 to 8 s timeouts.
  - Fetch the five spots' wind in one Open-Meteo multi-location call.
  - Serve stale while one thread refreshes.

**S4. Medium: there's no staleness check on buoy rows.** `coast_server.py:71-97`
- The first data row is used whatever its age. If 46222 stops reporting, the last row (NDBC keeps 45 days) is shown as "Buoy 46222 (NDBC)" and scored as current.
- **Fix:** return `None` when `time_utc` is older than about 3 h.

**S5. Low: zero and missing values get mishandled in buoy parsing.** `coast_server.py:90-95`
- `if num(5)` treats a real `0.0` as missing.
- `swell_dir` passes NDBC's `"MM"` through as a direction label, and the client renders it (`surf.js:352`, `:1066`).
- **Fix:** `is not None` checks, and map `"MM"` to `None`.

**S6. Low: cache headers are missing in the code and minimal in production.**
- `coast_server.py:338-343` sends no `Cache-Control`.
- Live responses send `cache-control: public` with no `max-age`. Vercel's edge does cache them (second request `x-vercel-cache: HIT`, `age: 6-8`), so the edge TTL is configured somewhere outside this repo.
- Browsers get no explicit freshness, and the "30 min edge cache" in the `surf.js:710` comment can't be verified from the repo.
- **Fix:** send `Cache-Control: public, max-age=300, s-maxage=600, stale-while-revalidate=1800` for `/api/spots`, and longer for `/api/grid`.

**S7. Low: errors leak exception text.** `coast_server.py:344-351`
- The 502 body is `{"error": str(e)}`, which can include upstream URLs and internals.
- **Fix:** log `e` and return a fixed message.

### Upstream-down behaviour (by reading)

| Upstream down | `coast_server.py` | Client (`surf.js`) |
|---|---|---|
| NDBC | `buoy: null` and "No data" verdict, then S2 caches it | Falls back to the Open-Meteo model and labels the source "Offshore model". OK. |
| NOAA tides | `tide_next: null` | `nextTide` returns null and the tide shows "—". OK. |
| Open-Meteo | Wind label null, scoring continues | Cards still render from the buoy when the server is up. With both down: "No data". The flow field stays empty with no retry (1.x suspicion). |
| Gauges (`api.larain.info`) | `runoff: unknown` | `pickGauge` returns null, so no Water block. Silent. Acceptable, but the user can't tell "unknown" from "not shown". |
| NWS | `nws: null` | `paintNWS` clears the card. OK. |

---

## 5. Web quality

### Service worker (`docs/sw.js`)

**W1. High: old caches are never deleted, and `caches.match` searches all of them, oldest first.** `sw.js:12`, `:22`
- `activate` only calls `clients.claim()`. Every `CACHE` bump (now v25) leaves the previous caches in place.
- `caches.match(request)` on `CacheStorage` searches caches in creation order, so an entry in the oldest cache wins.
- **Result:** the unversioned URLs are frozen at whatever version each returning user first installed, whatever `CACHE` says. That covers `style.css`, `tokens-dark.css`, `tokens-light.css`, `config.js`, `icon.svg` and `manifest.webmanifest`, all precached in every version. The comment's remedy ("bump CACHE here too") does not work.
- **Fix, both parts:**
  - In `activate`, delete every key `!== CACHE`.
  - Match within the current cache: `caches.open(CACHE).then(c => c.match(req))`.
  - Also version `style.css` and the token CSS in `index.html`.

**W2. Medium: the "offline shell" doesn't work offline.** `index.html:18`, `:176`
- MapLibre JS and CSS load from unpkg, and the service worker never intercepts cross-origin requests (`sw.js:15`).
- Offline, `maplibregl` is undefined. `app.js` throws at `new maplibregl.Map`, and the page is a blank shell with a broken header.
- **Fix:** self-host MapLibre under `docs/vendor/` and precache it, or precache the two unpkg URLs explicitly with CORS. Alternatively, stop promising offline.

**W3. Low: error responses get cached.** `sw.js:17-19`, `:23-25`
- Navigations and statics are written to the cache without checking `r.ok`. A 404 or 5xx from Pages can become the offline `index.html` or a cached static.
- The precache entries `./surf.js`, `./app.js` and `./glass.css` are unversioned, and the page never requests them (it requests `?v=N`), so they are dead weight. Each new `?v=` adds an entry that is never evicted.
- **Fix:** `if (r.ok)` before `put`, and precache the exact versioned URLs.

### Version bump discipline

- **`?v=` bumps are good.** Of 54 `surf.js` commits, 4 lacked a bump. For `glass.css` it was 2 of 49, and for `app.js` 1 of 9. All of those misses are the first day's commits (v0, v1, v1.1, v1.2, 2026-12-01), before the scheme existed. **Every commit since has bumped.**
- **`CACHE` bumps:** 59 of 84 deploy-relevant commits didn't bump it, again concentrated before the rule existed. Recent commits (`f133366`…`be252f2`) bump it consistently.
- **The rule doesn't cover everything served.** `style.css` and the token CSS have no `?v=` (`index.html:19-21`), so a token regeneration never reaches existing users (see W1).
- **Fix:** add `?v=` to all same-origin CSS and JS. A pre-commit check in `shots/` or `tools/` could diff staged files against `index.html` versions.

### Accessibility

All measured at 390x844 in emulation.

**A1. Medium: pinch-zoom is disabled.** `index.html:5`, `surf.js:81`
- `maximum-scale=1, user-scalable=no` plus `gesturestart` `preventDefault()` blocks page zoom. That fails WCAG 1.4.4, Resize Text.
- **Fix:** remove `maximum-scale` and `user-scalable`. The 16px input rule (`glass.css:564-567`) already prevents the iOS focus zoom these were probably added for.

**A2. Medium: several hit targets are under 44pt.**

| Element | Measured | Where |
|---|---|---|
| `.lpin` library dots | 30x30 (16 to 18 visible) | `glass.css:498` |
| `#sc-range` slider | 5px tall track, 20px thumb | `glass.css:454-455` |
| `.star` favorite | 36x36 | |
| `#btn-search`, `#btn-theme`, `#btn-panel` | 40x40 | |
| `#sc-now` | 55x40 | |
| `#bestchip` | 34 tall | |
| `.so-cancel` | 56x34 | |
| Search result rows | 38 tall | |
| MapLibre geolocate control | 29x29 | |

- `.pin` (44x44) and `.sheet-x` (44x44) pass.
- **Fix:**
  - Set `.lpin` to 44x44; the visible dot is a `::before`, so this is free.
  - Give the range input a 44px-tall box, keeping its visual track as background.
  - Give the header buttons, star and chip `min-height: 44px`.
- Also, `#sc-now` is meant to be hidden on mobile (`glass.css:324`), but `#scrub #sc-now { display:block }` (`glass.css:442`) has higher specificity, so it shows. Decide which one you want.

**A3. Medium: text below 11pt in the spot sheet.**

| Text | Size | Where |
|---|---|---|
| Dial "N" | 7px | `glass.css:275` |
| Day-line hour labels | 9.5px | `glass.css:220` |
| "Quick check" and "NWS" labels (`.g-k`) | 10.5px | `glass.css:122` |
| "Water" (`.w-k`) | 10.5px | `glass.css:252` |
| Search "surf spot" tag | 10px | |
| MapLibre attribution / scale | 9 to 10px | MapLibre default |

- **Fix:** raise these to 0.6875rem (11px) minimum. The dial "N" could become an 11px label outside the ring.

**A4. Low (verified only partly): focus visibility.**
- A global `:focus-visible { outline: 2px solid … }` exists (`glass.css:562`).
- **Not proven:** I could not trigger the `:focus-visible` state in automation after pointer interaction, so it's unverified on map pins in particular. MapLibre marker elements also sit under transformed containers, where outlines can clip.
- Space is broken for keyboard users anyway (section 3, shortcuts row).
- **Suggested:** a manual Tab pass in Safari.

**A5. Low: accessible-name gaps.** `.so-in` has none (1.17). The play button's label never changes (1.12).

### iOS in-app WKWebView and Safari

Most of these are suspicions from reading. I had no device or WKWebView harness.

- **Confirmed by reading, low:** `style.css:244` (the GitHub link) has unprefixed `backdrop-filter` only, so there's no blur before Safari 18. Every `glass.css` use is prefixed.
- **Suspicion, medium: the scroll-hold fights WKWebView.** `surf.js:82-93`
  - Each scroll event and every `focusout` calls `scrollTo(0,1)`.
  - In WKWebView-based in-app browsers (Instagram, Gmail, Slack), the toolbar model differs and keyboard dismissal fires `focusout`. Expect jumpiness when the search keyboard closes.
  - `window.__probe` is still referenced after "Remove probe scaffolding" (`dec414b`).
  - **Fix:** limit this to standalone or Safari (`navigator.standalone` or a `display-mode` media query), and remove the `__probe` branches.
- **Suspicion, medium: storage and service worker in WKWebView.**
  - Many in-app browsers use a non-persistent website data store, so favorites and custom spots (localStorage-only, `surf.js:625-684`) disappear between sessions with no warning.
  - Service workers aren't available in WKWebView outside App-Bound Domains. Registration is feature-detected (`surf.js:1177`), so nothing breaks; the page just won't work offline there.
  - **Fix:** detect failed persistence (write, then read back) and tell the user saved spots are device-local and may not stick in in-app browsers. Offer "Open in Safari".
- **Suspicion, low: `100lvh`/`dvh` layout.** `glass.css:180`, `286-295`, `315`, `379` rely on these (iOS 15.4+). Fine for Safari 26. Older in-app WebViews on iOS < 15.4 would fall back to auto heights.
- **Suspicion, low: geolocation.** `surf.js:165-183` asks for location 1.2 s after first load. In in-app browsers that's the host app's prompt, and denial is silent, which is acceptable.

---

## Summary

### Confirmed defects

| # | Severity | Where | One-line fix |
|---|---|---|---|
| P3 | **High** | `coast_server.py:114`, `surf.js:220` | Use `96h` when `72h` is absent; the live feed lacks 72h on 318 of 451 gauges, so the engine clears early. Mirror in both files. |
| W1 | **High** | `sw.js:12`, `:22` | Delete old caches on activate and match only the current cache. Unversioned CSS and config are frozen for returning users. |
| — | **High (process)** | repo | Deployed server (`coast.py`, `api/*.py`) and `shots/` are missing from the repo. |
| S1 | Medium | `coast_server.py:245` | Pacific-zone dates for tides. The live API returns the wrong next tide. |
| S2 | Medium | `coast_server.py:261`, `:315` | Don't cache a fully degraded build over the last good one. |
| S3 | Medium | `coast_server.py:316` | Fetch in parallel with short timeouts; don't hold the lock across fetches. |
| S4 | Medium | `coast_server.py:71` | Reject buoy rows older than about 3 h. |
| P1 | Medium | `coast_server.py:127`, `surf.js:253` | `{}` means unknown in both engines. |
| P4 | Medium | both engines | No numeric windows means unknown, not clean. |
| 1.1 to 1.5 | Medium | `surf.js` | Escape-listener leak, `loadSurf` race, preview race, play-tick full repaint, glance `.toFixed` crash path. |
| 1.13, 1.14 | Medium | `surf.js:68`, `:1372` | Alias match is two-way; Nominatim isn't limited to the region. |
| 1.18 | Medium | `surf.js:571`, `:1326` | De-duplicate custom spots; key them by id, not name. |
| §3 drops | Medium | `surf.js:142` | Auto-enabled raindrops have no visible off switch. |
| §3 manifest | Medium | `app.js:1542` | About 965 KB of rain frames on every load while the rain layer is off. |
| §3 keys | Medium | `app.js:1645` | Upstream shortcuts are live: T starts the TV tour, Space is swallowed on buttons. |
| W2 | Medium | `index.html:176` | The offline shell can't load MapLibre. |
| A1 to A3 | Medium | `index.html:5`, `glass.css` | Zoom blocked; targets under 44pt; text under 11pt. |
| the rest | Low | see sections | |

### Suspicions, not proven

- `/api/grid` point ordering vs `flowAt`'s expectation: the code isn't in the repo.
- Flow grid never retries after a failure.
- Day-boundary and DST offsets in the 6-day scrubber.
- Focus-visible on map pins.
- WKWebView scroll-hold jank and non-persistent storage.

### Clean

- **Pin rendering:** surf pins never duplicate (34 stable across play). The 193 or 197 count is hidden upstream markers.
- **Runoff parity on every edge case the brief named:** 72h null, all zeros, rain inside the last hour, exactly 0.25 in.
- **The in-capsule search morph.**
- **The flow wash renderers' internal logic.**
- **`?v=` bump discipline since 2026-12-01.**
- **Copy rule:** "beginner" appears nowhere in `docs/` or `server/`.
