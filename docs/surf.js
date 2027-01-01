/* SoCal Coast: Surf mode + Rain / Surf / Flood mode capsule.
   Standalone layer on top of the upstream LA Rain frontend. It talks to the
   layer checkboxes and panel tabs through the DOM, so upstream app.js stays
   untouched. Data: Open-Meteo Marine + Forecast (no key, CORS open), NOAA
   tides (station 9410580, Newport), the NWS Surf Zone Forecast for Orange
   County, and rain gauges for our runoff engine (72 hour clock, see
   runoffStatus). When window.SOCAL_API points at our own data server
   (server/coast_server.py), measured NDBC buoy swell replaces the model
   swell and each card labels its source. */
(() => {
  "use strict";
  const API = (window.LARAIN_API || "https://api.larain.info").replace(/\/$/, "");
  const SOCAL_API = (window.SOCAL_API || "").replace(/\/$/, "");
  const M2FT = 3.28084;
  // Build stamp shown in Sources for on-device diagnosis
  // (Kevin 2026-12-18). Keep in step with the surf.js ?v= in
  // index.html and CACHE in sw.js on every version bump.
  const SURF_BUILD = "surf.js v140 · shell v122";
  const SPOTS = [
    { name: "Blackies / Newport Pier", lat: 33.607, lon: -117.929 },
    { name: "Newport, low 30s", lat: 33.618, lon: -117.945 },
    { name: "Huntington Pier", lat: 33.655, lon: -118.003 },
    { name: "Crystal Cove", lat: 33.575, lon: -117.842 },
    { name: "San Clemente Pier", lat: 33.418, lon: -117.622 },
  ];
  // The spot library: the named breaks on this coast, following
  // Surfline's spot taxonomy (Seal Beach to Trestles), so search finds
  // real breaks, not just street addresses. Coordinates are the break's
  // position (geocoded, then checked against the coastline; the
  // Trestles-zone pins are approximate, they are trail-access breaks).
  // Entries that sit on a core spot open that spot; the rest open as
  // previews with live model conditions, saveable like any found spot.
  const SPOT_LIBRARY = [
    { name: "Seal Beach Pier", area: "Seal Beach", lat: 33.7396, lon: -118.1065 },
    { name: "Bolsa Chica", area: "Huntington Beach", lat: 33.6985, lon: -118.0510 },
    { name: "Huntington Cliffs", area: "Huntington Beach", lat: 33.6736, lon: -118.0256, aka: ["dog beach", "goldenwest"] },
    { name: "Huntington Beach Pier", area: "Huntington Beach", lat: 33.655, lon: -118.003 },
    { name: "Magnolia Street", area: "Huntington Beach", lat: 33.6392, lon: -117.9746 },
    { name: "River Jetties", area: "Newport Beach", lat: 33.6295, lon: -117.9565, aka: ["river mouth", "santa ana river"] },
    { name: "56th Street", area: "Newport Beach", lat: 33.6239, lon: -117.9459 },
    { name: "54th Street", area: "Newport Beach", lat: 33.6237, lon: -117.9445 },
    { name: "40th Street", area: "Newport Beach", lat: 33.6197, lon: -117.9345 },
    { name: "36th Street", area: "Newport Beach", lat: 33.6170, lon: -117.9341 },
    { name: "Blackies", area: "Newport Beach", lat: 33.607, lon: -117.929, aka: ["blackie's"] },
    { name: "Newport Pier", area: "Newport Beach", lat: 33.6065, lon: -117.9275 },
    { name: "15th Street", area: "Newport Beach", lat: 33.6072, lon: -117.9206 },
    { name: "The Wedge", area: "Newport Beach", lat: 33.5932, lon: -117.8825, aka: ["wedge"] },
    { name: "Corona del Mar", area: "Newport Beach", lat: 33.5939, lon: -117.8765, aka: ["big corona"] },
    { name: "Crystal Cove", area: "Newport Beach", lat: 33.575, lon: -117.842 },
    { name: "Crescent Bay", area: "Laguna Beach", lat: 33.5456, lon: -117.8023 },
    { name: "Rockpile", area: "Laguna Beach", lat: 33.5438, lon: -117.7905 },
    { name: "Thalia Street", area: "Laguna Beach", lat: 33.5362, lon: -117.7779 },
    { name: "Agate Street", area: "Laguna Beach", lat: 33.5291, lon: -117.7726 },
    { name: "Brooks Street", area: "Laguna Beach", lat: 33.5091, lon: -117.7490 },
    { name: "Aliso Beach", area: "Laguna Beach", lat: 33.5083, lon: -117.7518, aka: ["aliso creek", "aliso"] },
    { name: "Salt Creek", area: "Dana Point", lat: 33.4788, lon: -117.7237, aka: ["gravels"] },
    { name: "Doheny State Beach", area: "Dana Point", lat: 33.4602, lon: -117.6768, aka: ["doho"] },
    { name: "Poche Beach", area: "Capistrano Beach", lat: 33.4412, lon: -117.6460 },
    { name: "204s", area: "San Clemente", lat: 33.4249, lon: -117.6141, aka: ["204"] },
    { name: "San Clemente Pier", area: "San Clemente", lat: 33.418, lon: -117.622 },
    { name: "T-Street", area: "San Clemente", lat: 33.4162, lon: -117.6176, aka: ["t street"] },
    { name: "San Clemente State Beach", area: "San Clemente", lat: 33.4039, lon: -117.6017 },
    { name: "San Onofre", area: "San Onofre", lat: 33.3730, lon: -117.5660, aka: ["old man's", "old mans", "san o"] },
    { name: "Cottons", area: "Trestles", lat: 33.3935, lon: -117.5995 },
    { name: "Upper Trestles", area: "Trestles", lat: 33.3895, lon: -117.5970, aka: ["uppers"] },
    { name: "Middles", area: "Trestles", lat: 33.3873, lon: -117.5953 },
    { name: "Lower Trestles", area: "Trestles", lat: 33.3853, lon: -117.5937, aka: ["lowers"] },
    { name: "Church", area: "Trestles", lat: 33.3800, lon: -117.5900 },
  ];
  // Creek and river-mouth breaks. The BeachWatch backtest (research/
  // beachwatch-backtest.md) showed the flat 72 hour rule fails at
  // these: samples keep failing past the clock after most storms, and
  // the county lifts postings on passing samples, not on the clock.
  // At these spots the Water block leads with live county status and
  // the countdown is phrased as guidance. match: substrings looked for
  // in the county postings text from /api/county.
  const OUTLETS = {
    "River Jetties": { drain: "the Santa Ana River", match: ["santa ana river", "huntington state beach"] },
    "Salt Creek": { drain: "Salt Creek", match: ["salt creek"] },
    "Aliso Beach": { drain: "Aliso Creek", match: ["aliso"] },
    "Poche Beach": { drain: "Poche Creek", match: ["poche"] },
    "Doheny State Beach": { drain: "San Juan Creek", match: ["doheny", "san juan creek"] },
    "San Onofre": { drain: "San Onofre Creek", match: ["san onofre"] },
    "Cottons": { drain: "San Mateo Creek", match: ["san mateo", "trestles"] },
    "Upper Trestles": { drain: "San Mateo Creek", match: ["san mateo", "trestles"] },
    "Middles": { drain: "San Mateo Creek", match: ["san mateo", "trestles"] },
    "Lower Trestles": { drain: "San Mateo Creek", match: ["san mateo", "trestles"] },
    "Church": { drain: "San Mateo Creek", match: ["san mateo", "trestles"] },
  };
  function libMatch(q) {
    const n = q.trim().toLowerCase();
    if (n.length < 2) return [];
    // An alias matches when the query is part of it (typing "black"
    // finds "blackie's"), or when the alias appears in the query as a
    // whole word ("the wedge" finds the Wedge). A bare substring test
    // in both directions matched aliases hiding inside unrelated
    // words.
    const akaHit = a => a.includes(n) || new RegExp(`\\b${a.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`).test(n);
    return SPOT_LIBRARY.filter(sp => sp.name.toLowerCase().includes(n) || sp.area.toLowerCase().includes(n) || (sp.aka || []).some(akaHit)).slice(0, 8);
  }
  // Open a found spot (library pick or geocoder result): if it lands on
  // a spot we already carry, open that spot; otherwise preview it with
  // live conditions. km is the snap distance (tight for library picks,
  // whose neighbours can be 500 m apart; loose for address results).
  let previewSeq = 0;
  // A spot whose data is still on the way: the card's name, star and
  // rows in their final places, then a gray block where the rest goes.
  const loadingCard = spot => ({ spot, swellFt: null, totalFt: null, windwaveFt: null, buoyObs: null, period: null, swellDir: null, wind: null, tide: null, gauge: null, source: "Offshore model", series: null, timeline: null, bestWin: null, score: 0, verdict: "Loading", cls: "wait", why: [] });
  function openFoundSpot(spot, km) {
    const near = allSpots().find(sp => Math.abs(sp.lat - spot.lat) * 111 + Math.abs(sp.lon - spot.lon) * 92 < km);
    if (near) { openSpotSheet(near.name); return; }
    // A slow preview load must not reopen over a sheet the user has
    // since opened for another spot; the sequence token decides.
    const seq = ++previewSeq;
    openPreviewSheet(loadingCard(spot));
    // Tapped before the coast has loaded, it waits for the same water and
    // nearshore feeds the saved spots do: without them the card missed
    // its outlook cap, and never caught up.
    const soon = p => Promise.race([p, new Promise(r => setTimeout(r, 2500))]);
    Promise.all([countyDoc || refreshCountyPosted(), soon(fetchOutlooks()), soon(fetchMop())]).then(() => loadSpot(spot))
      .then(d => { if (seq === previewSeq) openPreviewSheet(d); }).catch(() => { if (seq === previewSeq) closeSheet(); });
  }
  const $ = (s, r) => (r || document).querySelector(s);
  // A pinch on the map zooms the map. Anywhere else it may zoom the page.
  document.addEventListener("gesturestart", e => { if (e.target.closest && e.target.closest("#map")) e.preventDefault(); });
  // The status bar follows the app's own theme button, not only the phone's.
  const paintBar = () => { const c = document.documentElement.dataset.theme === "light" ? "#f2f3f0" : "#0c0c0c"; document.querySelectorAll('meta[name="theme-color"]').forEach(m => { m.content = c; }); };
  paintBar();
  new MutationObserver(paintBar).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  let snapping = false;
  const holdScroll = () => { if (!window.__probe && (window.scrollX || window.scrollY !== 1)) window.scrollTo(0, 1); };
  window.addEventListener("scroll", () => {
    if (window.__probe || snapping) return; // ?probe=1 runs its own scroll experiment
    snapping = true;
    requestAnimationFrame(() => { holdScroll(); snapping = false; });
  }, { passive: true });
  document.addEventListener("focusout", () => { if (!window.__probe) setTimeout(holdScroll, 60); });
  // rest off the top so the browser keeps its chrome minimized and the
  // window (and the fixed map) stay full height, edge to edge
  requestAnimationFrame(() => setTimeout(holdScroll, 60));
  window.addEventListener("pageshow", () => setTimeout(holdScroll, 60));
  const $$ = (s, r) => [...(r || document).querySelectorAll(s)];
  const compass = d => ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][Math.round(((d % 360) / 45)) % 8];
  // NDBC reports the swell direction as a 16-point label ("W", "SSW");
  // the dial needs degrees back (audit D-1: live buoy cards drew no
  // swell arrow at all).
  const degFromLabel = l => { const i = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"].indexOf(String(l || "").trim().toUpperCase()); return i < 0 ? null : i * 22.5; };
  // The coast runs on Pacific time and so do the feeds, wherever the
  // phone is. Every hour index, tide stamp, day boundary and printed
  // clock goes through these, never the device's own time zone.
  const PT_ZONE = "America/Los_Angeles";
  const PT_WALL = new Intl.DateTimeFormat("en-US", { timeZone: PT_ZONE, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric" });
  const ptOffs = new Map(); // by whole UTC hour: the offset only moves on one
  function ptOff(ms) {
    const k = Math.floor(ms / 3600000);
    if (!ptOffs.has(k)) {
      const o = {}; for (const x of PT_WALL.formatToParts(k * 3600000)) o[x.type] = +x.value;
      ptOffs.set(k, Date.UTC(o.year, o.month - 1, o.day, o.hour) - k * 3600000);
    }
    return ptOffs.get(k);
  }
  function ptParts(d) { const w = new Date(+d + ptOff(+d)); return { y: w.getUTCFullYear(), m: w.getUTCMonth(), d: w.getUTCDate(), h: w.getUTCHours() }; }
  // The instant a Pacific wall clock reads this. m is 0-based, and d may
  // run past the month's end.
  function ptAt(y, m, d, h = 0, mi = 0, sec = 0) {
    const wall = Date.UTC(y, m, d, h, mi, sec), t = wall - ptOff(wall + 8 * 3600000);
    return new Date(wall - ptOff(t));
  }
  const ptStamp = str => { const n = str.split(/\D+/).map(Number); return ptAt(n[0], n[1] - 1, n[2], n[3] || 0, n[4] || 0).getTime(); };
  const ptMidnight = (plusDays = 0) => { const n = ptParts(Date.now()); return ptAt(n.y, n.m, n.d + plusDays); };
  const ptEndOf = iso => { const n = iso.split("-").map(Number); return ptAt(n[0], n[1] - 1, n[2], 23, 59, 59); };
  const ptYmd = d => { const n = ptParts(d); return `${n.y}-${String(n.m + 1).padStart(2, "0")}-${String(n.d).padStart(2, "0")}`; };
  const ptStr = (d, opts) => d.toLocaleString([], { timeZone: PT_ZONE, ...opts });
  const hrLabel = h => `${((h + 11) % 12) + 1} ${h < 12 || h === 24 ? "AM" : "PM"}`;
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // Display rounding for heights (audit C-6): the sources report to
  // 0.1 m, so the app shows the nearest half foot. Stored values and
  // scoring keep full precision; only the rendering rounds.
  const fmtFt = v => { if (v == null) return "—"; const r = Math.round(v * 2) / 2; return Number.isInteger(r) ? String(r) : r.toFixed(1); };
  const ageTxt = iso => { if (!iso) return ""; const s = (Date.now() - new Date(iso).getTime()) / 1000; if (!(s >= 0)) return ""; if (s < 90) return "just now"; if (s < 5400) return `${Math.round(s / 60)} min ago`; if (s < 172800) return `${Math.round(s / 3600)} h ago`; return `${Math.round(s / 86400)} d ago`; };

  // ---------------- modes ----------------
  // drops is deliberately absent from the presets: the raindrops layer is
  // governed by the rain rule below, not by mode switches.
  const PRESETS = {
    rain: { rain: 1, gauges: 1, alerts: 1, nwps: 0, usgs: 0, flow: 0, burn: 0, chp: 0, power: 0, lsr: 0, asos: 0, radar: 0, fema: 0, otheralerts: 0, landmarks: 1 },
    flood: { rain: 1, gauges: 1, alerts: 1, nwps: 1, usgs: 1, flow: 1, burn: 1, chp: 1, power: 0, lsr: 1, asos: 0, radar: 0, fema: 0, otheralerts: 0, landmarks: 0 },
    surf: { rain: 0, gauges: 0, alerts: 0, nwps: 0, usgs: 0, flow: 0, burn: 0, chp: 0, power: 0, lsr: 0, asos: 0, radar: 0, fema: 0, otheralerts: 0, landmarks: 0 },
  };
  function applyPreset(mode) {
    const p = PRESETS[mode]; if (!p) return;
    $$("[data-layer]").forEach(cb => {
      const k = cb.dataset.layer;
      if (!(k in p)) return;
      const want = !!p[k];
      if (cb.checked !== want) { cb.checked = want; cb.dispatchEvent(new Event("change", { bubbles: true })); }
    });
  }
  function showTab(name) {
    const b = $(`.tabs button[data-tab="${name}"]`);
    if (b) b.click();
    document.body.classList.remove("panel-hidden");
  }
  let surfLoaded = false;
  function setMode(mode) {
    $$("#modes button").forEach(b => b.classList.toggle("active", b.dataset.mode === mode));
    applyPreset(mode);
    if (mode === "surf") { showTab("surf"); if (!surfLoaded) { surfLoaded = true; loadSurf(); } }
    else showTab("live");
    try { localStorage.setItem("socal-mode", mode); } catch (e) { }
  }
  $$("#modes button").forEach(b => b.onclick = () => setMode(b.dataset.mode));
  // tapping the Surf tab directly must load the cards too, not only the capsule
  const surfTabBtn = $('.tabs button[data-tab="surf"]');
  if (surfTabBtn) surfTabBtn.addEventListener("click", () => { if (!surfLoaded) { surfLoaded = true; loadSurf(); } else if (lastAll) paintSpots(lastAll); });

  // ---------------- raindrops: on by default when it is raining ----------------
  // The falling-raindrops layer follows the weather, not a fixed default:
  // on load, if any gauge in the coastal box (Long Beach to San Clemente)
  // is recording rain, drops start on; dry, they start off. A manual
  // toggle in Layers always wins for the rest of the session.
  let dropsTouched = true; // Raindrops removed from Layers (Kevin 2026-12-18): never auto-on
  const dropsBox = $('[data-layer="drops"]');
  if (dropsBox) dropsBox.addEventListener("click", () => { dropsTouched = true; });
  async function autoDrops() {
    if (dropsTouched || !dropsBox) return;
    // Reduce Motion (audit finding 5): the weather never turns the
    // full-screen drops on. The layer's default or remembered "on" is
    // cleared the same way a dry day clears it; a manual toggle in
    // Layers still wins (dropsTouched, above). REDUCED is the module
    // constant declared with the lever; autoDrops first runs on a
    // timer, after it is initialized.
    if (REDUCED) {
      if (dropsBox.checked) { dropsBox.checked = false; dropsBox.dispatchEvent(new Event("change", { bubbles: true })); }
      return;
    }
    try {
      if (!gaugesCache) gaugesCache = (await getJSON(API + "/api/gauges")).gauges || [];
      if (!gaugesCache.length) return;
      const raining = gaugesCache.some(g => g.lon >= -118.55 && g.lon <= -117.05 && g.lat >= 33.3 && g.lat <= 34.05
        && (((g.in || {})["1h"] || 0) >= 0.02 || ((g.in || {})["15m"] || 0) > 0));
      if (dropsBox.checked !== raining) { dropsBox.checked = raining; dropsBox.dispatchEvent(new Event("change", { bubbles: true })); }
    } catch (e) { }
  }
  setTimeout(autoDrops, 2500);
  setTimeout(autoDrops, 25000);

  // ---------------- location ----------------
  // Prompt once per session. With permission: the map centers on the user
  // (via the built-in geolocate control) and surf cards gain distances.
  let userPos = null;
  try { const s = JSON.parse(localStorage.getItem("socal-geo") || "null"); if (s && Date.now() - s.t < 3600000) userPos = s; } catch (e) { }
  function distMi(lat1, lon1, lat2, lon2) {
    const R = 3958.8, dLa = (lat2 - lat1) * Math.PI / 180, dLo = (lon2 - lon1) * Math.PI / 180;
    const a = Math.sin(dLa / 2) ** 2 + Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) * Math.sin(dLo / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(a));
  }
  function askLocation() {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(pos => {
      userPos = { lat: pos.coords.latitude, lon: pos.coords.longitude, t: Date.now() };
      try { localStorage.setItem("socal-geo", JSON.stringify(userPos)); } catch (e) { }
      if (typeof maybeShowCiCard === "function") maybeShowCiCard();
      const b = document.querySelector(".maplibregl-ctrl-geolocate button");
      if (b) b.click();
      if (surfLoaded) loadSurf();
    }, () => { }, { timeout: 10000, maximumAge: 600000 });
  }
  try {
    if (!sessionStorage.getItem("socal-geo-asked")) {
      sessionStorage.setItem("socal-geo-asked", "1");
      setTimeout(askLocation, 1200);
    } else if (userPos) {
      const b = document.querySelector(".maplibregl-ctrl-geolocate button");
      if (b) setTimeout(() => b.click(), 1200);
    }
  } catch (e) { }

  // ---------------- surf data ----------------
  async function getJSON(url) { const r = await fetch(url); if (!r.ok) throw new Error(r.status); return r.json(); }
  function windClass(dir, mph) {
    // OC coast faces SW. Wind from NE/E quadrant blows offshore.
    if (mph < 6) return { label: "Light", good: 1 };
    if (dir >= 20 && dir <= 130) return { label: "Offshore", good: 1 };
    if (dir >= 190 && dir <= 320) return { label: "Onshore", good: mph > 14 ? -2 : -1 };
    return { label: "Cross-shore", good: 0 };
  }
  function scoreSpot(sizeFt, period, wind, windwaveFt, swellFt) {
    // Size is scored on total height (swell plus wind waves, what a surfer
    // actually meets), not the swell component alone.
    let score = 100; const why = [], size = sizeFt > 4.5 ? 65 : sizeFt < 0.7 ? 35 : 0;
    if (sizeFt == null) return { score: 0, verdict: "No data", cls: "bad", why: ["Swell feed unavailable right now."] };
    if (sizeFt < 0.7) { score -= 35; why.push("Waves under 1 ft, likely too small to catch much."); }
    else if (sizeFt <= 3) why.push("Waves are in the 1 to 3 ft sweet spot.");
    else if (sizeFt <= 4.5) { score -= 30; why.push("Waves over 3 ft."); }
    else { score -= 65; why.push("Waves over 4.5 ft offshore, serious size."); }
    if (windwaveFt != null && windwaveFt >= 3 && swellFt != null && windwaveFt > swellFt) why.push(`Wind waves ${windwaveFt.toFixed(0)} ft stacked on the swell, mixed up and rough.`);
    if (period != null) {
      if (period >= 11) why.push(`Clean ${Math.round(period)}s period.`);
      else if (period < 7) { score -= 18; why.push(`Short ${Math.round(period)}s period, choppy and weak.`); }
    }
    if (wind) {
      if (wind.good === 1) why.push(`${wind.label.toLowerCase()} wind at ${Math.round(wind.mph)} mph.`);
      else if (wind.good < 0) { score -= wind.good === -2 ? 30 : 15; why.push(`${wind.label} wind at ${Math.round(wind.mph)} mph will rough it up.`); }
      if (wind.mph > 22) { score -= 20; why.push("Strong wind overall."); }
    }
    // The one word a "Skip it" carries (skipWord): whatever cost the most.
    // Sizes from 3 to 4.5 ft never sink a call alone, so there it is wind.
    const windCost = wind ? (wind.good < 0 ? (wind.good === -2 ? 30 : 15) : 0) + (wind.mph > 22 ? 20 : 0) : 0;
    const skip = size > windCost ? (sizeFt > 4.5 ? "Big" : "Small") : "Windy";
    score = Math.max(0, Math.min(100, score));
    if (score >= 75) return { score, verdict: "Good to go", cls: "good", why };
    if (score >= 45) return { score, verdict: "Pick your window", cls: "ok", why };
    return { score, verdict: "Skip it", cls: "bad", why, skip };
  }
  let gaugesCache = null;
  const pres = (g, k) => (g && typeof g[k] === "number" ? g[k] : null);
  function stormTotal(g) {
    // Some networks omit the 72h window (null); cumulative totals must be
    // non-decreasing, so the max of the published 24h/48h/72h values is the
    // honest storm total. When 72h itself is missing, the 96h total stands
    // in for it: 96h >= the true 72h, so the call clears late, never early
    // (most gauges in the feed publish 96h but not 72h). The 7d window is
    // not used (a feed publishes garbage there). Returns null when the
    // gauge published no usable window at all: no data is unknown, not
    // clean. Same model as server/coast.py.
    const vs = ["24h", "48h", "72h"].map(k => pres(g, k)).filter(v => v != null);
    if (pres(g, "72h") == null && pres(g, "96h") != null) vs.push(pres(g, "96h"));
    return vs.length ? Math.max(...vs) : null;
  }
  // Of the three nearest working gauges, the wettest reports for the
  // spot. Strictly-nearest is fragile in this feed, and conservative is
  // the right bias for a runoff call. A gauge that publishes no usable
  // total never takes one of the three places: on Dec 29, 2026 the feed
  // added 209 stations with only a "today" total, and they crowded the
  // working gauges out. Neither does a dead one: exactly zero for the
  // season while a gauge around it has had an inch or more (Newport Yacht
  // Basin is a water-level station that always reports zeros). With no
  // working gauge in reach, a station with no total comes back and the
  // runoff reads unknown. Mirrored in server/coast.py (pick_gauge).
  const GAUGE_MAX_KM = 50, DEAD_SEASON_IN = 1.0;
  const deadGauge = (g, near) => pres(g.in, "season") === 0 && stormTotal(g.in) === 0
    && near.some(x => (pres(x.in, "season") || 0) >= DEAD_SEASON_IN);
  function nearGauge(gauges, lat, lon) {
    const by = gauges.map(g => ({ g, d: (g.lat - lat) ** 2 + (g.lon - lon) ** 2 })).sort((a, b) => a.d - b.d).map(x => x.g);
    const km = g => Math.sqrt(((g.lat - lat) * 111) ** 2 + ((g.lon - lon) * 92) ** 2);
    const usable = by.filter(g => km(g) <= GAUGE_MAX_KM && stormTotal(g.in) != null), around = usable.slice(0, 8);
    const near = usable.filter(g => !deadGauge(g, around)).slice(0, 3);
    if (near.length) return near.reduce((a, b) => (stormTotal(b.in) > stormTotal(a.in) ? b : a));
    return by.find(g => stormTotal(g.in) == null) || null;
  }
  async function pickGauge(lat, lon) {
    try {
      if (!gaugesCache) gaugesCache = (await getJSON(API + "/api/gauges")).gauges || [];
      return nearGauge(gaugesCache, lat, lon);
    } catch (e) { return null; }
  }
  // ---------------- runoff engine (ours) ----------------
  // Standard guidance: avoid ocean contact for 72 hours after rain. A spot
  // is dirty when its gauge recorded >= 0.20 in across the storm (the
  // OC Health rain advisory threshold). The feed
  // gives cumulative window totals, not an hourly series, so the engine
  // bounds the rain end: the longest window already dry (<= 0.01 in) is
  // how long ago the rain ended at the latest, and the clock runs 72h
  // from there. It clears late, never early, on purpose. Same model as
  // server/coast_server.py.
  const RUNOFF_WINDOWS = [[1, "1h"], [3, "3h"], [6, "6h"], [12, "12h"], [24, "24h"], [48, "48h"], [72, "72h"], [96, "96h"]];
  // The longest window stormTotal had to go on, for the line that quotes it.
  const stormWindow = g => ["72h", "96h", "48h", "24h"].find(k => pres(g, k) != null).replace("h", " h");
  function runoffStatus(g) {
    if (!g) return { state: "unknown" };
    const g72 = stormTotal(g);
    if (g72 == null) return { state: "unknown" };
    if (g72 < 0.20) return { state: "clean", g72 };
    if ((pres(g, "1h") || 0) >= 0.02) return { state: "raining", g72 };
    let dry = null;
    for (const [h, k] of RUNOFF_WINDOWS) { const v = pres(g, k); if (v != null && v <= 0.01) dry = h; }
    const left = 72 - (dry || 0);
    return { state: "dirty", g72, hoursLeft: left, clears: new Date(Date.now() + left * 3600000) };
  }
  // The water call drives the verdict: while runoff is dirty, rain is
  // actively washing it in, or the county has the beach posted, no
  // score may call the spot good. Returns {until, reason} or null.
  // Mirrored in server/coast.py (apply_water_cap).
  const WATER_CAP_SCORE = 20;
  function waterCap(rs, posted) {
    if (!rs) return null;
    const cands = [];
    if (rs.state === "dirty") cands.push({ until: rs.clears, reason: "Dirty water from rain." });
    if (rs.state === "raining") cands.push({ until: new Date(Date.now() + 72 * 3600000), reason: "Rain washing runoff in." });
    // 72 h at every break (Kevin's call, Dec 30): the county lifts a
    // posting on a passing sample, so tomorrow is not clear by default.
    if (posted) cands.push({ until: new Date(Date.now() + 72 * 3600000), reason: "County posting in effect." });
    if (!cands.length) return null;
    cands.sort((a, b) => b.until - a.until);
    return cands[0];
  }
  // No rain reading, no green light (Kevin's call, Dec 24, 2026): with
  // runoff unknown, "Good to go" drops to the top of the "Pick your
  // window" band. Lower verdicts stand as they are. rawScore keeps the
  // hours rankable, so the best window is still a real one.
  // Mirrored in server/coast.py (apply_no_rain_cap).
  const NO_RAIN_CAP_SCORE = 74;
  function noRainCap(r, rs) {
    if (!rs || rs.state !== "unknown" || r.verdict !== "Good to go") return r;
    r.rawScore = r.score;
    r.score = Math.min(r.score, NO_RAIN_CAP_SCORE);
    r.verdict = "Pick your window"; r.cls = "ok";
    r.why = ["No rain data.", ...r.why];
    return r;
  }
  // ---------------- runoff outlook (fitted on the server) ----------
  // The server's per-break outlook (level, clearing window, reason)
  // arrives from /api/outlooks; core spots also carry it on the spots
  // document. Kevin's rule (Dec 3): a high outlook caps any break, an
  // elevated outlook caps creek and river-mouth breaks, and the
  // outlook never lifts the flat rule's cap, it only adds to it.
  let outlookEntries = null, outlookPromise = null;
  function fetchOutlooks() {
    if (!SOCAL_API) return Promise.resolve(null);
    if (!outlookPromise) {
      outlookPromise = getJSON(SOCAL_API + "/api/outlooks")
        .then(d => { outlookEntries = (d && d.breaks) || []; return outlookEntries; })
        .catch(() => null);
    }
    return outlookPromise;
  }
  const normName = s => (s || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  function outlookForSpot(spot) {
    if (!outlookEntries) return null;
    const want = normName(spot.name);
    let best = null, bestKm = 0.6;
    for (const e of outlookEntries) {
      if (normName(e.name) === want) return e.outlook;
      if (e.pin) {
        const km = Math.hypot((e.pin[0] - spot.lat) * 111, (e.pin[1] - spot.lon) * 92);
        if (km < bestKm) { best = e.outlook; bestKm = km; }
      }
    }
    return best;
  }
  // ---------------- CDIP MOP nearshore model ----------------
  // Modeled height at 10 m depth at the break itself, from our
  // server's /api/mop (core spots also carry it on the spots
  // document). A model reading, shown next to the buoy's measured
  // one and labeled as such; values are CDIP's, unaltered.
  let mopEntries = null, mopPromise = null;
  function fetchMop() {
    if (!mopPromise) {
      mopPromise = getJSON(SOCAL_API + "/api/mop")
        .then(d => { mopEntries = (d && d.breaks) || []; return mopEntries; })
        .catch(() => null);
    }
    return mopPromise;
  }
  function mopForSpot(spot) {
    if (!mopEntries) return null;
    const want = normName(spot.name);
    for (const e of mopEntries) if (normName(e.name) === want) return e.mop;
    return null;
  }
  // Shore normal per MOP point, degrees true, coming-from convention
  // (the direction a straight-on swell arrives from). Source: CDIP
  // MOP v1.1 transect definitions (metaShoreNormal); full table and
  // provenance in research/mop-shore-normals.md. Keyed by the MOP
  // point label the /api/mop payload carries, so a point remap on the
  // server brings its normal with it. A point missing here gets no
  // angle read (never a guessed normal).
  const MOP_NORMALS = {
    OC660: 225.66, OC580: 232.52, OC544: 226.52, OC515: 220.51, OC483: 212.01,
    OC463: 213.54, OC451: 213.99, OC450: 213.49, OC441: 227.99, OC438: 230.03,
    OC427: 221.97, OC425: 192.48, OC447: 215.96, OC419: 193.02, OC381: 196.03,
    OC376: 191.99, OC337: 215.59, OC285: 196.53, OC274: 199.49, OC259: 237.95,
    OC249: 226.50, OC218: 232.46, OC219: 234.58, OC175: 245.01, OC113: 189.94,
    OC077: 215.01, OC045: 235.97, OC043: 235.98, OC039: 234.04, OC019: 235.99,
    D1177: 216.50, OC008: 251.01, OC003: 245.05, D1210: 232.51, D1207: 209.49,
    D1202: 214.00,
  };
  // Wrap-safe angular difference, 0..180 (same form as angdiff in
  // server/engine/partition.py). The +540 keeps the dividend positive,
  // since JS % keeps the dividend's sign.
  // Worked checks: angOff(240, 222) = 18 (Blackies, "Angled");
  // angOff(350, 10) = 20 (the north wrap case).
  const angOff = (a, b) => Math.abs(((a - b + 540) % 360) - 180);
  // Swell angle off straight-on at the break and the breaker tendency
  // from deep-water steepness S0 = Hs / (1.56 Tp^2). Both are model
  // reads, relative only: no slope or bottom claims.
  function mopShape(m) {
    if (!m) return "";
    const parts = [];
    let glyph = "";
    const n = MOP_NORMALS[m.point];
    if (n != null && m.dp_deg != null) {
      const d = Math.round(angOff(m.dp_deg, n)); // classified on the shown whole degree, so label and number agree
      parts.push(d < 12 ? "Straight-on, closeout risk" : d <= 40 ? "Angled, peeling" : "Steep angle, fast sections");
      // Swell angle glyph: a fixed schematic (shore at the bottom,
      // straight-on vertical), never a compass bearing. S is the signed
      // offset dp - normal; the same number in coming-from or travel
      // framing (both sides shift by 180). Rounded half away from zero
      // so |S| always equals the whole degree the text prints. Shown
      // only up to 60 degrees, where the drawing still reads; beyond
      // that the text carries it alone. Decorative: aria-hidden.
      const raw = ((m.dp_deg - n + 540) % 360) - 180;
      const S = Math.sign(raw) * Math.round(Math.abs(raw));
      if (Math.abs(S) <= 60) glyph = `<svg class="mop-glyph" aria-hidden="true" focusable="false" viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" style="display:inline-block;vertical-align:-2px;margin:-4px 4px -4px 0;overflow:visible"><line x1="1" y1="14" x2="15" y2="14" stroke-opacity="0.45"/><line x1="8" y1="3" x2="8" y2="13" stroke-opacity="0.45" stroke-dasharray="1.5 1.8"/><g transform="rotate(${S} 8 8)"><line x1="8" y1="2.5" x2="8" y2="11.5"/><polyline points="5.2,8.8 8,12 10.8,8.8"/></g></svg>`;
    }
    if (m.hs_m != null && m.tp_s > 0) {
      const s0 = m.hs_m / (1.56 * m.tp_s * m.tp_s);
      parts.push(s0 < 0.010 ? "Pitching" : "Spilling");
    }
    return parts.length ? parts.map((t, i) => `<br><span class="mop-shape">${i ? "" : glyph}${t}</span>`).join("") : "";
  }
  // The second size on the card, beside the offshore one that sets the
  // call: a model in 10 m of water, not the breaking height.
  const MOP_WAIT = '<div class="sz near"><div class="from">Nearshore wave model</div><div class="sz-n">— ft</div><div class="sz-s">&nbsp;<br>&nbsp;<br>&nbsp;</div></div>';
  function mopCol(m) {
    if (!m || m.hs_m == null) return "";
    const bits = [m.tp_s != null ? `${Math.round(m.tp_s)} s` : "", m.proxy ? "proxy" : "", m.t ? ageTxt(m.t) : ""].filter(Boolean);
    return `<div class="sz near"><div class="from">Nearshore wave model</div><div class="sz-n">${fmtFt(m.hs_m * 3.28084)} ft</div><div class="sz-s">${bits.join(" · ")}${mopShape(m)}</div></div>`;
  }
  // ---------------- wave mesh tile (brief: research/PARTITION_TILE_BRIEF.md)
  // Superposition surface in the spot sheet: the served /api/partitions
  // components for this break, each a sinusoid with wavelength
  // 1.56 Tp^2 m and phase speed 1.56 Tp m/s, direction true relative
  // to the shore normal, shore edge at the front of a matte tray.
  // Only served components are drawn; if partitions are unavailable
  // the MOP bulk rides as one component labeled "combined model",
  // never a fabricated split. Height exaggeration and time scale are
  // stated on the tile. Motion 6x: at 20x a 7 s crest passed every
  // 0.36 s (period-true but frantic); at 6x it passes every ~1.2 s
  // and a 17 s groundswell every ~2.8 s, both calm, crest passage
  // still exactly the period at the stated scale. No set implication:
  // texture here is components, not sets. Renders only while the
  // sheet is open and the tile is on screen; reduced motion static.
  const MESH_TIMESCALE = 6, MESH_HEIGHT_X = 100;
  let partEntries = null, partPromise = null;
  function fetchPartitions() {
    if (!SOCAL_API) return Promise.resolve(null);
    if (!partPromise) {
      // Stale-while-revalidate: cached partitions render the
      // surface immediately on repeat loads while the live
      // fetch refreshes in the background (cold API measured
      // about 2.7 s, 2026-12-18).
      let cached = null;
      try {
        const raw = localStorage.getItem("socal-partitions-cache");
        if (raw) { const c = JSON.parse(raw); if (c && c.breaks && c.breaks.length) cached = c.breaks; }
      } catch (e) { }
      const live = getJSON(SOCAL_API + "/api/partitions")
        .then(d => {
          const breaks = (d && d.breaks) || [];
          if (breaks.length) {
            partEntries = breaks;
            try { localStorage.setItem("socal-partitions-cache",
              JSON.stringify({ t: Date.now(), breaks })); } catch (e) { }
            if (crestOn && crestState === "ready") buildCrestField(breaks);
          }
          return breaks;
        })
        .catch(() => null);
      if (cached) { partEntries = cached; partPromise = Promise.resolve(cached); live.catch(() => {}); }
      else partPromise = live;
    }
    return partPromise;
  }
  function partitionsForSpot(spot) {
    if (!partEntries) return null;
    const want = normName(spot.name);
    for (const e of partEntries) if (normName(e.name) === want) return e;
    return null;
  }
  const compass16 = d => ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"][Math.round(((d % 360) + 360) % 360 / 22.5) % 16];
  // Persistent tile element: renderSheet rewrites the card innerHTML,
  // so the tile node (and its WebGL context) is reattached into the
  // fresh placeholder instead of recreated.
  let meshTile = null; // {el, canvas, gl, prog, raf, io, visible, name, comps, normal, t0}
  function meshTileStop() {
    if (meshTile && meshTile.raf) cancelAnimationFrame(meshTile.raf);
    if (meshTile) meshTile.raf = 0;
  }
  function meshTileBuild() {
    const el = document.createElement("div");
    el.className = "meshtile";
    el.innerHTML = `<div class="mt-stage"><canvas class="mt-gl" width="780" height="430" aria-hidden="true"></canvas>` +
      `<div class="mt-gauge"><strong>Height ×${MESH_HEIGHT_X}</strong></div>` +
      `</div><div class="mt-legend"></div>`;
    const canvas = el.querySelector(".mt-gl");
    const gl = canvas.getContext("webgl", { antialias: true });
    if (!gl) return null;
    const VS = `precision highp float;attribute vec3 p;attribute float kind;
      uniform float uTime;uniform vec3 uAmp;uniform vec3 uKx;uniform vec3 uKz;uniform vec3 uOmega;
      varying vec3 vN;varying float vKind;varying float vH;varying vec3 vP;
      void main(){vec3 pos=p;float h=0.0;vec3 n=vec3(0.,1.,0.);
      if(kind<0.5){float dhx=0.0;float dhz=0.0;
        for(int i=0;i<3;i++){float ph=uKx[i]*p.x+uKz[i]*p.z-uOmega[i]*uTime;
          h+=uAmp[i]*sin(ph);dhx+=uAmp[i]*cos(ph)*uKx[i];dhz+=uAmp[i]*cos(ph)*uKz[i];}
        n=normalize(vec3(-dhx,1.0,-dhz));pos.y+=h+0.30;}
      vN=n;vKind=kind;vH=h;vP=pos;
      float cy=0.951,sy=-0.309;vec3 r=vec3(pos.x*cy-pos.z*sy,pos.y,pos.x*sy+pos.z*cy);
      float ce=0.766,se=0.643;vec3 q=vec3(r.x,r.y*ce-r.z*se,r.y*se+r.z*ce);
      float w=1.0+q.z*0.055;
      gl_Position=vec4(q.x*0.182,q.y*0.182-0.02,-q.z*0.05,w);}`;
    const FS = `precision highp float;varying vec3 vN;varying float vKind;varying float vH;varying vec3 vP;
      uniform vec3 uCol;uniform float uAmpSum;
      void main(){vec3 base;
      if(vKind<0.5)base=uCol;else if(vKind<1.5)base=vec3(0.10,0.14,0.18);else base=vec3(0.16,0.20,0.25);
      vec3 L=normalize(vec3(-0.45,0.85,0.35));
      float dif=max(dot(normalize(vN),L),0.0);
      vec3 H=normalize(L+vec3(0.,0.64,0.77));
      float spec=(vKind<0.5)?pow(max(dot(normalize(vN),H),0.0),42.0)*0.55:0.0;
      float crest=(vKind<0.5&&uAmpSum>0.0)?smoothstep(0.55,1.0,vH/uAmpSum)*0.18:0.0;
      vec3 c=base*(0.58+0.52*dif)+vec3(spec*0.7)+vec3(crest);
      if(vKind<0.5){vec2 g=abs(fract(vP.xz*2.0)-0.5);float line=smoothstep(0.46,0.5,max(g.x,g.y));c=mix(c,c*0.72,line*0.55);}
      gl_FragColor=vec4(c,1.0);}`;
    function shader(type, src) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    }
    let prog;
    try {
      prog = gl.createProgram();
      gl.attachShader(prog, shader(gl.VERTEX_SHADER, VS));
      gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FS));
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return null;
    } catch (e) { return null; }
    gl.useProgram(prog); gl.enable(gl.DEPTH_TEST);
    gl.getExtension("OES_element_index_uint");
    // Tray 9 x 6.5 scene units = 900 x 650 m (100 m/unit), as prototype.
    const W = 9, D = 6.5, NX = 150, NZ = 108, pos = [], kind = [], idx = [];
    for (let j = 0; j <= NZ; j++) for (let i = 0; i <= NX; i++) { pos.push(-W / 2 + W * i / NX, 0, -D / 2 + D * j / NZ); kind.push(0); }
    for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) { const a = j * (NX + 1) + i, b = a + 1, c = a + NX + 1, d = c + 1; idx.push(a, c, b, b, c, d); }
    function box(x0, x1, y0, y1, z0, z1, k) {
      const base = pos.length / 3;
      [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]]
        .forEach(p => { pos.push(p[0], p[1], p[2]); kind.push(k); });
      [[0, 1, 2, 0, 2, 3], [4, 6, 5, 4, 7, 6], [0, 4, 5, 0, 5, 1], [2, 6, 7, 2, 7, 3], [0, 3, 7, 0, 7, 4], [1, 5, 6, 1, 6, 2]]
        .forEach(f => f.forEach(i => idx.push(base + i)));
    }
    const m = 0.28;
    box(-W / 2 - m, W / 2 + m, -0.62, -0.34, -D / 2 - m, D / 2 + m, 2);
    box(-W / 2 - m, W / 2 + m, -0.34, -0.20, -D / 2 - m, -D / 2, 1);
    box(-W / 2 - m, -W / 2, -0.34, -0.20, -D / 2, D / 2, 1);
    box(W / 2, W / 2 + m, -0.34, -0.20, -D / 2, D / 2, 1);
    function buf(data, target) { const b = gl.createBuffer(); gl.bindBuffer(target, b); gl.bufferData(target, data, gl.STATIC_DRAW); return b; }
    buf(new Float32Array(pos), gl.ARRAY_BUFFER);
    const aP = gl.getAttribLocation(prog, "p"); gl.enableVertexAttribArray(aP); gl.vertexAttribPointer(aP, 3, gl.FLOAT, false, 0, 0);
    buf(new Float32Array(kind), gl.ARRAY_BUFFER);
    const aK = gl.getAttribLocation(prog, "kind"); gl.enableVertexAttribArray(aK); gl.vertexAttribPointer(aK, 1, gl.FLOAT, false, 0, 0);
    buf(new Uint32Array(idx), gl.ELEMENT_ARRAY_BUFFER);
    const tile = { el, canvas, gl, prog, idxLen: idx.length, raf: 0, visible: true, name: null, comps: [], normal: null, t0: performance.now(), io: null };
    if (window.IntersectionObserver) {
      tile.io = new IntersectionObserver(es => { tile.visible = es.some(e => e.isIntersecting); }, { threshold: 0.05 });
      tile.io.observe(el);
    }
    return tile;
  }
  function meshTileDraw(tile, tSec) {
    const gl = tile.gl, U = n => gl.getUniformLocation(tile.prog, n);
    const amp = [0, 0, 0], kx = [0, 0, 0], kz = [0, 0, 0], om = [0, 0, 0];
    let ampSum = 0, quadFt = 0;
    tile.comps.slice(0, 3).forEach((c, i) => {
      const L = 1.56 * c.tp_s * c.tp_s, k = 2 * Math.PI / (L / 100);
      const th = ((c.dp_deg - tile.normal + 540) % 360 - 180) * Math.PI / 180;
      amp[i] = (c.hs_m / 2) * MESH_HEIGHT_X / 100;
      kx[i] = k * Math.sin(th); kz[i] = k * Math.cos(th);
      om[i] = 2 * Math.PI / c.tp_s * MESH_TIMESCALE;
      ampSum += amp[i]; quadFt += (c.hs_m * M2FT) ** 2;
    });
    gl.viewport(0, 0, tile.canvas.width, tile.canvas.height);
    gl.clearColor(0, 0, 0, 0); // see-through: .mt-stage paints the backdrop and its round corners
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniform1f(U("uTime"), tSec);
    gl.uniform3fv(U("uAmp"), amp); gl.uniform3fv(U("uKx"), kx);
    gl.uniform3fv(U("uKz"), kz); gl.uniform3fv(U("uOmega"), om);
    gl.uniform1f(U("uAmpSum"), ampSum);
    const rgba = swellRGBA(Math.sqrt(quadFt));
    const rgb = rgba.match(/[\d.]+/g).slice(0, 3).map(v => Number(v) / 255);
    gl.uniform3fv(U("uCol"), rgb);
    gl.drawElements(gl.TRIANGLES, tile.idxLen, gl.UNSIGNED_INT, 0);
  }
  function meshTileLegend(tile, d, entry, bulkFallback) {
    const kindName = { swell: "Swell", wind_sea: "Wind sea", bulk: "Combined model" };
    const rows = tile.comps.map(c => {
      const L = Math.round(1.56 * c.tp_s * c.tp_s);
      return `<div class="mt-row"><span>${kindName[c.kind] || esc(c.kind)}</span><strong>${(c.hs_m * M2FT).toFixed(1)} ft · ${Math.round(c.tp_s)} s · ${compass16(c.dp_deg)} ${Math.round(c.dp_deg)}°</strong></div>`;
    }).join("");
    tile.el.querySelector(".mt-legend").innerHTML =
      `${rows}<div class="mt-note">CDIP MOP model</div>`;
  }
  // Mount into the sheet placeholder for break d, or stop if the
  // sheet closed / mode changed. Called at the end of renderSheet
  // and when partitions arrive.
  function meshTileMount(d) {
    const holder = document.querySelector("[data-meshtile]");
    if (!d || !holder || ciMode || lbMode || spotCam ||
        !document.body.classList.contains("sheet-open")) { meshTileStop(); return; }
    const normal = d.mop && MOP_NORMALS[d.mop.point];
    if (normal == null || !d.mop || d.mop.hs_m == null) { meshTileStop(); holder.remove(); return; }
    if (!meshTile) meshTile = meshTileBuild();
    if (!meshTile) { holder.remove(); return; }
    const tile = meshTile;
    if (tile.el.parentNode !== holder) holder.appendChild(tile.el);
    const entry = partitionsForSpot(d.spot);
    let comps = entry && entry.components && entry.components.length ? entry.components : null;
    const bulkFallback = !comps || comps.some(c => c.kind === "bulk");
    if (!comps) {
      comps = (d.mop.tp_s > 0 && d.mop.dp_deg != null)
        ? [{ hs_m: d.mop.hs_m, tp_s: d.mop.tp_s, dp_deg: d.mop.dp_deg, kind: "bulk" }] : [];
    }
    comps = comps.filter(c => c.hs_m > 0 && c.tp_s > 0 && c.dp_deg != null);
    if (!comps.length) { meshTileStop(); holder.remove(); return; }
    const sig = d.spot.name + "|" + comps.map(c => `${c.hs_m}/${c.tp_s}/${c.dp_deg}/${c.kind}`).join(",");
    if (tile.sig !== sig) {
      tile.sig = sig; tile.name = d.spot.name; tile.comps = comps; tile.normal = normal;
      meshTileLegend(tile, d, entry, bulkFallback);
    }
    meshTileStop();
    if (REDUCED) { meshTileDraw(tile, 1.25); return; }
    const frame = () => {
      tile.raf = 0;
      if (!tile.el.isConnected || !document.body.classList.contains("sheet-open") || spotCam) return;
      // About 30 fps, like the flow field: swell this slow looks the same
      // and the phone draws half as much.
      const now = performance.now();
      if (tile.visible && !(now - tile.last < 30)) { tile.last = now; meshTileDraw(tile, (now - tile.t0) / 1000); }
      tile.raf = requestAnimationFrame(frame);
    };
    tile.raf = requestAnimationFrame(frame);
  }
  // Which water rule is holding a cap, read from its reason sentence.
  // Case-insensitive on purpose: the Dec 19 copy pass capitalized the
  // reasons and lowercase checks then called a county posting "rain
  // runoff".
  function capIs(cap, word) { return !!(cap && cap.reason && cap.reason.toLowerCase().includes(word)); }
  function outlookLine(o, cap) {
    if (!o || o.level === "low") return "";
    const names = { high: "Likely dirty", elevated: "Possibly dirty" };
    let head = "";
    {
      let w = "";
      const winEnd = o.window && o.window.to ? ptEndOf(o.window.to) : null;
      if (o.window && cap && cap.until && winEnd && cap.until > winEnd) {
        // The cap the card enforces outlasts the outlook's clearing
        // window (audit W-2): never print the earlier date. Name the
        // longer rule instead.
        const u = `${ptStr(cap.until, { weekday: "short" })} ${ptStr(cap.until, { hour: "numeric" })}`;
        w = capIs(cap, "county")
          ? ` County posting runs longer, past ${u}.`
          : ` 72 h rule runs longer, to ${u}.`;
      } else if (o.window) {
        const f = dstr(o.window.from);
        w = o.window.to ? ` Clears ${f} to ${dstr(o.window.to)}.` : " County samples decide.";
      }
      head = `<b>${names[o.level] || o.level}</b>.${w}`;
    }
    return `<div class="w-line outlook">Outlook: ${head}</div>`;
    function dstr(iso) {
      const p = (iso || "").split("-").map(Number);
      return p.length === 3 ? new Date(p[0], p[1] - 1, p[2]).toLocaleDateString([], { month: "short", day: "numeric" }) : iso;
    }
  }
  function outlookCap(spot, outlook, flatCap) {
    if (!outlook) return null;
    const applies = outlook.level === "high" || (outlook.level === "elevated" && OUTLETS[spot.name]);
    if (!applies) return null;
    let until;
    if (outlook.window && outlook.window.to) until = ptEndOf(outlook.window.to);
    else if (outlook.window) until = new Date(Date.now() + 6 * 86400000);
    else if (flatCap) until = flatCap.until;
    else until = new Date(Date.now() + 72 * 3600000);
    return { until, reason: outlook.level === "high" ? "Dirty water (outlook)." : "Possibly dirty water (outlook)." };
  }
  // ---------------- NWS surf zone forecast ----------------
  let nwsCache = null;
  // Every warning, advisory and beach hazards statement headline in the
  // zone text, most serious first. Matching ADVISORY alone dropped the
  // warnings. Mirrored in server/coast.py (srf_alerts).
  const ALERT_RANK = ["WARNING", "ADVISORY", "HAZARDS STATEMENT"];
  function srfAlerts(zone) {
    const rank = a => ALERT_RANK.findIndex(k => a.includes(k));
    return [...zone.matchAll(/\.\.\.([A-Z][A-Z\s]*?(?:WARNING|ADVISORY|HAZARDS STATEMENT)[^.]*)\.\.\./g)]
      .map(m => m[1].replace(/\s+/g, " ").trim())
      .filter(a => !/CANCEL|EXPIRED/.test(a))
      .sort((a, b) => rank(a) - rank(b));
  }
  // Title case for reading, with clock and zone letters left as capitals.
  // The feed shouts; this reads as a sentence. Days, months and local
  // place names keep their capital.
  const alertCase = a => a.toLowerCase()
    .replace(/\b(am|pm|pst|pdt|nws)\b/g, w => w.toUpperCase())
    .replace(/\b((mon|tues|wednes|thurs|fri|satur|sun)day|january|february|march|april|may(?= \d)|june|july|august|september|october|november|december|orange|county|san|diego|santa|ana|clemente|newport|huntington|laguna|dana point|beach(?=es of)|pacific|california)\b/g, w => w.replace(/\b\w/g, c => c.toUpperCase()))
    .replace(/^\W*\w/, c => c.toUpperCase());
  async function loadNWS() {
    if (nwsCache) return nwsCache;
    try {
      const lst = await getJSON("https://api.weather.gov/products/types/SRF/locations/SGX");
      const id = lst["@graph"][0].id;
      const prod = await getJSON("https://api.weather.gov/products/" + id);
      const m = (prod.productText || "").match(/Orange County Coastal Areas-([\s\S]*?)(?=\nCAZ\d|\$\$)/);
      if (!m) return null;
      const z = m[1];
      const pick = re => { const mm = z.match(re); return mm ? mm[1].replace(/\s+/g, " ").trim() : null; };
      nwsCache = {
        rip: pick(/Rip Current Risk\*?\.*\s*(Low|Moderate|High)/i),
        surf: pick(/Surf Height\.*\s*([0-9]+(?:\s*to\s*[0-9]+)?\s*feet)/i),
        temp: pick(/Water Temperature\.*\s*([0-9]+(?:\s*to\s*[0-9]+)?\s*degrees)/i),
        alerts: srfAlerts(z),
      };
      return nwsCache;
    } catch (e) { return null; }
  }
  // The NWS zone text sometimes carries a stale water temperature
  // (70 to 72 degrees in December). Show it only when it is plausible:
  // within 7 degrees of the Newport monthly mean, or corroborated by
  // a buoy's own water temperature within 4 degrees. Two sources
  // agreeing beats a calendar; a lone outlier gets dropped.
  const TEMP_CLIM = [58, 58, 59, 61, 64, 67, 70, 71, 70, 67, 62, 59];
  function nwsTempPlausible(t) {
    const m = /(\d+)/.exec(t || ""); if (!m) return false;
    const v = +m[1];
    if (Math.abs(v - TEMP_CLIM[ptParts(Date.now()).m]) <= 7) return true;
    if (serverSpots) for (const s of Object.values(serverSpots)) {
      if (s && s.buoy && s.buoy.wtmp_f != null && Math.abs(v - s.buoy.wtmp_f) <= 4) return true;
    }
    return false;
  }
  function paintNWS(n) {
    const el = $("#nws"); if (!el) return;
    if (!n || (!n.rip && !n.surf && !n.alerts.length)) { el.innerHTML = ""; return; }
    const bits = [];
    if (n.rip) bits.push(`Rip risk <b>${esc(n.rip)}</b>`);
    if (n.surf) bits.push(`Surf <b>${esc(n.surf)}</b>`);
    const adv = n.alerts.map(a => `<div class="g-s">${esc(alertCase(a))}</div>`).join("");
    el.innerHTML = `<div class="glance-card nws"><div class="g-k">NWS</div><div class="g-v" style="font-size:13.5px">${bits.join(" · ")}</div>${adv}</div>`;
  }
  // ---------------- our data server (buoys), when configured ----------------
  let serverSpots = null, serverTried = false;
  async function loadServerSpots() {
    if (!SOCAL_API) return null;
    try {
      const d = await getJSON(SOCAL_API + "/api/spots");
      const map = {};
      (d.spots || []).forEach(s => { map[s.name] = s; });
      return map;
    } catch (e) { return null; }
  }
  let tideCache = null, tidePromise = null;
  // Every spot asks at once on load: they share one request, and a
  // failed one is cleared so the next load tries again.
  function nextTide() {
    if (!tidePromise) tidePromise = loadTide().finally(() => { tidePromise = null; });
    return tidePromise;
  }
  async function loadTide() {
    try {
      if (!tideCache) {
        // Begin yesterday, in Pacific date parts: toISOString is UTC, and
        // from 4 PM PT on it named tomorrow, leaving no past prediction
        // to interpolate from and blanking the tide readout all evening.
        const begin = ptYmd(Date.now() - 86400000).replace(/-/g, "");
        tideCache = (await getJSON(`https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=predictions&application=socal-coast&begin_date=${begin}&range=180&datum=MLLW&station=9410580&time_zone=lst_ldt&units=english&interval=hilo&format=json`)).predictions || null;
        for (const p of tideCache) p.ms = ptStamp(p.t);
      }
      const now = Date.now();
      for (const p of tideCache) {
        const t = p.ms;
        if (t > now) return { kind: p.type === "H" ? "High" : "Low", ft: parseFloat(p.v), when: new Date(t) };
      }
    } catch (e) { }
    return null;
  }
  // An old buoy reading does not set the call (Kevin's call, Dec 24,
  // 2026): past 3 hours the offshore model takes over, and the card
  // says so. With no model height to switch to, the old reading stays,
  // dimmed and dated. Mirrored in server/coast.py (buoy_too_old).
  const BUOY_MAX_AGE_H = 3;
  function buoyTooOld(iso, modelFt, now) {
    const t = iso ? new Date(iso).getTime() : NaN;
    return modelFt != null && now - t > BUOY_MAX_AGE_H * 3600000;
  }
  async function loadSpot(spot) {
    const [marine, wx, gauge, tide] = await Promise.all([
      getJSON(`https://marine-api.open-meteo.com/v1/marine?latitude=${spot.lat}&longitude=${spot.lon}&current=wave_height,wave_direction,wave_period&hourly=wave_height,swell_wave_height,swell_wave_period,swell_wave_direction,wind_wave_height&forecast_days=6&timezone=America%2FLos_Angeles`).catch(() => null),
      getJSON(`https://api.open-meteo.com/v1/forecast?latitude=${spot.lat}&longitude=${spot.lon}&current=wind_speed_10m,wind_direction_10m&hourly=wind_speed_10m,wind_direction_10m&forecast_days=6&timezone=America%2FLos_Angeles&wind_speed_unit=mph`).catch(() => null),
      pickGauge(spot.lat, spot.lon),
      nextTide(),
    ]);
    let swellFt = null, period = null, swellDir = null, sizeFt = null, windwaveFt = null, source = "Offshore model";
    if (marine && marine.hourly) {
      const h = ptParts(Date.now()).h;
      const i = Math.min(h, marine.hourly.swell_wave_height.length - 1);
      if (marine.hourly.swell_wave_height[i] != null) swellFt = marine.hourly.swell_wave_height[i] * M2FT;
      period = marine.hourly.swell_wave_period[i];
      swellDir = marine.hourly.swell_wave_direction[i];
      if (marine.hourly.wind_wave_height && marine.hourly.wind_wave_height[i] != null) windwaveFt = marine.hourly.wind_wave_height[i] * M2FT;
    }
    if (marine && marine.current && marine.current.wave_height != null) sizeFt = marine.current.wave_height * M2FT;
    if (sizeFt == null) sizeFt = swellFt;
    // Our server, when configured, replaces model swell with the measured
    // buoy reading and labels it, unless that reading is too old. The card always says where its number
    // came from.
    const srv = serverSpots && serverSpots[spot.name];
    const buoyOld = !!(srv && srv.buoy && srv.buoy.swell_ft != null && buoyTooOld(srv.buoy.time_utc, sizeFt, Date.now()));
    if (srv && srv.buoy && srv.buoy.swell_ft != null && !buoyOld) {
      swellFt = srv.buoy.swell_ft;
      period = srv.buoy.swell_period;
      swellDir = null;
      sizeFt = srv.buoy.wvht_ft != null ? srv.buoy.wvht_ft : swellFt;
      windwaveFt = srv.buoy.windwave_ft;
      const bMi = srv.buoy.lat != null ? Math.round(Math.hypot((srv.buoy.lat - spot.lat) * 69, (srv.buoy.lon - spot.lon) * 55)) : null;
      source = `Buoy ${srv.buoy.station} (NDBC)${bMi != null ? `, ${bMi} mi away` : ""}`;
      var swellDirLabel = srv.buoy.swell_dir || null;
    }
    let wind = null;
    if (wx && wx.current) { const c = windClass(wx.current.wind_direction_10m, wx.current.wind_speed_10m); wind = { ...c, mph: wx.current.wind_speed_10m, dir: wx.current.wind_direction_10m }; }
    const scored = scoreSpot(sizeFt, period, wind, windwaveFt, swellFt);
    const runoff = gauge ? runoffStatus(gauge.in || {}) : { state: "unknown" };
    const posted = !!countyWords(countyDoc, spot);
    const flatCap = waterCap(runoff, posted);
    const outlook = (srv && srv.outlook) || outlookForSpot(spot);
    const mop = (srv && srv.mop) || mopForSpot(spot);
    const oc = outlookCap(spot, outlook, flatCap);
    const cap = oc && (!flatCap || oc.until > flatCap.until) ? oc : flatCap;
    if (cap && Date.now() < cap.until.getTime()) {
      scored.score = Math.min(scored.score, WATER_CAP_SCORE);
      scored.verdict = "Skip it"; scored.cls = "bad";
      scored.why = [cap.reason, ...scored.why];
    }
    noRainCap(scored, runoff);
    // ---- hourly series, today + 5 days of forecast. Index = hours since
    // today midnight local. The day timelines and the forecast scrubber
    // both read from this; hourly total height is the model's own
    // wave_height, the same quantity the live fallback reads. The energy
    // sum of swell and wind waves is only the backup: it leaves out the
    // second swell and read 0.55 ft low on average across the archive.
    let series = null;
    if (marine && marine.hourly && wx && wx.hourly) {
      const n = Math.min(marine.hourly.swell_wave_height.length, wx.hourly.wind_speed_10m.length);
      series = [];
      for (let i = 0; i < n; i++) series.push({
        tot: marine.hourly.wave_height && marine.hourly.wave_height[i] != null ? marine.hourly.wave_height[i] * M2FT : null,
        sw: marine.hourly.swell_wave_height[i] != null ? marine.hourly.swell_wave_height[i] * M2FT : null,
        per: marine.hourly.swell_wave_period[i],
        sd: marine.hourly.swell_wave_direction ? marine.hourly.swell_wave_direction[i] : null,
        ww: marine.hourly.wind_wave_height && marine.hourly.wind_wave_height[i] != null ? marine.hourly.wind_wave_height[i] * M2FT : null,
        ws: wx.hourly.wind_speed_10m[i], wd: wx.hourly.wind_direction_10m[i],
      });
    }
    const timeline = dayTimeline({ series, cap, spot, runoff }, 0);
    const bestWin = timeline ? bestWinFor(timeline, true) : null;
    return { spot, swellFt, totalFt: sizeFt, windwaveFt, buoyOld, buoyObs: (srv && srv.buoy && srv.buoy.time_utc) || null, period, swellDir, swellDirLabel: typeof swellDirLabel !== "undefined" ? swellDirLabel : null, wind, tide, gauge, source, series, timeline, bestWin, runoff, cap, outlook, mop, buoyWvht: (srv && srv.buoy && srv.buoy.wvht_ft != null) ? srv.buoy.wvht_ft : null, buoyWtmp: (srv && srv.buoy && srv.buoy.wtmp_f != null) ? srv.buoy.wtmp_f : null, buoyStation: (srv && srv.buoy && srv.buoy.station) || null, ...scored };
  }
  function scoreForHour(d, idx) {
    const s = d.series && d.series[idx];
    if (!s || s.sw == null) return null;
    const tot = s.tot != null ? s.tot : s.ww == null ? s.sw : Math.sqrt(s.sw * s.sw + s.ww * s.ww);
    let w = null;
    if (s.ws != null) { const c = windClass(s.wd, s.ws); w = { ...c, mph: s.ws, dir: s.wd }; }
    const r = { ...scoreSpot(tot, s.per, w, s.ww, s.sw), sw: s.sw, tot, ww: s.ww, per: s.per, sd: s.sd, wind: w, capped: false };
    const t = new Date(ptMidnight().getTime() + idx * 3600000);
    if (d.cap) {
      if (t < d.cap.until) {
        r.score = Math.min(r.score, WATER_CAP_SCORE);
        r.verdict = "Skip it"; r.cls = "bad";
        r.why = [d.cap.reason, ...r.why];
        r.capped = true;
      }
    }
    // Same 72 h reach as the "No rain data" note (rainMissing).
    if (t - Date.now() < 72 * 3600000) noRainCap(r, d.runoff);
    return r;
  }
  // What a spot shows for the lever's hour. When the forecast has a hole
  // there it is "No data", never the live reading under a future time.
  // A water cap still running at that hour keeps its "Skip it".
  function hourView(d, idx) {
    const r = scoreForHour(d, idx);
    if (r) return r;
    const t = new Date(ptMidnight().getTime() + idx * 3600000);
    const capped = !!(d.cap && t < d.cap.until);
    return { score: 0, verdict: capped ? "Skip it" : "No data", cls: "bad", why: [capped ? d.cap.reason : "No forecast for this hour."], sw: null, tot: null, ww: null, per: null, sd: null, wind: null, capped };
  }
  function sunTimes(date, lat, lon) {
    // NOAA solar approximation. Returns {sunrise, sunset} as Dates for
    // the local calendar day in `date`, or null where the sun does not
    // rise or set (never at this latitude). Verified against Newport,
    // dates and times: Dec 3 sunrise Dec 3 6:39 AM, sunset Dec 3
    // 4:43 PM; solstice 5:41 AM / 8:04 PM.
    const { y, m, d: dd } = ptParts(date);
    const doy = (Date.UTC(y, m, dd) - Date.UTC(y, 0, 0)) / 86400000;
    const lngHour = lon / 15;
    const calc = isRise => {
      const t = doy + (((isRise ? 6 : 18) - lngHour) / 24);
      const M = (0.9856 * t) - 3.289;
      const rad = Math.PI / 180;
      let L = M + 1.916 * Math.sin(M * rad) + 0.020 * Math.sin(2 * M * rad) + 282.634;
      L = ((L % 360) + 360) % 360;
      let RA = Math.atan(0.91764 * Math.tan(L * rad)) / rad;
      RA = ((RA % 360) + 360) % 360;
      RA += Math.floor(L / 90) * 90 - Math.floor(RA / 90) * 90;
      RA /= 15;
      const sinDec = 0.39782 * Math.sin(L * rad);
      const cosDec = Math.cos(Math.asin(sinDec));
      const cosH = (Math.cos(90.833 * rad) - sinDec * Math.sin(lat * rad)) / (cosDec * Math.cos(lat * rad));
      if (cosH > 1 || cosH < -1) return null;
      let H = Math.acos(cosH) / rad;
      if (isRise) H = 360 - H;
      H /= 15;
      const T = H + RA - 0.06571 * t - 6.622;
      const UT = T - lngHour;
      // The raw algorithm can land the event on the neighboring UTC
      // day (a winter sunset here computes as 00:43 UTC, which is the
      // previous local evening). Pull the instant onto the requested
      // local date.
      const dayStart = ptAt(y, m, dd).getTime();
      let inst = Date.UTC(y, m, dd) + UT * 3600000;
      while (inst < dayStart) inst += 86400000;
      while (inst >= dayStart + 86400000) inst -= 86400000;
      return new Date(inst);
    };
    const sunrise = calc(true), sunset = calc(false);
    return sunrise && sunset ? { sunrise, sunset } : null;
  }
  function dayTimeline(d, dayIdx) {
    if (!d.series) return null;
    const date = ptMidnight(dayIdx), day = ptParts(date);
    const sun = d.spot ? sunTimes(date, d.spot.lat, d.spot.lon) : null;
    const tl = [];
    for (let h = 5; h <= 20; h++) {
      const s = scoreForHour(d, dayIdx * 24 + h); if (!s) return null;
      const mid = ptAt(day.y, day.m, day.d, h, 30);
      const night = sun ? (mid < sun.sunrise || mid > sun.sunset) : (h < 7 || h > 16);
      tl.push({ h, score: s.score, raw: s.rawScore ?? s.score, cls: s.cls, night, capped: !!s.capped });
    }
    return tl;
  }
  function bestWinFor(tl, isToday) {
    // Best 3-hour window in daylight. For today, a window that has
    // already ended does not count. Null when nothing qualifies: the
    // card then says the best window was earlier today.
    if (!tl || tl.length < 3) return null;
    const nowH = ptParts(Date.now()).h;
    let best = null;
    for (let i = 0; i + 2 < tl.length; i++) {
      const w = [tl[i], tl[i + 1], tl[i + 2]];
      if (w.some(c => c.night)) continue;
      if (w.some(c => c.capped)) continue;
      if (isToday && w[2].h + 1 <= nowH) continue;
      const a = (w[0].raw + w[1].raw + w[2].raw) / 3;
      if (!best || a > best.avg) best = { start: w[0].h, end: w[2].h + 1, avg: a };
    }
    return best;
  }
  function tideNextAt(date) {
    if (!tideCache) return null;
    const t0 = date.getTime();
    for (const p of tideCache) {
      const t = p.ms;
      if (t > t0) return { kind: p.type === "H" ? "High" : "Low", ft: parseFloat(p.v), when: new Date(t) };
    }
    return null;
  }
  function tideAt(date) {
    // Cosine interpolation between the day's high/low predictions.
    if (!tideCache || tideCache.length < 2) return null;
    const pts = tideCache.map(p => ({ t: p.ms, v: parseFloat(p.v) }));
    const t = date.getTime();
    for (let i = 0; i + 1 < pts.length; i++) {
      if (t >= pts[i].t && t <= pts[i + 1].t) {
        const f = (t - pts[i].t) / (pts[i + 1].t - pts[i].t);
        return { ft: pts[i].v + (pts[i + 1].v - pts[i].v) * (0.5 - 0.5 * Math.cos(Math.PI * f)), rising: pts[i + 1].v > pts[i].v };
      }
    }
    return null;
  }
  // ---------------- forecast scrubber ----------------
  // One selection for the whole Surf tab: null is "now" (live, buoy-fed).
  // Any other value is an hour index into the 6-day series. Dragging or
  // pressing play re-scores every card for that hour.
  let selIdx = null, playTimer = null;
  // HIG: respect Reduce Motion. Auto-playing animation (the forecast
  // play, the chip rotation, the flow loop) stands down when it is on;
  // manual scrubbing and a single static field frame remain.
  // Live (motion audit finding 16): a Reduce Motion change applies
  // without a reload. The play gate and the static-frame helper read
  // REDUCED at call time; the flow loop and the chip rotation are
  // restarted here so they switch modes; a running auto-play stops.
  let REDUCED = false, reducedMQ = null;
  try { reducedMQ = matchMedia("(prefers-reduced-motion: reduce)"); REDUCED = reducedMQ.matches; } catch (e) { }
  function onReducedChange() {
    const was = REDUCED; REDUCED = !!reducedMQ.matches;
    if (was === REDUCED) return;
    if (REDUCED && playTimer) stopPlay(); // the next press steps one hour
    if (flowCanvas && !flowPaused) { // under an open sheet, closeSheet's resume picks the new mode
      stopFlow();
      if (!REDUCED) flowParts.forEach(p => { p.age = Math.floor(Math.random() * p.max); }); // no synchronized respawn wave
      startFlow(); // loop, or one static frame
    }
    if (lastAll) updateChip(lastAll); // rotation stops or resumes
  }
  if (reducedMQ) {
    if (reducedMQ.addEventListener) reducedMQ.addEventListener("change", onReducedChange);
    else if (reducedMQ.addListener) reducedMQ.addListener(onReducedChange);
  }
  // ---------------- cold-open intro (research/LOAD_INTRO_BRIEF.md) ----------------
  // A short brand beat over the app, which boots underneath. index.html
  // holds the lockup and glass.css plays it from the first paint; this only
  // decides when it leaves: every beat done, the finished lockup held 400 ms,
  // and the map drawn (Kevin's call, Jan 1, 2027; it used to leave on a timer).
  // The CSS cap ends it at 6 s regardless. A tap skips straight to the fade.
  let introAt = () => 0; // ms into the intro, 0 when it is not up
  let introHold = false; // the app is about to reload itself: do not leave yet
  (function intro() {
    const el = document.getElementById("intro"), root = document.documentElement;
    if (!el) return;
    const done = () => { el.remove(); root.classList.remove("intro"); introAt = () => 0; };
    if (!root.classList.contains("intro")) { done(); return; } // not a cold open: it was never shown
    const anims = el.getAnimations ? el.getAnimations({ subtree: true }) : [];
    const cap = anims.find(a => a.animationName === "in-cap");
    if (cap && cap.playState === "finished") { done(); return; } // scripts came after the cap
    el.addEventListener("animationend", e => { if (e.animationName === "in-cap") done(); });
    const from = parseFloat(root.style.getPropertyValue("--in-at")) || 0;
    // From its start time, not currentTime, which stands still whenever the
    // booting map holds up a frame. Not started yet counts as 1.
    introAt = () => from + Math.max(1, cap && cap.startTime != null ? performance.now() - cap.startTime : 0);
    let out = false;
    function exit() {
      if (out || introHold) return; out = true; introAt = () => 0;
      el.classList.add("in-out"); // the --dur-3 fade; it keeps taking taps until it is removed
      setTimeout(done, parseFloat(getComputedStyle(root).getPropertyValue("--dur-3")) || 0);
    }
    el.addEventListener("pointerdown", exit);
    const wait = ms => new Promise(r => setTimeout(r, Math.max(0, ms)));
    const beats = anims.filter(a => /^in-(mark|letter|wipe)$/.test(a.animationName)).map(a => a.finished);
    // Lockup complete at 1360 ms, held to 1760. Under Reduce Motion there
    // are no beats: the still lockup stands 600 ms.
    const played = Promise.all(beats).then(() => wait((beats.length ? 1760 : 600) - introAt()));
    const m = window.__socalMap;
    // "load" may already have fired before this script arrived, so any
    // later frame with everything in also counts.
    const drawn = !m || m.loaded() ? null : new Promise(r => {
      const look = () => { if (m.loaded()) { m.off("render", look); r(); } };
      m.on("render", look); m.once("load", r);
    });
    Promise.all([played, drawn]).then(exit, exit);
  })();
  const nowIdx = () => ptParts(Date.now()).h;
  const selDate = () => new Date(ptMidnight().getTime() + selIdx * 3600000);
  function selLabel() {
    if (selIdx == null) return "Now";
    const d = selDate();
    const day = ptYmd(d) === ptYmd(Date.now()) ? "Today" : ptStr(d, { weekday: "short", month: "short", day: "numeric" });
    return `${day} ${hrLabel(ptParts(d).h)}`;
  }
  function syncScrub() {
    const l = $("#sc-label"); if (l) { l.textContent = selLabel(); l.style.visibility = selIdx == null ? "hidden" : ""; }
    const r = $("#sc-range");
    if (r) {
      if (selIdx != null) r.value = selIdx;
      const p = (r.value / 143) * 100;
      r.style.backgroundImage = `linear-gradient(90deg, #3b9eff ${p}%, rgba(160,175,200,.28) ${p}%)`;
      if (l) {
        // centered on the knob: the thumb's true center travels the
        // track inset by its own radius, so aim there, then clamp so
        // the bubble itself never crosses the slider's edges
        const half = l.offsetWidth / 2, w = r.clientWidth, th = 10;
        const thumbCx = r.offsetLeft + th + (p / 100) * (w - th * 2);
        const cx = Math.min(r.offsetLeft + w - half, Math.max(r.offsetLeft + half, thumbCx));
        l.style.left = cx + "px";
      }
    }
    const t = $("#sc-title");
    if (t) t.textContent = "";
    const s = $("#sc-sub");
    if (s) s.textContent = "";
    renderTide();
    renderSwell();
    drawStaticFlow(false);
  }
  // Tide lives in the lever as a vertical gauge: the level rises and
  // falls with the selected hour, ticks mark the five-day high and low.
  let tideRange = null;
  function renderTide() {
    const txt = $("#td-text"), fill = $(".td-fillv"), dot = $("#td-dot");
    if (!txt || !tideCache || tideCache.length < 2) return;
    const base = ptMidnight();
    if (!tideRange || tideRange.src !== tideCache) {
      const fts = [];
      for (let i = 0; i <= 143; i++) { const td = tideAt(new Date(base.getTime() + i * 3600000)); if (td) fts.push(td.ft); }
      if (fts.length > 2) {
        const mn = Math.min(...fts), mx = Math.max(...fts);
        tideRange = { src: tideCache, lo: mn - 0.3, hi: mx + 0.3, mn, mx };
        const hk = $("#td-tick-hi"), lk = $("#td-tick-lo");
        if (hk) hk.style.bottom = ((mx - tideRange.lo) / (tideRange.hi - tideRange.lo)) * 100 + "%";
        if (lk) lk.style.bottom = ((mn - tideRange.lo) / (tideRange.hi - tideRange.lo)) * 100 + "%";
      }
    }
    const when = selIdx == null ? new Date() : selDate();
    const td = tideAt(when);
    const gauge = $(".td-gauge"); if (gauge) gauge.classList.toggle("on", !!(td && tideRange));
    if (!td || !tideRange) { txt.textContent = ""; return; }
    const pct = Math.max(0, Math.min(100, ((td.ft - tideRange.lo) / (tideRange.hi - tideRange.lo)) * 100));
    if (fill) fill.style.transform = `scaleY(${pct / 100})`;
    if (dot) dot.style.bottom = pct + "%";
    if (selIdx == null) {
      let nx = null;
      for (const p of tideCache) { const tt = new Date(p.ms); if (tt > when) { nx = { kind: p.type === "H" ? "High" : "Low", ft: parseFloat(p.v), when: tt }; break; } }
      txt.textContent = `${td.ft.toFixed(1)} ft ${td.rising ? "rising" : "falling"}${nx ? ` · ${nx.kind} ${ptStr(nx.when, { hour: "numeric", minute: "2-digit" })}` : ""}`;
    } else {
      txt.textContent = `${td.ft.toFixed(1)} ft ${td.rising ? "rising" : "falling"}`;
    }
  }
  // The swell scale gets a marker: the size at the center of the map
  // for the selected hour, so the legend and the wash stay in step.
  function renderSwell() {
    const mk = $("#sw-marker"), tx = $("#sw-text");
    if (!mk) return;
    const m = window.__socalMap;
    let h = null;
    if (m) {
      const c = m.getCenter(), idx = selIdx == null ? nowIdx() : selIdx;
      const offs = [[0, 0], [-0.15, -0.15], [-0.35, -0.15], [-0.15, -0.35], [-0.35, -0.35], [-0.55, -0.2]];
      for (const [dx, dy] of offs) { const f = flowAt(c.lng + dx, c.lat + dy, idx); const v = f ? (f.totH != null ? f.totH : f.swH) : null; if (v != null) { h = v; break; } }
    }
    if (h == null) { mk.style.display = "none"; if (tx) tx.textContent = ""; return; }
    mk.style.display = "";
    mk.style.left = Math.max(0, Math.min(100, (h / 8) * 100)) + "%";
    if (tx) tx.textContent = fmtFt(h) + " ft";
  }
  function stopPlay() {
    if (playTimer) { clearInterval(playTimer); playTimer = null; }
    const b = $("#sc-play"); if (b) b.innerHTML = '<svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true"><path d="M8.5 5.5v13l11-6.5z" fill="#fff"/></svg>';
  }
  function startPlay() {
    if (REDUCED) { // one step per press instead of auto-play
      selIdx = selIdx == null ? nowIdx() + 1 : Math.min(143, selIdx + 1);
      syncScrub(); if (lastAll) paintSpots(lastAll);
      return;
    }
    const b = $("#sc-play"); if (b) b.innerHTML = '<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1.2" fill="#fff"/><rect x="14" y="5" width="4" height="14" rx="1.2" fill="#fff"/></svg>';
    if (selIdx == null) { selIdx = nowIdx(); syncScrub(); if (lastAll) paintSpots(lastAll); }
    playTimer = setInterval(() => {
      selIdx++;
      if (selIdx > 143) { selIdx = 143; stopPlay(); }
      syncScrub(); if (lastAll) paintSpots(lastAll);
      if (selIdx >= 143) stopPlay();
    }, 650);
  }
  // Opening the drawer stops playback too (audit finding 3): on a phone
  // it covers the play button. Every path that opens it (the upstream
  // hamburger, showTab) does so by dropping body.panel-hidden, so watch
  // for that transition rather than patching app.js. Closing does not
  // resume; the user restarts play.
  if (window.MutationObserver) {
    let drawerWasOpen = !document.body.classList.contains("panel-hidden");
    new MutationObserver(() => {
      const open = !document.body.classList.contains("panel-hidden");
      if (open && !drawerWasOpen) {
        if (!deskMQ.matches) stopPlay();
        else if (document.body.classList.contains("sheet-open")) closeSheet();
      }
      drawerWasOpen = open;
    }).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  }
  function scrubUI() {
    if ($("#scrub")) return;
    // The player is the map's lever now, styled after the original rain
    // lever: a floating glass card docked at the bottom of the map with
    // the big round play button, a title, and a labeled timeline.
    const el = document.createElement("div");
    el.id = "scrub";
    const ticks = [0, 24, 48, 72, 96, 120, 143].map(i => {
      const d = new Date(ptMidnight().getTime() + i * 3600000);
      const lab = i === 143 ? "+5d" : ptStr(d, { weekday: "short" });
      const jump = i === 143 ? 143 : Math.min(i + 7, 143);
      const aria = i === 143 ? "End of the forecast" : ptStr(d, { weekday: "long" }) + " morning";
      return `<button type="button" class="lv-tick" data-jump="${jump}" aria-label="${aria}" style="left:${(i / 143) * 100}%">${lab}</button>`;
    }).join("");
    el.innerHTML = `<div class="lv-main"><button id="sc-play" type="button" aria-label="Play the forecast"><svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true"><path d="M8.5 5.5v13l11-6.5z" fill="#fff"/></svg></button><div class="lv-slider"><div id="sc-label">Now</div><input id="sc-range" type="range" min="0" max="143" step="1" value="${nowIdx()}" aria-label="Forecast time, next five days"><div class="lv-ticks">${ticks}</div></div><button id="sc-now" type="button">Now</button></div><div class="lv-data"><div class="lv-tide2"><div class="td-gauge"><div class="td-fillv"></div><div class="td-tick" id="td-tick-hi"></div><div class="td-tick" id="td-tick-lo"></div><div id="td-dot"></div></div><div class="td-side"><div class="lv-h"><span>Tide</span></div><div id="td-text"></div></div></div><div class="lv-scale"><div class="lv-h"><span>Waves</span><span id="sw-text"></span></div><div class="lv-grad"><div id="sw-marker"></div></div><div class="lv-slabels"><span style="left:18.75%">1½</span><span style="left:37.5%">3</span><span style="left:56.25%">4½</span><span style="left:81.25%">6½</span></div></div></div>`;
    document.body.appendChild(el);
    const range = $("#sc-range", el);
    // A drag can fire faster than the screen draws: paint once a frame.
    let dragRAF = 0;
    range.addEventListener("input", () => {
      stopPlay(); selIdx = +range.value;
      if (!dragRAF) dragRAF = requestAnimationFrame(() => { dragRAF = 0; syncScrub(); if (lastAll) paintSpots(lastAll); });
    });
    $("#sc-now", el).onclick = () => { stopPlay(); selIdx = null; range.value = nowIdx(); syncScrub(); if (lastAll) paintSpots(lastAll); };
    // on mobile the Now button is hidden to save width; the label itself
    // becomes the way back to live
    $("#sc-label", el).onclick = () => { stopPlay(); selIdx = null; range.value = nowIdx(); syncScrub(); if (lastAll) paintSpots(lastAll); };
    $("#sc-play", el).onclick = () => { playTimer ? stopPlay() : startPlay(); };
    // Day labels are buttons (persona panel fix 5): tapping one jumps
    // the lever to that day's 7 AM, instead of landing wherever the
    // tap happened to hit the slider track.
    $$(".lv-tick", el).forEach(b => b.onclick = () => { stopPlay(); selIdx = +b.dataset.jump; range.value = selIdx; syncScrub(); if (lastAll) paintSpots(lastAll); });
    // position the bubble now that the card is in the document and has
    // layout; before this it sat at its static top-left corner
    syncScrub();
    // The lever also narrows beside an open panel, so watch its own width.
    if (window.ResizeObserver) new ResizeObserver(() => syncScrub()).observe(el);
    else window.addEventListener("resize", () => syncScrub());
  }
  // ---------------- map tap: the surf touchpoint ----------------
  // The rain cell popup is gone (popupPoint is a no-op in app.js). A tap
  // on the map now offers the surf action: make this your spot.
  let tapPopup = null;
  // Wider than a phone, the drawer and the spot sheet share one panel
  // docked on the left. The map and the lever stay in view and in use,
  // so nothing pauses, and only one of the two is open at a time.
  const deskMQ = matchMedia("(min-width: 761px)");
  // Drawer (Layers/Sources) up: a map tap closes the drawer only.
  // It must not fire pin/spot selection or the pin-my-spot popup;
  // those only happen with the drawer closed (Kevin 2026-12-18).
  const drawerOpen = () => !document.body.classList.contains("panel-hidden");
  const closeDrawer = () => document.body.classList.add("panel-hidden");
  function wireMapTap() {
    const m = window.__socalMap;
    if (!m || wireMapTap.done) return; wireMapTap.done = true;
    m.on("click", e => {
      if (drawerOpen()) { closeDrawer(); return; }
      const t = e.originalEvent && e.originalEvent.target;
      if (t && t.closest && t.closest(".pin, .lpin")) return;
      // Gold buoys are tappable (Kevin 2026-12-18): 44 px hit
      // zone around the rendered sphere. Drawer guard above runs
      // first, so a drawer-open tap never fires a buoy. With a
      // buoy tooltip open, a tap elsewhere dismisses it only.
      if (buoyTapAt(e.point)) return;
      if (buoyTipOpen()) { closeBuoyTip(); return; }
      const { lat, lng } = e.lngLat;
      if (tapPopup) tapPopup.remove();
      const wrap = document.createElement("div");
      wrap.className = "tappop";
      wrap.innerHTML = `<div class="tp-t">Add spot here?</div><input class="tp-name" type="text" value="My spot" aria-label="Name for this spot"><button class="tp-add" type="button">Add</button>`;
      tapPopup = new maplibregl.Popup({ closeButton: true, maxWidth: "240px" }).setLngLat([lng, lat]).setDOMContent(wrap).addTo(m);
      $(".tp-add", wrap).onclick = () => {
        const name = addCustom(($(".tp-name", wrap).value || "").trim() || "My spot", lat, lng);
        if (tapPopup) { tapPopup.remove(); tapPopup = null; }
        sheetName = name; previewData = null;
        loadSurf();
      };
    });
  }
  // ---------------- spot pins on the map ----------------
  // Kept across repaints and updated in place. Rebuilding them on every
  // lever step cost frames, and lost a tap whose dot was replaced
  // while the finger was down.
  const pinMarkers = new Map(); // spot key -> marker
  // Pin display position snapped to the nearest point on the
  // SURF_COAST beach line (Natural Earth + detailed OC trace).
  // Spot lat/lon stay the data coordinates; only the marker
  // moves, so pins sit on the beach instead of floating in the
  // ocean or inland (Kevin screenshots 2026-12-18). Anchor was
  // already center; coordinates were the cause.
  const pinSnapCache = new Map();
  function pinDisplayLngLat(lon, lat) {
    const key = lon.toFixed(4) + "|" + lat.toFixed(4);
    if (pinSnapCache.has(key)) return pinSnapCache.get(key);
    const cosLat = Math.cos(lat * Math.PI / 180) || 1;
    let best = 1e18, out = [lon, lat];
    for (let i = 0; i + 1 < SURF_COAST.length; i++) {
      const ax = SURF_COAST[i][0], ay = SURF_COAST[i][1];
      const dx = (SURF_COAST[i + 1][0] - ax) * cosLat, dy = SURF_COAST[i + 1][1] - ay;
      const px = (lon - ax) * cosLat, py = lat - ay;
      const t = Math.max(0, Math.min(1, (px * dx + py * dy) / (dx * dx + dy * dy || 1)));
      const qx = ax + (SURF_COAST[i + 1][0] - ax) * t, qy = ay + (SURF_COAST[i + 1][1] - ay) * t;
      const d2 = ((lon - qx) * cosLat) ** 2 + (lat - qy) ** 2;
      if (d2 < best) { best = d2; out = [qx, qy]; }
    }
    pinSnapCache.set(key, out);
    return out;
  }
  let recNames = new Set(); // recommended right now, filled by paintSpots
  let scoreByName = {}; // name -> {score, cls}, filled by paintSpots
  function paintPins() {
    const m = window.__socalMap;
    if (!m || !window.maplibregl) return;
    const keep = new Set();
    const pin = (kind, s, open) => {
      const key = [kind, s.name, s.lat, s.lon].join("|");
      keep.add(key);
      let mk = pinMarkers.get(key);
      if (!mk) {
        const el = document.createElement("button");
        el.type = "button"; el.className = kind; el.title = s.name;
        el.onclick = () => { if (drawerOpen()) { closeDrawer(); if (!deskMQ.matches) return; } open(); };
        mk = new maplibregl.Marker({ element: el, anchor: "center" }).setLngLat(pinDisplayLngLat(s.lon, s.lat)).addTo(m);
        pinMarkers.set(key, mk);
      }
      return mk.getElement();
    };
    const sweep = () => { for (const [key, mk] of pinMarkers) if (!keep.has(key)) { mk.remove(); pinMarkers.delete(key); } };
    if (!pinsOn) { sweep(); return; }
    // Dots are earned: a spot gets one only if it is saved (favorite or
    // your own) or recommended (best right now, or scoring 60+). The dot
    // is colored by verdict, so the map itself says where it is good.
    // Saved spots keep a gold ring and star.
    for (const s of allSpots()) {
      const fav = favs.includes(s.name);
      const sc = scoreByName[s.name];
      const dim = !fav && !s.custom && !recNames.has(s.name);
      const el = pin("pin", s, () => openSpotSheet(s.name));
      // Class by class: MapLibre keeps its own classes on the element.
      el.classList.toggle("fav", fav); el.classList.toggle("dim", dim);
      for (const c of ["good", "ok", "bad"]) el.classList.toggle(c, !!sc && sc.cls === c);
      el.setAttribute("aria-label", sc ? `${s.name}, surf score ${sc.score} of 100` : s.name);
      const star = fav ? "★" : "";
      if (el.textContent !== star) el.textContent = star;
    }
    // The library: every named break on the coast gets a small pale dot
    // on load, so the map reads as a coastline of spots. Tapping one
    // loads its live conditions. A library spot already carried as a
    // core or saved spot is skipped (it has its full dot above), and a
    // favorited library spot carries the gold ring.
    for (const sp of SPOT_LIBRARY) {
      if (allSpots().some(x => Math.abs(x.lat - sp.lat) * 111 + Math.abs(x.lon - sp.lon) * 92 < 0.3)) continue;
      const el = pin("lpin", sp, () => openFoundSpot({ name: sp.name, lat: sp.lat, lon: sp.lon }, 0.3));
      el.classList.toggle("fav", favs.includes(sp.name));
      el.setAttribute("aria-label", `${sp.name}, surf spot`);
    }
    sweep();
  }
  // ---------------- custom spots ----------------
  // A user's own spot is often not a named break: a beach access, a street
  // end, an address. They add it by address, geocoded once through
  // OpenStreetMap Nominatim (keyless), stored on this device only, then
  // scored through the same pipeline as the built-in spots.
  let customSpots = [];
  try { customSpots = JSON.parse(localStorage.getItem("socal-custom-spots") || "[]"); } catch (e) { }
  const allSpots = () => [...SPOTS, ...customSpots];
  // Spots are looked up by name, so a second place cannot share one: it
  // gets a number. The same place keeps its name.
  function freeName(name, lat, lon) {
    const taken = n => allSpots().some(x => x.name === n && Math.abs(x.lat - lat) * 111 + Math.abs(x.lon - lon) * 92 >= 0.05);
    let n = name, i = 2;
    while (taken(n)) n = `${name} ${i++}`;
    return n;
  }
  // A street address comes back as "1400, East Oceanfront, ...". The
  // house number alone names nothing, so it keeps its street.
  function placeName(r) {
    const p = r.display_name.split(",").map(x => x.trim());
    return /^\d+[\w\/-]*$/.test(p[0]) && p[1] ? `${p[0]} ${p[1]}` : p[0];
  }
  function addCustom(name, lat, lon) {
    const n = freeName(name, lat, lon);
    if (!allSpots().some(x => x.name === n)) { customSpots = [...customSpots, { name: n, lat, lon, custom: true }]; saveCustom(); }
    if (!favs.includes(n)) { favs = [...favs, n]; try { localStorage.setItem("socal-favs", JSON.stringify(favs)); } catch (e) { } }
    return n;
  }
  function saveCustom() { try { localStorage.setItem("socal-custom-spots", JSON.stringify(customSpots)); } catch (e) { } }
  function removeCustomSpot(name) {
    customSpots = customSpots.filter(s => s.name !== name); saveCustom();
    favs = favs.filter(f => f !== name);
    try { localStorage.setItem("socal-favs", JSON.stringify(favs)); } catch (e) { }
    loadSurf();
  }
  function addSpotUI() {
    const box = $("#spots"); if (!box || $("#addspot")) return;
    const wrap = document.createElement("div");
    wrap.id = "addspot";
    wrap.innerHTML = `<button class="as-open" type="button">+ Add spot</button>
      <div class="as-form" hidden>
        <input class="as-addr" type="text" placeholder="Beach or place" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="done">
        <input class="as-name" type="text" placeholder="Name (optional)" autocomplete="off" enterkeyhint="done">
        <div class="as-row"><button class="as-find" type="button">Find</button><button class="as-cancel" type="button">Cancel</button></div>
        <div class="as-msg"></div>
        <div class="as-results"></div>
      </div>`;
    box.parentNode.insertBefore(wrap, box);
    const form = $(".as-form", wrap), addr = $(".as-addr", wrap), nameIn = $(".as-name", wrap),
      msg = $(".as-msg", wrap), results = $(".as-results", wrap);
    $(".as-open", wrap).onclick = () => { form.hidden = false; $(".as-open", wrap).hidden = true; addr.focus({ preventScroll: true }); };
    $(".as-cancel", wrap).onclick = () => { form.hidden = true; $(".as-open", wrap).hidden = false; msg.textContent = ""; results.innerHTML = ""; };
    $(".as-find", wrap).onclick = async () => {
      const q = addr.value.trim();
      if (!q) { msg.textContent = "Type a beach or place."; return; }
      msg.textContent = "Looking…"; results.innerHTML = ""; syncSearchCard();
      const lib = libMatch(q);
      const libHtml = lib.map((sp, i) => `<button type="button" data-rlib="${i}"><b>${esc(sp.name)}</b> · ${esc(sp.area)} <span class="sr-tag">spot</span></button>`).join("");
      try {
        const rs = await getJSON(`https://nominatim.openstreetmap.org/search?format=jsonv2&limit=5&viewbox=-118.75,34.05,-116.95,32.95&bounded=1&q=${encodeURIComponent(q)}`);
        if (!lib.length && !rs.length) { msg.textContent = "Not found. Try adding the city."; return; }
        msg.textContent = "";
        results.innerHTML = libHtml + rs.map((r, i) => `<button type="button" data-ri="${i}">${esc(r.display_name)}</button>`).join("");
        $$("[data-rlib]", results).forEach(b => b.onclick = () => {
          const sp = lib[+b.dataset.rlib];
          addCustom(nameIn.value.trim() || sp.name, sp.lat, sp.lon);
          loadSurf();
        });
        $$("[data-ri]", results).forEach(b => b.onclick = () => {
          const r = rs[+b.dataset.ri];
          addCustom(nameIn.value.trim() || placeName(r), parseFloat(r.lat), parseFloat(r.lon));
          loadSurf();
        });
      } catch (e) { msg.textContent = "Lookup failed. Try again."; }
    };
  }
  // favorites, stored on this device only
  let favs = [];
  try { favs = JSON.parse(localStorage.getItem("socal-favs") || "[]"); } catch (e) { }
  // Breaks starred before a star also saved: save them now, so their
  // verdicts load with the rest.
  {
    const owed = SPOT_LIBRARY.filter(s => favs.includes(s.name) && !allSpots().some(x => x.name === s.name));
    if (owed.length) { customSpots = [...customSpots, ...owed.map(s => ({ name: s.name, lat: s.lat, lon: s.lon, custom: true }))]; saveCustom(); }
  }
  let lastAll = null;
  // ---------------- animated flow: swell and wind over the ocean ------
  // The rain had its raindrops; the surf gets a current. Two particle
  // sets ride a forecast grid (Open-Meteo, 9 by 6 over the coastal box):
  // blue swell streaks whose speed, length and brightness grow with the
  // swell, and faint wind streaks. Both follow the scrubber's hour.
  const FLOW_BOX = { lon0: -118.62, lon1: -117.22, lat0: 33.12, lat1: 33.88, dLon: 0.16, dLat: 0.14 };
  const FLOW_NX = 9, FLOW_NY = 6;
  // The coastline the wash and flow mask against. Until the design
  // audit (F-4) this was 15 hand-drawn points, and its straight
  // segments cut across the Crystal Cove and Laguna bulges, so the
  // wash stopped 1 to 3 km short of the beach there. This line is
  // CDIP's MOP backbeach trace (transect definitions, ~90 m
  // spacing) simplified to about 45 m tolerance: 162 points.
  const COAST = [[-118.4315, 33.9200], [-118.4110, 33.8812], [-118.4035, 33.8653], [-118.3998, 33.8531], [-118.3997, 33.8512], [-118.4019, 33.8494], [-118.4013, 33.8458], [-118.3999, 33.8435], [-118.3918, 33.8390], [-118.3905, 33.8366], [-118.3906, 33.8186], [-118.3929, 33.8070], [-118.3945, 33.8037], [-118.4052, 33.7996], [-118.4080, 33.7969], [-118.4069, 33.7918], [-118.4188, 33.7859], [-118.4231, 33.7818], [-118.4252, 33.7769], [-118.4280, 33.7742], [-118.4275, 33.7726], [-118.4243, 33.7723], [-118.4226, 33.7713], [-118.4221, 33.7687], [-118.4243, 33.7668], [-118.4226, 33.7660], [-118.4220, 33.7635], [-118.4182, 33.7621], [-118.4181, 33.7595], [-118.4154, 33.7546], [-118.4135, 33.7528], [-118.4143, 33.7512], [-118.4133, 33.7488], [-118.4136, 33.7470], [-118.4115, 33.7430], [-118.4114, 33.7412], [-118.4042, 33.7408], [-118.3994, 33.7362], [-118.3973, 33.7363], [-118.3924, 33.7392], [-118.3826, 33.7422], [-118.3757, 33.7397], [-118.3751, 33.7371], [-118.3717, 33.7384], [-118.3692, 33.7364], [-118.3669, 33.7381], [-118.3627, 33.7375], [-118.3597, 33.7365], [-118.3558, 33.7334], [-118.3514, 33.7274], [-118.3420, 33.7257], [-118.3309, 33.7205], [-118.3238, 33.7184], [-118.3202, 33.7167], [-118.3174, 33.7139], [-118.3125, 33.7144], [-118.3099, 33.7129], [-118.2977, 33.7094], [-118.2961, 33.7083], [-118.2947, 33.7050], [-118.2938, 33.7047], [-118.2886, 33.7054], [-118.2859, 33.7069], [-118.2848, 33.7085], [-118.2828, 33.7088], [-118.2797, 33.7082], [-118.2682, 33.7032], [-118.2650, 33.7036], [-118.2057, 33.7229], [-118.1367, 33.7230], [-118.1830, 33.7637], [-118.1680, 33.7625], [-118.1501, 33.7590], [-118.1344, 33.7531], [-118.1207, 33.7459], [-118.1157, 33.7424], [-118.1015, 33.7362], [-118.1027, 33.7275], [-118.1009, 33.7265], [-118.0999, 33.7262], [-118.0889, 33.7299], [-118.0869, 33.7293], [-118.0548, 33.7025], [-118.0359, 33.6828], [-118.0234, 33.6717], [-118.0010, 33.6548], [-117.9405, 33.6203], [-117.9341, 33.6142], [-117.9292, 33.6072], [-117.9043, 33.6016], [-117.8872, 33.5961], [-117.8737, 33.5931], [-117.8687, 33.5898], [-117.8639, 33.5850], [-117.8571, 33.5823], [-117.8529, 33.5796], [-117.8469, 33.5776], [-117.8406, 33.5741], [-117.8317, 33.5653], [-117.8234, 33.5612], [-117.8199, 33.5578], [-117.8193, 33.5544], [-117.8104, 33.5520], [-117.8043, 33.5470], [-117.7961, 33.5455], [-117.7850, 33.5420], [-117.7821, 33.5394], [-117.7763, 33.5318], [-117.7662, 33.5237], [-117.7604, 33.5151], [-117.7550, 33.5124], [-117.7388, 33.4956], [-117.7377, 33.4902], [-117.7343, 33.4881], [-117.7321, 33.4851], [-117.7270, 33.4838], [-117.7254, 33.4826], [-117.7208, 33.4734], [-117.7155, 33.4656], [-117.7150, 33.4630], [-117.7156, 33.4613], [-117.7142, 33.4601], [-117.7077, 33.4602], [-117.7040, 33.4577], [-117.6917, 33.4550], [-117.6915, 33.4569], [-117.6899, 33.4578], [-117.6893, 33.4616], [-117.6820, 33.4618], [-117.6761, 33.4597], [-117.6667, 33.4537], [-117.6565, 33.4487], [-117.6322, 33.4309], [-117.6221, 33.4216], [-117.6022, 33.3993], [-117.5972, 33.3893], [-117.5943, 33.3858], [-117.5879, 33.3825], [-117.5753, 33.3803], [-117.5725, 33.3790], [-117.5659, 33.3732], [-117.5457, 33.3631], [-117.5101, 33.3370], [-117.4853, 33.3133], [-117.4697, 33.2961], [-117.4416, 33.2631], [-117.4202, 33.2360], [-117.4086, 33.2232], [-117.4039, 33.2163], [-117.4059, 33.2132], [-117.4060, 33.2096], [-117.4050, 33.2081], [-117.4022, 33.2055], [-117.3963, 33.2070], [-117.3948, 33.2058], [-117.3622, 33.1689], [-117.3416, 33.1426], [-117.3371, 33.1325], [-117.3295, 33.1237], [-117.3255, 33.1164], [-117.3132, 33.0885], [-117.3113, 33.0806]];
  // Extended LA-SD coastline for the surface mesh (Kevin spec
  // 2026-12-18): Natural Earth 10m coastline (public domain,
  // nvkelso/natural-earth-vector ne_10m_coastline), trimmed
  // Malibu to the border, Douglas-Peucker simplified at 100 m,
  // spliced onto the detailed OC COAST trace above (NE north
  // of its start, NE south of its end). Island loops (Catalina,
  // San Clemente, Los Coronados, Los Angeles breakwater) from
  // the same source simplified at 150 m, so the mesh clips
  // around them instead of covering land.
  const SURF_COAST = [[-118.9775, 34.0596], [-118.9540, 34.0479], [-118.9368, 34.0432], [-118.9300, 34.0459], [-118.9209, 34.0443], [-118.9147, 34.0406], [-118.8757, 34.0376], [-118.8526, 34.0337], [-118.8298, 34.0208], [-118.8070, 33.9994], [-118.8041, 34.0010], [-118.8028, 34.0048], [-118.7937, 34.0073], [-118.7879, 34.0197], [-118.7834, 34.0218], [-118.7561, 34.0257], [-118.7484, 34.0319], [-118.7305, 34.0325], [-118.7068, 34.0294], [-118.6932, 34.0319], [-118.6801, 34.0303], [-118.6757, 34.0381], [-118.6666, 34.0389], [-118.6093, 34.0357], [-118.6034, 34.0388], [-118.5907, 34.0391], [-118.5826, 34.0365], [-118.5706, 34.0411], [-118.5573, 34.0379], [-118.5441, 34.0389], [-118.5141, 34.0222], [-118.4827, 33.9990], [-118.4447, 33.9494], [-118.4315, 33.9200], [-118.4110, 33.8812], [-118.4035, 33.8653], [-118.3998, 33.8531], [-118.3997, 33.8512], [-118.4019, 33.8494], [-118.4013, 33.8458], [-118.3999, 33.8435], [-118.3918, 33.8390], [-118.3905, 33.8366], [-118.3906, 33.8186], [-118.3929, 33.8070], [-118.3945, 33.8037], [-118.4052, 33.7996], [-118.4080, 33.7969], [-118.4069, 33.7918], [-118.4188, 33.7859], [-118.4231, 33.7818], [-118.4252, 33.7769], [-118.4280, 33.7742], [-118.4275, 33.7726], [-118.4243, 33.7723], [-118.4226, 33.7713], [-118.4221, 33.7687], [-118.4243, 33.7668], [-118.4226, 33.7660], [-118.4220, 33.7635], [-118.4182, 33.7621], [-118.4181, 33.7595], [-118.4154, 33.7546], [-118.4135, 33.7528], [-118.4143, 33.7512], [-118.4133, 33.7488], [-118.4136, 33.7470], [-118.4115, 33.7430], [-118.4114, 33.7412], [-118.4042, 33.7408], [-118.3994, 33.7362], [-118.3973, 33.7363], [-118.3924, 33.7392], [-118.3826, 33.7422], [-118.3757, 33.7397], [-118.3751, 33.7371], [-118.3717, 33.7384], [-118.3692, 33.7364], [-118.3669, 33.7381], [-118.3627, 33.7375], [-118.3597, 33.7365], [-118.3558, 33.7334], [-118.3514, 33.7274], [-118.3420, 33.7257], [-118.3309, 33.7205], [-118.3238, 33.7184], [-118.3202, 33.7167], [-118.3174, 33.7139], [-118.3125, 33.7144], [-118.3099, 33.7129], [-118.2977, 33.7094], [-118.2961, 33.7083], [-118.2947, 33.7050], [-118.2938, 33.7047], [-118.2886, 33.7054], [-118.2859, 33.7069], [-118.2848, 33.7085], [-118.2828, 33.7088], [-118.2797, 33.7082], [-118.2682, 33.7032], [-118.2650, 33.7036], [-118.2057, 33.7229], [-118.1367, 33.7230], [-118.1830, 33.7637], [-118.1680, 33.7625], [-118.1501, 33.7590], [-118.1344, 33.7531], [-118.1207, 33.7459], [-118.1157, 33.7424], [-118.1015, 33.7362], [-118.1027, 33.7275], [-118.1009, 33.7265], [-118.0999, 33.7262], [-118.0889, 33.7299], [-118.0869, 33.7293], [-118.0548, 33.7025], [-118.0359, 33.6828], [-118.0234, 33.6717], [-118.0010, 33.6548], [-117.9405, 33.6203], [-117.9341, 33.6142], [-117.9292, 33.6072], [-117.9043, 33.6016], [-117.8872, 33.5961], [-117.8737, 33.5931], [-117.8687, 33.5898], [-117.8639, 33.5850], [-117.8571, 33.5823], [-117.8529, 33.5796], [-117.8469, 33.5776], [-117.8406, 33.5741], [-117.8317, 33.5653], [-117.8234, 33.5612], [-117.8199, 33.5578], [-117.8193, 33.5544], [-117.8104, 33.5520], [-117.8043, 33.5470], [-117.7961, 33.5455], [-117.7850, 33.5420], [-117.7821, 33.5394], [-117.7763, 33.5318], [-117.7662, 33.5237], [-117.7604, 33.5151], [-117.7550, 33.5124], [-117.7388, 33.4956], [-117.7377, 33.4902], [-117.7343, 33.4881], [-117.7321, 33.4851], [-117.7270, 33.4838], [-117.7254, 33.4826], [-117.7208, 33.4734], [-117.7155, 33.4656], [-117.7150, 33.4630], [-117.7156, 33.4613], [-117.7142, 33.4601], [-117.7077, 33.4602], [-117.7040, 33.4577], [-117.6917, 33.4550], [-117.6915, 33.4569], [-117.6899, 33.4578], [-117.6893, 33.4616], [-117.6820, 33.4618], [-117.6761, 33.4597], [-117.6667, 33.4537], [-117.6565, 33.4487], [-117.6322, 33.4309], [-117.6221, 33.4216], [-117.6022, 33.3993], [-117.5972, 33.3893], [-117.5943, 33.3858], [-117.5879, 33.3825], [-117.5753, 33.3803], [-117.5725, 33.3790], [-117.5659, 33.3732], [-117.5457, 33.3631], [-117.5101, 33.3370], [-117.4853, 33.3133], [-117.4697, 33.2961], [-117.4416, 33.2631], [-117.4202, 33.2360], [-117.4086, 33.2232], [-117.4039, 33.2163], [-117.4059, 33.2132], [-117.4060, 33.2096], [-117.4050, 33.2081], [-117.4022, 33.2055], [-117.3963, 33.2070], [-117.3948, 33.2058], [-117.3622, 33.1689], [-117.3416, 33.1426], [-117.3371, 33.1325], [-117.3295, 33.1237], [-117.3255, 33.1164], [-117.3132, 33.0885], [-117.3113, 33.0806], [-117.2981, 33.0359], [-117.2860, 33.0239], [-117.2748, 32.9935], [-117.2536, 32.8851], [-117.2599, 32.8541], [-117.2660, 32.8470], [-117.2738, 32.8511], [-117.2836, 32.8377], [-117.2788, 32.8228], [-117.2576, 32.7842], [-117.2539, 32.7635], [-117.2575, 32.7017], [-117.2553, 32.6914], [-117.2453, 32.6746], [-117.2366, 32.6696], [-117.2378, 32.7072], [-117.2242, 32.7186], [-117.2099, 32.7253], [-117.1746, 32.7267], [-117.1773, 32.7150], [-117.1463, 32.6943], [-117.1332, 32.6898], [-117.1190, 32.6706], [-117.1199, 32.6526], [-117.1023, 32.6205], [-117.1034, 32.6068], [-117.1151, 32.6003], [-117.1241, 32.6068], [-117.1313, 32.6310], [-117.1428, 32.6531], [-117.1642, 32.6838], [-117.1681, 32.6988], [-117.1879, 32.7059], [-117.1910, 32.7137], [-117.2058, 32.7134], [-117.2200, 32.7066], [-117.2262, 32.6972], [-117.2240, 32.6847], [-117.1884, 32.6827], [-117.1664, 32.6695], [-117.1498, 32.6463], [-117.1370, 32.6158], [-117.1322, 32.5681], [-117.1242, 32.5241], [-117.1245, 32.5129]];
  const SURF_ISLANDS = [
    [[-118.3588, 32.8278], [-118.3820, 32.8477], [-118.4507, 32.8976], [-118.4667, 32.9148], [-118.4836, 32.9216], [-118.5044, 32.9413], [-118.5160, 32.9582], [-118.5450, 32.9856], [-118.5498, 33.0016], [-118.5602, 33.0063], [-118.5655, 33.0184], [-118.5644, 33.0238], [-118.5772, 33.0325], [-118.5899, 33.0300], [-118.5957, 33.0353], [-118.6072, 33.0309], [-118.6082, 33.0144], [-118.5938, 33.0139], [-118.5799, 32.9878], [-118.5755, 32.9690], [-118.5517, 32.9454], [-118.5482, 32.9372], [-118.5469, 32.9188], [-118.5376, 32.9058], [-118.5312, 32.9034], [-118.5202, 32.8855], [-118.5086, 32.8765], [-118.5068, 32.8652], [-118.4992, 32.8506], [-118.4743, 32.8381], [-118.4499, 32.8188], [-118.4384, 32.8169], [-118.4290, 32.8029], [-118.4250, 32.8024], [-118.4042, 32.8124], [-118.4015, 32.8200], [-118.3842, 32.8244], [-118.3636, 32.8168], [-118.3509, 32.8187], [-118.3588, 32.8278]],
    [[-118.5157, 33.4230], [-118.5039, 33.4232], [-118.4907, 33.4196], [-118.4863, 33.4160], [-118.4871, 33.4083], [-118.4845, 33.4054], [-118.4872, 33.4028], [-118.4749, 33.3824], [-118.4801, 33.3801], [-118.4862, 33.3724], [-118.4844, 33.3684], [-118.4896, 33.3585], [-118.4842, 33.3461], [-118.4636, 33.3235], [-118.4227, 33.3166], [-118.4105, 33.3204], [-118.3748, 33.3195], [-118.3549, 33.3129], [-118.3460, 33.3052], [-118.3260, 33.2986], [-118.3147, 33.3016], [-118.3121, 33.3055], [-118.3043, 33.3090], [-118.3106, 33.3142], [-118.3079, 33.3187], [-118.3043, 33.3193], [-118.3087, 33.3364], [-118.3173, 33.3434], [-118.3263, 33.3446], [-118.3318, 33.3591], [-118.3551, 33.3773], [-118.3634, 33.3883], [-118.3683, 33.3890], [-118.3696, 33.3948], [-118.3669, 33.3989], [-118.3692, 33.4084], [-118.3826, 33.4105], [-118.3891, 33.4175], [-118.3944, 33.4160], [-118.4211, 33.4279], [-118.4448, 33.4286], [-118.4681, 33.4424], [-118.4725, 33.4420], [-118.4769, 33.4474], [-118.4843, 33.4471], [-118.4931, 33.4416], [-118.4988, 33.4427], [-118.4997, 33.4518], [-118.5177, 33.4598], [-118.5359, 33.4773], [-118.5634, 33.4734], [-118.5780, 33.4764], [-118.6039, 33.4766], [-118.6021, 33.4715], [-118.5844, 33.4529], [-118.5741, 33.4466], [-118.5729, 33.4379], [-118.5592, 33.4329], [-118.5430, 33.4329], [-118.5351, 33.4293], [-118.5208, 33.4275], [-118.5157, 33.4230]],
    [[-117.2537, 32.4208], [-117.2432, 32.3887], [-117.2393, 32.3891], [-117.2394, 32.3971], [-117.2450, 32.4146], [-117.2476, 32.4186], [-117.2537, 32.4208]],
    [[-118.2347, 33.7632], [-118.2266, 33.7655], [-118.2239, 33.7561], [-118.2439, 33.7508], [-118.2363, 33.7280], [-118.2501, 33.7236], [-118.2456, 33.7149], [-118.2576, 33.7166], [-118.2613, 33.7250], [-118.2591, 33.7294], [-118.2443, 33.7343], [-118.2490, 33.7494], [-118.2539, 33.7462], [-118.2511, 33.7363], [-118.2686, 33.7289], [-118.2709, 33.7396], [-118.2675, 33.7470], [-118.2550, 33.7581], [-118.2503, 33.7576], [-118.2347, 33.7632]]
  ];

  function coastGeom(lon, lat) {
    let best = 1e12, cross = 0;
    for (let i = 0; i + 1 < COAST.length; i++) {
      const ax = COAST[i][0], ay = COAST[i][1], dx = COAST[i + 1][0] - ax, dy = COAST[i + 1][1] - ay;
      const t = Math.max(0, Math.min(1, ((lon - ax) * dx + (lat - ay) * dy) / (dx * dx + dy * dy)));
      const px = ax + dx * t, py = ay + dy * t;
      const d2 = (lon - px) * (lon - px) + (lat - py) * (lat - py);
      if (d2 < best) { best = d2; cross = dx * (lat - ay) - dy * (lon - ax); }
    }
    return { d: Math.sqrt(best), cross };
  }
  function isWater(lon, lat) { return coastGeom(lon, lat).cross < 0; }
  function coastDist(lon, lat) { return coastGeom(lon, lat).d; }
  let flowGrid = null;
  async function fetchFlow() {
    if (flowGrid) return flowGrid;
    // Our server caches the grid for every visitor (30 min edge cache);
    // two multi-location calls from every phone at every load used to
    // trip Open-Meteo rate limits and leave the map fieldless. Direct
    // calls remain as the fallback if the server is unreachable.
    if (window.SOCAL_API) {
      try {
        const g = await getJSON(window.SOCAL_API + "/api/grid");
        if (g && g.mar && g.wx) { flowGrid = { mar: Array.isArray(g.mar) ? g.mar : [g.mar], wx: Array.isArray(g.wx) ? g.wx : [g.wx] }; renderSwell(); return flowGrid; }
      } catch (e) { }
    }
    const lats = [], lons = [];
    for (let y = 0; y < FLOW_NY; y++) for (let x = 0; x < FLOW_NX; x++) { lats.push((FLOW_BOX.lat0 + y * FLOW_BOX.dLat).toFixed(4)); lons.push((FLOW_BOX.lon0 + x * FLOW_BOX.dLon).toFixed(4)); }
    const qs = `latitude=${lats.join(",")}&longitude=${lons.join(",")}`;
    const [mar, wx] = await Promise.all([
      getJSON(`https://marine-api.open-meteo.com/v1/marine?${qs}&hourly=wave_height,swell_wave_height,swell_wave_period,swell_wave_direction&forecast_days=6&timezone=America%2FLos_Angeles`).catch(() => null),
      getJSON(`https://api.open-meteo.com/v1/forecast?${qs}&hourly=wind_speed_10m,wind_direction_10m&forecast_days=6&timezone=America%2FLos_Angeles&wind_speed_unit=mph`).catch(() => null),
    ]);
    if (!mar || !wx) return null;
    flowGrid = { mar: Array.isArray(mar) ? mar : [mar], wx: Array.isArray(wx) ? wx : [wx] };
    renderSwell();
    return flowGrid;
  }
  function flowAt(lon, lat, idx) {
    const g = flowGrid; if (!g) return null;
    const fx = Math.max(0, Math.min(FLOW_NX - 1.001, (lon - FLOW_BOX.lon0) / FLOW_BOX.dLon));
    const fy = Math.max(0, Math.min(FLOW_NY - 1.001, (lat - FLOW_BOX.lat0) / FLOW_BOX.dLat));
    const x0 = Math.floor(fx), y0 = Math.floor(fy), tx = fx - x0, ty = fy - y0;
    const corner = (dx, dy) => (y0 + dy) * FLOW_NX + (x0 + dx);
    const bil = f => {
      const v00 = f(corner(0, 0)), v10 = f(corner(1, 0)), v01 = f(corner(0, 1)), v11 = f(corner(1, 1));
      if (v00 == null || v10 == null || v01 == null || v11 == null) return null;
      return (v00 * (1 - tx) + v10 * tx) * (1 - ty) + (v01 * (1 - tx) + v11 * tx) * ty;
    };
    const scalar = (src, key, conv) => bil(p => { const r = g[src][p]; const v = r && r.hourly && r.hourly[key] ? r.hourly[key][idx] : null; return v == null ? null : conv(v); });
    const vec = (src, key) => {
      const sx = bil(p => { const r = g[src][p]; const v = r && r.hourly && r.hourly[key] ? r.hourly[key][idx] : null; return v == null ? null : Math.sin((v + 180) * Math.PI / 180); });
      const sy = bil(p => { const r = g[src][p]; const v = r && r.hourly && r.hourly[key] ? r.hourly[key][idx] : null; return v == null ? null : Math.cos((v + 180) * Math.PI / 180); });
      if (sx == null || sy == null) return null;
      const m2 = Math.hypot(sx, sy) || 1;
      return { x: sx / m2, y: sy / m2 };
    };
    const swV = vec("mar", "swell_wave_direction"), wV = vec("wx", "wind_direction_10m");
    if (!swV && !wV) return null;
    return { swH: scalar("mar", "swell_wave_height", v => v * M2FT), totH: scalar("mar", "wave_height", v => v * M2FT), swP: scalar("mar", "swell_wave_period", v => v), swV, wS: scalar("wx", "wind_speed_10m", v => v), wV };
  }
  // Swell and wind are independent layers with independent switches
  // (Layers tab). Defaults inherit the old single Flow setting.
  let flowSwell = true, flowWind = true, pinsOn = true, crestOn = false;
  try {
    const old = localStorage.getItem("socal-flow");
    flowSwell = false; // Swell flow/glow removed (Kevin 2026-12-18): surface mesh carries size; persisted pref ignored
    flowWind = localStorage.getItem("socal-lyr-wind") ? localStorage.getItem("socal-lyr-wind") === "on" : old !== "off";
    pinsOn = localStorage.getItem("socal-lyr-pins") !== "off";
    crestOn = localStorage.getItem("socal-lyr-fronts") === "on";
  } catch (e) { }
  if (crestOn) fetchPartitions(); // parallel with map/tile load
  // Surface state: idle -> loading -> ready | failed (surface section
  // below; internal crest* names kept from the crest-field build it
  // replaced). Declared here because syncLegend reads it. The toggle
  // keeps the old fronts localStorage key and default, so an existing
  // preference carries over to the surface.
  let crestState = "idle";
  // Wind streaks fade over the surface mesh so the mesh reads
  // first (Kevin 2026-12-18): 30% alpha while surface active,
  // full alpha with surface off, lerped in the existing loop.
  const WIND_ALPHA_SURFACE = 0.30;
  let windAlpha = 1, windAlphaTarget = 1, windAlphaLastMs = 0;
  let surfPresetTier = "Med", surfPresetHeightFt = null;
  function syncLegend() {
    const lg = $("#maplegend"); if (!lg) return;
    const rows = { crest: crestOn, wind: flowWind };
    let any = false;
    $$(".lg-row", lg).forEach(r => { const on = !!rows[r.dataset.lg]; r.style.display = on ? "" : "none"; if (on) any = true; });
    const em = $(".lg-row[data-lg='crest'] em", lg);
    if (em) em.textContent = crestState === "failed" ? "unavailable"
      : crestState === "ready" ? ""
      : "loading…";
    lg.hidden = !any;
  }
  function crestActive() { return crestOn && crestState === "ready"; }
  function syncFlow() {
    syncLegend();
    const layerOn = flowSwell || flowWind || crestActive() || spotCam;
    const dataReady = flowGrid || spotCam || crestActive();
    if (layerOn && dataReady) startFlow();
    else if (!flowSwell && !flowWind && !crestOn && !spotCam) stopFlow();
    if (!crestOn) clearCrestCanvas();
  }
  let flowParts = [], flowRAF = null, flowCanvas = null, flowCtx = null;
  let crestCanvas = null, crestCtx = null, crestPainted = false, crestLastKey = "", crestLastDraw = 0;
  let spotCam = null; // pitched spot-view state (see enterSpotView); counts as an active layer for the flow loop
  let washCanvas = null, washFor = -1, washModeFor = "", washFeatherKey = "";
  let washView = null, washViewCtx = null, washPainted = false;
  let washMode = "bands";
  try { washMode = localStorage.getItem("socal-wash") || "bands"; } catch (e) { }
  function spawnPart(kind) {
    // Spawn mostly inside the current viewport (clamped to the flow
    // box): spread over the whole box, the field looked empty at phone
    // zoom. Density where the eye is, like Windy.
    let lon0 = FLOW_BOX.lon0, lon1 = FLOW_BOX.lon1, lat0 = FLOW_BOX.lat0, lat1 = FLOW_BOX.lat1;
    const m = window.__socalMap;
    if (m && Math.random() < 0.78) {
      try {
        const b = m.getBounds();
        lon0 = Math.max(lon0, b.getWest()); lon1 = Math.min(lon1, b.getEast());
        lat0 = Math.max(lat0, b.getSouth()); lat1 = Math.min(lat1, b.getNorth());
      } catch (e) { }
    }
    const max = kind === "wind" ? 90 + Math.random() * 110 : 220 + Math.random() * 220;
    for (let tries = 0; tries < 14; tries++) {
      const lon = lon0 + Math.random() * (lon1 - lon0);
      const lat = lat0 + Math.random() * (lat1 - lat0);
      if (isWater(lon, lat)) return { lon, lat, age: 0, max };
    }
    return { lon: -117.95, lat: 33.42, age: 0, max: 120 };
  }
  function initFlow() {
    const mapEl = document.getElementById("map");
    if (!mapEl || !window.__socalMap || flowCanvas) return;
    washView = document.createElement("canvas");
    washView.id = "wash";
    mapEl.appendChild(washView);
    washViewCtx = washView.getContext("2d");
    // Surface on its own WebGL canvas between wash and flow (same
    // z-index as wash, later in DOM). preserveDrawingBuffer so
    // verification can read the rendered frame back.
    crestCanvas = document.createElement("canvas");
    crestCanvas.id = "surfacefield";
    mapEl.appendChild(crestCanvas);
    crestCtx = crestCanvas.getContext("webgl", { alpha: true, premultipliedAlpha: false, antialias: false, preserveDrawingBuffer: true });
    flowCanvas = document.createElement("canvas");
    flowCanvas.id = "flow";
    mapEl.appendChild(flowCanvas);
    flowCtx = flowCanvas.getContext("2d");
    // trails are screen-space: a pan or zoom would smear them, so a map
    // move hard-clears and the drag rebuilds from the new view
    window.__socalMap.on("moveend", () => { renderSwell(); drawStaticFlow(true); });
    window.__socalMap.on("movestart", () => { if (flowCtx && flowCanvas) flowCtx.clearRect(0, 0, flowCanvas.width, flowCanvas.height); if (washViewCtx && washView) { washViewCtx.clearRect(0, 0, washView.width, washView.height); washPainted = false; } clearCrestCanvas(); });
    const zClass = () => mapEl.classList.toggle("z-low", window.__socalMap.getZoom() < 9);
    window.__socalMap.on("zoomend", zClass); zClass();
    fetchFlow().then(() => syncFlow());
    if (crestOn) ensureCrestField();
  }
  function startFlow() {
    if (flowRAF || (!flowGrid && !spotCam && !crestActive()) || (!flowSwell && !flowWind && !crestActive() && !spotCam)) return;
    if (REDUCED) { // one static frame of the field, no loop
      if (!flowParts.length) {
        const mob = (document.getElementById("map") || {}).clientWidth < 700;
        for (let i = 0, n = mob ? 240 : 320; i < n; i++) flowParts.push({ kind: "swell", ...spawnPart("swell") });
        for (let i = 0, n = mob ? 210 : 280; i < n; i++) flowParts.push({ kind: "wind", ...spawnPart("wind") });
      }
      setTimeout(() => drawStaticFlow(false), 350);
      return;
    }
    if (!flowParts.length) {
      const mob = (document.getElementById("map") || {}).clientWidth < 700;
      flowParts = [];
      for (let i = 0, n = mob ? 240 : 320; i < n; i++) flowParts.push({ kind: "swell", ...spawnPart("swell") });
      for (let i = 0, n = mob ? 210 : 280; i < n; i++) flowParts.push({ kind: "wind", ...spawnPart("wind") });
      flowParts.forEach(p => { p.age = Math.floor(Math.random() * p.max); });
    }
    // About 30 fps (motion audit finding 7): frames closer than 30 ms
    // are skipped, and each drawn frame advances the particles by the
    // time that actually passed (k = elapsed / 16.7 ms, so about 2), so
    // speeds and lifetimes stay what they were at 60 fps. The per-frame
    // trail fade is unchanged, so the field's density does not change.
    // While a sheet is open the loop stops outright, keeping its last
    // frame; closeSheet resumes it.
    let last = 0;
    const step = ts => {
      if (!deskMQ.matches && document.body.classList.contains("sheet-open")) { flowRAF = null; flowPaused = true; return; }
      flowRAF = requestAnimationFrame(step);
      if (last && ts - last < 30) return;
      const k = last ? Math.min(3, (ts - last) / (1000 / 60)) : 1;
      last = ts;
      drawFlow(k);
    };
    flowRAF = requestAnimationFrame(step);
  }
  let flowPaused = false;
  function resumeFlow() { if (!flowPaused) return; flowPaused = false; startFlow(); }
  // Reduce Motion: the field is one static frame, not a loop, so it
  // must be redrawn whenever what it shows changes: a new hour on the
  // lever (syncScrub) or a new view after a pan or zoom (moveend, with
  // the particles respawned into that view). A hard clear first, so the
  // old frame never smears into the new one. The same one-shot frame
  // serves the loop while it is paused under an open sheet: the camera
  // move that opens the sheet clears the canvas on movestart, so its
  // moveend draws one static frame and the loop stays paused (motion 2,
  // item 13). No-op while the loop is running.
  function drawStaticFlow(newView) {
    if (!(REDUCED || flowPaused) || (!flowGrid && !spotCam && !crestActive()) || !flowCtx || !flowCanvas || (!flowSwell && !flowWind && !crestActive() && !spotCam)) return;
    if (newView) {
      flowParts.forEach(p => Object.assign(p, spawnPart(p.kind)));
      // ages spread again so the loop, when it resumes, does not respawn every particle in one wave
      if (!REDUCED) flowParts.forEach(p => { p.age = Math.floor(Math.random() * p.max); });
    }
    flowCtx.clearRect(0, 0, flowCanvas.width, flowCanvas.height);
    try { drawFlow(1, true); } catch (e) { }
  }
  function stopFlow() {
    if (flowRAF) cancelAnimationFrame(flowRAF); flowRAF = null;
    if (flowCtx && flowCanvas) flowCtx.clearRect(0, 0, flowCanvas.width, flowCanvas.height);
    if (washViewCtx && washView) { washViewCtx.clearRect(0, 0, washView.width, washView.height); washPainted = false; }
    clearCrestCanvas();
  }
  function clearCrestCanvas() {
    if (crestCtx && crestCanvas && crestPainted) { crestCtx.clearColor(0, 0, 0, 0); crestCtx.clear(crestCtx.COLOR_BUFFER_BIT); }
    crestPainted = false;
    crestLastKey = "";
    const m = window.__socalMap;
    if (m && m.getLayer && m.getLayer("surface-mesh")) {
      try { m.setLayoutProperty("surface-mesh", "visibility", "none"); } catch (e) { }
    }
  }
  // One color language for size, shared by the lever scale, the map
  // wash, and every streak: pale at 1 ft, full blue at 4, bright at 6,
  // near white at 8+. If the scale says it, the map shows it.
  const SW_STOPS = [[0, [38, 92, 178, 0.30]], [1.5, [33, 116, 214, 0.48]], [3, [28, 148, 226, 0.62]], [4.5, [36, 182, 232, 0.76]], [6.5, [120, 214, 242, 0.88]], [8, [214, 244, 255, 0.96]]];
  // Light theme (audit F-2): the dark ramp's first three bands sit
  // within 1.4 L* of each other over the pale basemap water. The
  // light ramp darkens as size grows, so the order survives in
  // grayscale. Same stops, same alphas, deeper blues.
  const SW_STOPS_LIGHT = [[0, [110, 160, 220, 0.30]], [1.5, [70, 130, 210, 0.48]], [3, [40, 100, 195, 0.62]], [4.5, [20, 70, 170, 0.76]], [6.5, [12, 50, 145, 0.88]], [8, [8, 36, 115, 0.96]]];
  function swellRGBA(h, mul = 1) {
    h = Math.max(0, h || 0);
    const STOPS = document.documentElement.dataset.theme === "light" ? SW_STOPS_LIGHT : SW_STOPS;
    let a = STOPS[0], b = STOPS[STOPS.length - 1];
    if (h < 8) for (let i = 0; i + 1 < STOPS.length; i++) if (h >= STOPS[i][0] && h <= STOPS[i + 1][0]) { a = STOPS[i]; b = STOPS[i + 1]; break; }
    if (h >= 8) { a = b = STOPS[STOPS.length - 1]; }
    const t = b[0] === a[0] ? 0 : (h - a[0]) / (b[0] - a[0]);
    const r = Math.round(a[1][0] + (b[1][0] - a[1][0]) * t), g = Math.round(a[1][1] + (b[1][1] - a[1][1]) * t), bl = Math.round(a[1][2] + (b[1][2] - a[1][2]) * t);
    return `rgba(${r},${g},${bl},${(a[1][3] + (b[1][3] - a[1][3]) * t) * mul})`;
  }
  // The wash lives on its own canvas under the flow canvas. It used
  // to be blitted onto the flow canvas every frame, whose comet-tail
  // fade (destination-out at 0.20) let each frame's wash land on top
  // of 80 percent of the last, compounding a nominal ~0.42 alpha to
  // about 0.78: a solid slab that drowned the coast. On its own
  // canvas it is cleared and repainted at exactly its stated alpha.
  // After painting, it is clipped to the water side of the CDIP
  // coastline at screen resolution: the 120x76 grid still carries
  // the field (that is the model's real resolution), but the edge
  // now follows the shoreline instead of smearing smoothed cells
  // across the beach, the harbor channels and the islands.
  function paintWash(m, W, H, dpr, zFade) {
    if (!washView || !washViewCtx || !washCanvas) return;
    if (washView.width !== Math.round(W * dpr) || washView.height !== Math.round(H * dpr)) {
      washView.width = W * dpr; washView.height = H * dpr;
      washView.style.width = W + "px"; washView.style.height = H + "px";
    }
    const vc = washViewCtx;
    vc.setTransform(dpr, 0, 0, dpr, 0, 0);
    vc.clearRect(0, 0, W, H);
    const tl = m.project([FLOW_BOX.lon0, FLOW_BOX.lat1]), br = m.project([FLOW_BOX.lon1, FLOW_BOX.lat0]);
    vc.globalCompositeOperation = "source-over";
    vc.globalAlpha = (washMode === "smooth" ? 0.5 : washMode === "bands" ? 0.55 : 0.65) * zFade;
    vc.imageSmoothingEnabled = true;
    vc.drawImage(washCanvas, tl.x, tl.y, br.x - tl.x, br.y - tl.y);
    vc.globalAlpha = 1;
    // Water polygon: the coastline, closed through the flow box's
    // south and west edges (the ocean side for this coast).
    const path = new Path2D();
    COAST.forEach((pt, i) => { const p = m.project(pt); if (i === 0) path.moveTo(p.x, p.y); else path.lineTo(p.x, p.y); });
    const last = COAST[COAST.length - 1], first = COAST[0];
    [[last[0], FLOW_BOX.lat0], [FLOW_BOX.lon0, FLOW_BOX.lat0], [FLOW_BOX.lon0, first[1]]].forEach(pt => {
      const p = m.project(pt); path.lineTo(p.x, p.y);
    });
    path.closePath();
    vc.globalCompositeOperation = "destination-in";
    vc.fillStyle = "#fff";
    vc.fill(path);
    vc.globalCompositeOperation = "source-over";
    washPainted = true;
  }
  function drawFlow(k = 1, forceCrest = false) {
    const m = window.__socalMap, c = flowCanvas, ctx = flowCtx;
    if (!m || !c || !ctx) return;
    const mapEl = document.getElementById("map");
    const W = mapEl.clientWidth, H = mapEl.clientHeight, dpr = Math.min(2, window.devicePixelRatio || 1);
    if (c.width !== Math.round(W * dpr) || c.height !== Math.round(H * dpr)) { c.width = W * dpr; c.height = H * dpr; c.style.width = W + "px"; c.style.height = H + "px"; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (spotCam) { // pitched spot view: its own crest field only, hard clear (no comet trails on crests)
      clearCrestCanvas();
      ctx.clearRect(0, 0, W, H);
      drawSpotCrests(m, W, H);
      return;
    }
    // Flat surface rides this same loop on its own canvas
    // (no second repaint loop).
    if (crestActive()) drawCrestField(m, W, H, dpr, forceCrest);
    else if (crestPainted) clearCrestCanvas();
    // Drag: instead of clearing, fade last frame's pixels toward
    // transparent so every streak leaves a short comet tail and the
    // motion itself becomes visible. (destination-out fades alpha
    // without veiling the map under the canvas.)
    ctx.globalCompositeOperation = "destination-out";
    ctx.fillStyle = "rgba(0,0,0,0.20)";
    ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = "source-over";
    ctx.lineCap = "round";
    const idx = selIdx != null ? selIdx : nowIdx();
    // Zoomed out, the field's box reads as a hard-edged slab pasted on
    // the coast. Fade the whole field toward nothing as the zoom drops
    // (full strength at street level, a whisper at the min zoom).
    const zNow = m.getZoom ? m.getZoom() : 9.4;
    const zFade = zNow >= 9 ? 1 : zNow <= 7.4 ? 0.10 : 0.10 + 0.90 * ((zNow - 7.4) / 1.6);
    windAlphaTarget = crestActive() ? WIND_ALPHA_SURFACE : 1;
    const nowMs = performance.now();
    if (REDUCED || forceCrest || !windAlphaLastMs) windAlpha = windAlphaTarget;
    else windAlpha += (windAlphaTarget - windAlpha) * (1 - Math.exp(-Math.min(1000, nowMs - windAlphaLastMs) / 280));
    windAlphaLastMs = nowMs;
    // Wave size on the ocean, four renderers (Layers > Wave size):
    // smooth is the original continuous field (reads as fog, kept for
    // comparison), bands quantizes it into stepped chart bands,
    // contour draws the band edges as lines over a faint fill, and
    // dots is a halftone grid whose dots grow with the height. All are
    // rendered from the same field at the selected hour.
    if (flowSwell && !crestActive() && flowGrid && washMode !== "dots") { // wash suppressed while the surface is active: it carries size itself
      if (!washCanvas) { washCanvas = document.createElement("canvas"); washCanvas.width = 120; washCanvas.height = 76; }
      if (washFor !== idx || washModeFor !== washMode) {
        washFor = idx; washModeFor = washMode;
        const wc = washCanvas.getContext("2d");
        const WW = washCanvas.width, HH = washCanvas.height;
        wc.clearRect(0, 0, WW, HH);
        const level = h => h < 1.5 ? 0 : h < 3 ? 1 : h < 4.5 ? 2 : h < 6.5 ? 3 : 4;
        const bandMid = [0.8, 2.2, 3.7, 5.5, 7.5];
        // The wash's own strength tapers at the big end (the shared
        // ramp is untouched: the lever, pins and streaks keep it).
        // swellRGBA's alpha saturates as size grows, so at 5 ft and
        // up the wash was laying down near-solid color; the taper
        // keeps the top of the scale a tint the map survives under.
        const washMul = (base, h) => base * (h <= 3 ? 1 : h >= 7 ? 0.6 : 1 - 0.4 * ((h - 3) / 4));
        const hg = washMode === "smooth" ? null : new Float32Array(WW * HH).fill(NaN);
        for (let py = 0; py < HH; py++) for (let px = 0; px < WW; px++) {
          const lon = FLOW_BOX.lon0 + ((px + 0.5) / WW) * (FLOW_BOX.lon1 - FLOW_BOX.lon0);
          const lat = FLOW_BOX.lat1 - ((py + 0.5) / HH) * (FLOW_BOX.lat1 - FLOW_BOX.lat0);
          if (!isWater(lon, lat)) continue;
          const f = flowAt(lon, lat, idx);
          if (!f || f.swH == null) continue;
          if (hg) { hg[py * WW + px] = f.swH; wc.fillStyle = swellRGBA(bandMid[level(f.swH)], washMul(washMode === "contour" ? 0.45 : 0.9, f.swH)); }
          else wc.fillStyle = swellRGBA(f.swH, washMul(0.85, f.swH));
          wc.fillRect(px, py, 1, 1);
        }
        if (washMode === "contour" && hg) {
          // Blur the height field first: raw model noise at a band
          // threshold otherwise clusters boundary pixels into a smear.
          const blur = new Float32Array(hg);
          for (let py = 1; py < HH - 1; py++) for (let px = 1; px < WW - 1; px++) {
            let sum = 0, n = 0;
            for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const v = hg[(py + dy) * WW + px + dx]; if (!isNaN(v)) { sum += v; n++; } }
            if (n) blur[py * WW + px] = sum / n;
          }
          hg.set(blur);
          wc.fillStyle = "rgba(216,238,255,0.8)";
          for (let py = 0; py < HH; py++) for (let px = 0; px < WW; px++) {
            const h = hg[py * WW + px];
            if (isNaN(h)) continue;
            const r = px + 1 < WW ? hg[py * WW + px + 1] : NaN, d = py + 1 < HH ? hg[(py + 1) * WW + px] : NaN;
            if ((!isNaN(r) && level(r) !== level(h)) || (!isNaN(d) && level(d) !== level(h))) wc.fillRect(px, py, 1, 1);
          }
        }
      }
      if (washCanvas && washFeatherKey !== idx + "|" + washMode) {
        washFeatherKey = idx + "|" + washMode;
        // Feather the wash canvas edges so the field melts into the map
        // at the box boundary instead of ending on a hard line. Runs
        // once per render (the alpha fade would compound per frame).
        const wc2 = washCanvas.getContext("2d");
        const WW2 = washCanvas.width, HH2 = washCanvas.height;
        const fx = Math.round(WW2 * 0.10), fy = Math.round(HH2 * 0.12);
        wc2.globalCompositeOperation = "destination-out";
        const fadeEdge = (x0, y0, x1, y1, rx, ry, rw, rh) => {
          const g = wc2.createLinearGradient(x0, y0, x1, y1);
          g.addColorStop(0, "rgba(0,0,0,1)"); g.addColorStop(1, "rgba(0,0,0,0)");
          wc2.fillStyle = g; wc2.fillRect(rx, ry, rw, rh);
        };
        fadeEdge(0, 0, fx, 0, 0, 0, fx, HH2);
        fadeEdge(WW2, 0, WW2 - fx, 0, WW2 - fx, 0, fx, HH2);
        fadeEdge(0, 0, 0, fy, 0, 0, WW2, fy);
        fadeEdge(0, HH2, 0, HH2 - fy, 0, HH2 - fy, WW2, fy);
        wc2.globalCompositeOperation = "source-over";
      }
      paintWash(m, W, H, dpr, zFade);
    } else if (washPainted && washViewCtx && washView) {
      washViewCtx.clearRect(0, 0, washView.width, washView.height);
      washPainted = false;
    }
    if (washMode === "dots" && flowSwell && !crestActive() && flowGrid) {
      const step = W < 700 ? 26 : 30;
      for (let y = step / 2; y < H; y += step) for (let x = step / 2; x < W; x += step) {
        const ll = m.unproject([x, y]);
        if (!isWater(ll.lng, ll.lat)) continue;
        const f = flowAt(ll.lng, ll.lat, idx);
        if (!f || f.swH == null) continue;
        ctx.fillStyle = swellRGBA(f.swH, 0.9 * zFade);
        ctx.beginPath(); ctx.arc(x, y, 1.2 + Math.min(4.6, f.swH * 0.85), 0, 6.2832); ctx.fill();
      }
    }
    ctx.globalAlpha = zFade;
    for (const p of flowParts) {
      if (p.kind === "swell" && (!flowSwell || crestOn)) continue;
      if (p.kind === "wind" && !flowWind) continue;
      const f = flowAt(p.lon, p.lat, idx);
      const v = f && (p.kind === "swell" ? f.swV : f.wV);
      if (!v) { Object.assign(p, spawnPart(p.kind)); continue; }
      const cosLat = Math.cos(p.lat * Math.PI / 180) || 1;
      let sp, col, wd, len, under = null, uwd = 0;
      // Two visual languages, deliberately unlike: swell is a solid blue
      // streak (water), wind is a short dashed pale tick (air). Both run
      // at about half the speed of the first cut. Both are drawn over a
      // dark under-stroke: on the bright band fills the bare colors had
      // no contrast and the directionals all but disappeared.
      if (p.kind === "swell") {
        const h = f.swH || 0;
        sp = 0.00029 * (0.45 + Math.min(2.2, h) * 0.5);
        col = swellRGBA(h);
        wd = 2; len = (11 + Math.min(10, h * 2.2)) * (W < 700 ? 0.85 : 1);
        under = "rgba(6,26,54,0.30)"; uwd = wd + 1.7;
        ctx.setLineDash([]);
      } else {
        // Windy-style wind: solid white streaks that STREAM along the
        // field (the dashed ticks we had before neither moved nor read
        // at phone size). Length and travel speed grow with mph; the
        // comet fade tapers them. No heads, no dashes.
        const mph = f.wS || 0;
        sp = 0.00055 * (0.3 + mph * 0.11);
        col = "rgba(255,255,255,0.82)";
        wd = 1.3; len = 12 + Math.min(24, mph * 2.0);
        ctx.setLineDash([]);
      }
      p.lon += v.x * sp * k / cosLat; p.lat += v.y * sp * k; p.age += k;
      const cur = m.project([p.lon, p.lat]);
      const ahead = m.project([p.lon + v.x * 0.012 / cosLat, p.lat + v.y * 0.012]);
      let dx = ahead.x - cur.x, dy = ahead.y - cur.y;
      const dm = Math.hypot(dx, dy) || 1; dx /= dm; dy /= dm;
      const x1 = cur.x - dx * len, y1 = cur.y - dy * len;
      ctx.globalAlpha = zFade * (p.kind === "wind" ? windAlpha : 1);
      if (under) { ctx.strokeStyle = under; ctx.lineWidth = uwd; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(cur.x, cur.y); ctx.stroke(); }
      ctx.strokeStyle = col; ctx.lineWidth = wd;
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(cur.x, cur.y); ctx.stroke();
      if (p.age > p.max || !isWater(p.lon, p.lat) || p.lon < FLOW_BOX.lon0 || p.lon > FLOW_BOX.lon1 || p.lat < FLOW_BOX.lat0 || p.lat > FLOW_BOX.lat1) Object.assign(p, spawnPart(p.kind));
    }
    ctx.globalAlpha = 1;
  }
  // ---------------- surface mesh field
  // Displaced wireframe superposition mesh (Kevin governing spec
  // 2026-12-18; brief research/SURFACE_FIELD_BRIEF.md plus mesh
  // amendment in the build report). Served /api/partitions
  // components only, max 3 per break, base wavelength L = 1.56 Tp^2,
  // phase speed 1.56 Tp, dp coming-from, nearest break blended on
  // the static 100 m grid below (signed coast distance plus four
  // nearest breaks, softmax 400 m, sharpened in shader). Schematic
  // model mesh, height exaggerated x100 (legend states it). Hard
  // clip at the COAST water side, shore fade 180 m, offshore fade
  // 9-12 km, gone below zoom 9.5. Base wavelength never respaced;
  // near-shore shoaling shortening is the stated schematic
  // exception. Motion shoreward at phase speed, labeled 6x; model
  // now, does not follow the lever. No set implication. Wash is
  // suppressed while the surface is active; wind streaks stay
  // user-controlled.
  const CREST_TIMESCALE = 6;
  const CREST_LAT0 = 33.55, CREST_LON0 = -117.85;
  const CREST_KX = Math.cos(CREST_LAT0 * Math.PI / 180) * 111320, CREST_KY = 110540;
  const crestToM = (lon, lat) => [(lon - CREST_LON0) * CREST_KX, (lat - CREST_LAT0) * CREST_KY];
  const crestToLL = (x, y) => [CREST_LON0 + x / CREST_KX, CREST_LAT0 + y / CREST_KY];
  let crestBreaks = null;
  let surfWave = null; // live directional plane-wave params, lerped per frame
  let surfWaveBase = null; // model-now /api/partitions anchor (dp/travel/tp/dir)
  let surfWaveTarget = null; // lever-hour target + source, for debug/verification
  let surfWaveLastMs = 0;
  let crestGrid = null;   // {gx0, gy0, gs, gw, gh, sd, top, w}
  function ensureCrestField() {
    if (crestState === "ready" || crestState === "loading") return;
    if (crestState === "failed") { partPromise = null; partEntries = null; } // retry on re-enable
    crestState = "loading";
    syncLegend();
    fetchPartitions().then(entries => {
      if (!entries || !entries.length) { crestState = "failed"; syncLegend(); return; }
      buildCrestField(entries);
    });
  }
  function buildCrestField(entries) {
    const pins = new Map();
    for (const sp of [...allSpots(), ...SPOT_LIBRARY]) if (!pins.has(normName(sp.name))) pins.set(normName(sp.name), sp);
    const seen = new Set(), breaks = [];
    for (const e of entries) {
      const sp = pins.get(normName(e.name));
      if (!sp || !e.components || !e.components.length) continue;
      const key = sp.lat.toFixed(4) + "|" + sp.lon.toFixed(4);
      if (seen.has(key)) continue; // duplicate names at identical coords merge
      const comps = e.components.filter(c => c && c.hs_m != null && c.tp_s > 0 && c.dp_deg != null);
      if (!comps.length) continue;
      seen.add(key);
      const [x, y] = crestToM(sp.lon, sp.lat);
      const tot = Math.sqrt(comps.reduce((sum, c) => sum + c.hs_m * c.hs_m, 0));
      const prim = comps.reduce((a, c) => c.hs_m > a.hs_m ? c : a, comps[0]);
      // 85/15 superposition (Kevin spec 2026-12-18): dominant
      // coherent train plus one gentle secondary offset 18 degrees.
      // Stored on the break so the JS getWaveElevation mirror and
      // the GLSL waveEval consume identical component inputs.
      const synth = [
        { hs: tot * Math.sqrt(0.85), tp: prim.tp_s, dp: prim.dp_deg },
        { hs: tot * Math.sqrt(0.15), tp: prim.tp_s * 1.25, dp: prim.dp_deg + 18 },
      ].map(c => {
        const L = 1.56 * c.tp * c.tp * 2.4, k = 2 * Math.PI / L;
        const travel = (c.dp + 180) * Math.PI / 180;
        return { ...c, L, kx: k * Math.sin(travel), ky: k * Math.cos(travel),
                 omega: 2 * Math.PI / c.tp / Math.sqrt(2.4), amp: c.hs / 2 };
      });
      breaks.push({ name: e.name, lat: sp.lat, lon: sp.lon, x, y, comps, tot, synth, bbox: null });
    }
    if (!breaks.length) { crestState = "failed"; syncLegend(); return; }
    crestBreaks = breaks;
    // One globally coherent directional plane wave (Kevin spec
    // 2026-12-18): no radial/point-source phase, no per-spot
    // phase centers (those made bullseyes and pinched rings).
    // Active reported swell: energy-weighted circular mean of
    // each break's dominant component dp (coming-from compass
    // degrees), energy-weighted period, median total height.
    // Ground coords x east, y north. Travel direction toward
    // the beach is dp+180; waveDir = (sin theta, cos theta)
    // with theta the travel compass angle. Phase in shader and
    // JS mirror: k*dot(worldPos, waveDir) - omega*uTime, so
    // crests march along +waveDir, offshore to shore.
    {
      let sx = 0, sy = 0, wsum = 0, tpW = 0;
      for (const b of breaks) {
        const prim = b.comps.reduce((a, c) => c.hs_m > a.hs_m ? c : a, b.comps[0]);
        const wgt = prim.hs_m * prim.hs_m, th = prim.dp_deg * Math.PI / 180;
        sx += wgt * Math.sin(th); sy += wgt * Math.cos(th);
        tpW += wgt * prim.tp_s; wsum += wgt;
      }
      const dpDeg = (Math.atan2(sx, sy) * 180 / Math.PI + 360) % 360;
      const travelDeg = (dpDeg + 180) % 360;
      const tt = travelDeg * Math.PI / 180;
      const tp = tpW / wsum;
      const tots = breaks.map(b => b.tot).sort((a, b) => a - b);
      const totM = tots[Math.floor(tots.length / 2)];
      const L = 1.56 * tp * tp * SURFACE_WAVELENGTH_X;
      surfWaveBase = { dpDeg, travelDeg, tp, dir: [Math.sin(tt), Math.cos(tt)] };
      // Preserve the live lerped direction/period across a
      // partitions reload so the surface never snaps; only the
      // anchor and amplitude refresh.
      const prev = surfWave;
      surfWave = {
        dpDeg: prev ? prev.dpDeg : dpDeg,
        travelDeg: prev ? prev.travelDeg : travelDeg,
        tp: prev ? prev.tp : tp, totM,
        L: prev ? prev.L : L,
        dir: prev ? [...prev.dir] : [Math.sin(tt), Math.cos(tt)],
        k: prev ? prev.k : 2 * Math.PI / L,
        omega: prev ? prev.omega : 2 * Math.PI / tp / Math.sqrt(SURFACE_WAVELENGTH_X),
        amp: totM / 2,
      };
    }
    buildCrestGrid();
  }
  // Static grid over the break coast band: exact signed distance to
  // the COAST polyline (positive = water, same cross convention as
  // isWater) plus four nearest breaks with softmax weights. Built in
  // time slices on first enable so the toggle never janks the map;
  // the field appears when the grid lands.
  function buildCrestGrid() {
    // LA-SD signed-distance grid, 100 m cells, built with a
    // two-pass chamfer distance transform + scanline sign fill:
    // O(cells), milliseconds, replacing the per-cell segment
    // search that took tens of seconds in slices and delayed
    // the surface on cold load (measured 2026-12-18).
    const tBuild0 = performance.now();
    const GS = 100;
    const coastM = SURF_COAST.map(p => crestToM(p[0], p[1]));
    const islandsM = SURF_ISLANDS.map(loop => loop.map(p => crestToM(p[0], p[1])));
    let gx0 = 1e18, gx1 = -1e18, gy0 = 1e18, gy1 = -1e18;
    for (const [x, y] of coastM) {
      gx0 = Math.min(gx0, x); gx1 = Math.max(gx1, x);
      gy0 = Math.min(gy0, y); gy1 = Math.max(gy1, y);
    }
    gx0 -= 14000; gy0 -= 14000; gx1 += 14000; gy1 += 14000;
    const gw = Math.round((gx1 - gx0) / GS) + 1, gh = Math.round((gy1 - gy0) / GS) + 1;
    const dist = new Float32Array(gw * gh).fill(1e9);
    const mark = (x, y) => {
      const i = Math.round((x - gx0) / GS), j = Math.round((y - gy0) / GS);
      if (i >= 0 && i < gw && j >= 0 && j < gh) dist[j * gw + i] = 0;
    };
    const rasterSegs = pts => {
      for (let sIdx = 0; sIdx + 1 < pts.length; sIdx++) {
        const [ax, ay] = pts[sIdx], [bx, by] = pts[sIdx + 1];
        const steps = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / (GS / 2)));
        for (let t = 0; t <= steps; t++) mark(ax + (bx - ax) * t / steps, ay + (by - ay) * t / steps);
      }
    };
    rasterSegs(coastM);
    islandsM.forEach(loop => rasterSegs([...loop, loop[0]]));
    // chamfer distance transform, forward + backward
    const D1 = GS, D2 = GS * Math.SQRT2;
    for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) {
      const k = j * gw + i; let d = dist[k];
      if (i > 0) d = Math.min(d, dist[k - 1] + D1);
      if (j > 0) d = Math.min(d, dist[k - gw] + D1);
      if (i > 0 && j > 0) d = Math.min(d, dist[k - gw - 1] + D2);
      if (i + 1 < gw && j > 0) d = Math.min(d, dist[k - gw + 1] + D2);
      dist[k] = d;
    }
    for (let j = gh - 1; j >= 0; j--) for (let i = gw - 1; i >= 0; i--) {
      const k = j * gw + i; let d = dist[k];
      if (i + 1 < gw) d = Math.min(d, dist[k + 1] + D1);
      if (j + 1 < gh) d = Math.min(d, dist[k + gw] + D1);
      if (i + 1 < gw && j + 1 < gh) d = Math.min(d, dist[k + gw + 1] + D2);
      if (i > 0 && j + 1 < gh) d = Math.min(d, dist[k + gw - 1] + D2);
      dist[k] = d;
    }
    // Sign: scanline even-odd fill of coast closed through the
    // west/south grid edges (ocean side), islands as land.
    const water = new Uint8Array(gw * gh);
    const poly = [...coastM,
      [coastM[coastM.length - 1][0], gy0 - GS],
      [gx0 - GS, gy0 - GS],
      [gx0 - GS, coastM[0][1]]];
    const scanFill = (pts, val) => {
      for (let j = 0; j < gh; j++) {
        const y = gy0 + j * GS, xs = [];
        for (let sIdx = 0; sIdx < pts.length; sIdx++) {
          const [ax, ay] = pts[sIdx], [bx, by] = pts[(sIdx + 1) % pts.length];
          if ((ay > y) !== (by > y)) xs.push(ax + (y - ay) / (by - ay) * (bx - ax));
        }
        xs.sort((a, b) => a - b);
        for (let q = 0; q + 1 < xs.length; q += 2) {
          const i0 = Math.max(0, Math.ceil((xs[q] - gx0) / GS));
          const i1 = Math.min(gw - 1, Math.floor((xs[q + 1] - gx0) / GS));
          for (let i = i0; i <= i1; i++) water[j * gw + i] = val;
        }
      }
    };
    scanFill(poly, 1);
    islandsM.forEach(loop => scanFill(loop, 0));
    const sd = new Float32Array(gw * gh);
    for (let k = 0; k < gw * gh; k++)
      sd[k] = Math.min(20000, dist[k]) * (water[k] ? 1 : -1);
    crestGrid = { gx0, gy0, gs: GS, gw, gh, sd,
      top: new Uint8Array(4), w: new Float32Array(4) };
    window.__surfaceGridMs = performance.now() - tBuild0;
    crestState = "ready";
    syncLegend();
    syncFlow();
    drawStaticFlow(true);
  }
  // Tactile 3D grid mesh (Kevin spec 2026-12-18, reference: the
  // superposition lab tray): a custom MapLibre layer so displaced
  // vertices sync to the live camera matrix at any pitch or
  // bearing. Vertex z is directional superposition of the served
  // /api/partitions components (primary swell plus secondary/wind
  // chop; chosen over adding Open-Meteo/NDBC client calls because
  // partitions are already served and verified). Analytical wave
  // normals in the vertex shader, directional key light plus soft
  // ambient in the fragment shader: front slopes catch bright
  // cyan-white, back slopes drop into deep blue. Smooth opaque
  // teal-cyan surface (troughs #072540, crests #0d6efd to #38bdf8)
  // with fine dark navy grid etching drawn in the fragment shader
  // via fwidth, razor-sharp at every zoom and pitch. Wavelength is
  // scaled x2.4 at Kevin's direction so 4-6 broad rolling swells
  // cross the default frame instead of dozens of tight stripes;
  // the legend states swell scale x2.4. Bathymetric shoaling near
  // the shoreline mask, driven by signed coast distance:
  // wavelength shortens, crests steepen, travel bends toward the
  // beach. Height exaggerated x60, stated in the legend, so a
  // 3-5 ft swell is dimensional at pitch 60 without reaching the
  // UI cards. Grid density adapts to zoom (capped vertex count);
  // Kevin's phone frame rate is the gate.
  const SURFACE_HEIGHT_X = 60;
  const SURFACE_WAVELENGTH_X = 2.4;
  // Curated Sm/Med/Lrg visual presets (Kevin spec 2026-12-18).
  // Tier buckets the displayed map-center total height at the
  // lever hour (flowAt totH, the same number the lever scale
  // shows). Direction/period follow the lever too
  // (updateSurfaceWave below). Parameters lerp smoothly
  // between anchors and toward the target each frame, so
  // scrubbing never pops.
  const SURF_PRESETS = {
    small:  { heightScale: 0.25, waveScale: 0.80, steep: 0.06, spec: 0.40, fres: 0.18,
              trough: [0.012, 0.078, 0.157], mid: [0.039, 0.373, 0.490], crest: [0.165, 0.655, 0.788] },
    medium: { heightScale: 0.65, waveScale: 1.00, steep: 0.18, spec: 0.85, fres: 0.30,
              trough: [0.012, 0.078, 0.157], mid: [0.043, 0.408, 0.541], crest: [0.220, 0.741, 0.973] },
    large:  { heightScale: 1.25, waveScale: 1.25, steep: 0.30, spec: 1.15, fres: 0.38,
              trough: [0.012, 0.078, 0.157], mid: [0.039, 0.333, 0.471], crest: [0.220, 0.741, 0.973] },
  };
  const clonePreset = p => ({ ...p, trough: [...p.trough], mid: [...p.mid], crest: [...p.crest] });
  // Mesh color tied to the size guide (Kevin choice 2026-12-18):
  // mid is the SW_STOPS guide color at the displayed height
  // (swellRGB, same RGB swellRGBA paints on the lever scale),
  // trough is that color scaled to 0.18, crest is that color
  // mixed 0.28 toward the white-cyan glint #e0f7ff. Within-wave
  // elevation shading then varies luminance around the guide
  // hue, so color and size say the same thing: small day deep
  // guide blue, medium mid cyan-blue, large pale cyan.
  // Batch D item 16 (Kevin 2026-12-18): the guide stops are the
  // user-facing truth and do not change, but at large heights
  // they wash the mesh pale (7 ft guide rgb 151,224,246, relative
  // luminance Y 0.665, before specular/fresnel add more). So the
  // MESH base only is capped at Y <= 0.40: the guide RGB is
  // scaled uniformly (hue ratios preserved, guide-true hue)
  // until its linearized relative luminance hits the cap.
  // Below the cap the mesh base is exactly the guide color
  // (2 ft Y 0.205, 3.5 ft Y 0.307, both untouched); at 7 ft the
  // scale is 0.797 and the mesh base is rgb 120,178,196. The
  // light-theme guide ramp is deep blue (Y well under the cap),
  // so the cap never engages there. Preset lifts unchanged.
  const MESH_BASE_Y_CAP = 0.40;
  function relLuminance(rgb) {
    const lin = v => v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    return 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2]);
  }
  function meshBaseRGB(ft) {
    const guide = swellRGB(ft);
    if (relLuminance(guide) <= MESH_BASE_Y_CAP) return guide;
    let lo = 0, hi = 1;
    for (let i = 0; i < 24; i++) {
      const s = (lo + hi) / 2;
      if (relLuminance(guide.map(v => v * s)) > MESH_BASE_Y_CAP) hi = s; else lo = s;
    }
    const s = (lo + hi) / 2;
    return guide.map(v => v * s);
  }
  function guideMeshColors(ft) {
    const base = meshBaseRGB(ft);
    const glint = [0.878, 0.969, 1.0];
    return {
      trough: base.map(v => v * 0.18),
      mid: [...base],
      crest: base.map((v, i) => v + (glint[i] - v) * 0.28),
    };
  }
  let surfPresetCurrent = clonePreset(SURF_PRESETS.medium);
  let surfPresetTarget = clonePreset(SURF_PRESETS.medium);
  let surfPresetOverrideFt = null; // verification hook only, never set by UI
  let surfPresetLastMs = 0, surfTime = 0, surfFadeValues = null;
  function surfPresetParamsForHeight(ft) {
    const mixP = (a, b, t) => {
      const o = {};
      for (const k of ["heightScale", "waveScale", "steep", "spec", "fres"]) o[k] = a[k] + (b[k] - a[k]) * t;
      for (const k of ["trough", "mid", "crest"]) o[k] = a[k].map((v, i) => v + (b[k][i] - v) * t);
      return o;
    };
    let o;
    if (ft <= 2) o = clonePreset(SURF_PRESETS.small);
    else if (ft < 4.25) o = mixP(SURF_PRESETS.small, SURF_PRESETS.medium, (ft - 2) / 2.25);
    else if (ft < 6.5) o = mixP(SURF_PRESETS.medium, SURF_PRESETS.large, (ft - 4.25) / 2.25);
    else o = clonePreset(SURF_PRESETS.large);
    // Guide color overrides preset palette; existing per-frame
    // lerp of trough/mid/crest smooths it while scrubbing.
    Object.assign(o, guideMeshColors(ft));
    return o;
  }
  function surfDisplayedHeightFt() {
    if (surfPresetOverrideFt != null) return surfPresetOverrideFt;
    const m = window.__socalMap;
    if (m && flowGrid) {
      const c = m.getCenter(), idx = selIdx == null ? nowIdx() : selIdx;
      for (const [dx, dy] of [[0, 0], [-0.15, -0.15], [-0.35, -0.15], [-0.15, -0.35], [-0.35, -0.35], [-0.55, -0.2]]) {
        const f = flowAt(c.lng + dx, c.lat + dy, idx);
        const v = f ? (f.totH != null ? f.totH : f.swH) : null;
        if (v != null) return v;
      }
    }
    if (crestBreaks && crestBreaks.length) {
      const tots = crestBreaks.map(b => b.tot * M2FT).sort((a, b) => a - b);
      return tots[Math.floor(tots.length / 2)];
    }
    return null;
  }
  function updateSurfacePreset(nowMs, snap) {
    const ft = surfDisplayedHeightFt();
    if (ft != null) {
      surfPresetHeightFt = ft;
      const tier = ft < 3 ? "Sm" : ft <= 5.5 ? "Med" : "Lrg";
      if (tier !== surfPresetTier) { surfPresetTier = tier; syncLegend(); }
      surfPresetTarget = surfPresetParamsForHeight(ft);
    }
    const dt = surfPresetLastMs ? Math.min(250, nowMs - surfPresetLastMs) : 16;
    surfPresetLastMs = nowMs;
    const a = (snap || REDUCED) ? 1 : 1 - Math.exp(-dt / 280);
    for (const k of ["heightScale", "waveScale", "steep", "spec", "fres"])
      surfPresetCurrent[k] += (surfPresetTarget[k] - surfPresetCurrent[k]) * a;
    for (const k of ["trough", "mid", "crest"])
      for (let i = 0; i < 3; i++) surfPresetCurrent[k][i] += (surfPresetTarget[k][i] - surfPresetCurrent[k][i]) * a;
  }
  // Direction + period follow the timeline lever (Kevin
  // 2026-12-18: if the swell direction changes, the waves
  // should too). Source precedence: map-center flowAt swell
  // direction/period at the lever hour, anchored to the
  // model-now /api/partitions direction/period; partitions
  // anchor alone when flow direction is missing.
  // Why anchored delta, not raw flow direction: flowAt is the
  // offshore Open-Meteo swell (coming-from about 277 deg on
  // 2026-12-18, a W swell before refraction), while the MOP
  // partitions dp is the nearshore refracted direction
  // (about 233 deg, marching into the beach). Raw flow
  // direction at Now would rotate the surface about 44 deg
  // alongshore, contradicting the nearshore model the rest
  // of the sheet shows. So the forecast direction CHANGE
  // from its own Now value rotates the partitions anchor,
  // and the forecast period RATIO scales the anchor period
  // (clamped 4-22 s). At Now the surface is exactly the
  // partitions direction; scrubbing rotates/stretches it by
  // however much the forecast swell veers/slows.
  function updateSurfaceWave(nowMs) {
    if (!surfWave || !surfWaveBase) return;
    const base = surfWaveBase;
    let targetTravel = base.travelDeg, targetTp = base.tp;
    let source = "partitions", deltaDeg = 0, flowDpDeg = null, flowTp = null;
    const idx = selIdx == null ? nowIdx() : selIdx;
    const m = window.__socalMap;
    if (m && flowGrid && selIdx != null) {
      const c = m.getCenter(), nIdx = nowIdx();
      for (const [dx, dy] of [[0, 0], [-0.15, -0.15], [-0.35, -0.15], [-0.15, -0.35], [-0.35, -0.35], [-0.55, -0.2]]) {
        const fIdx = flowAt(c.lng + dx, c.lat + dy, idx);
        const fNow = flowAt(c.lng + dx, c.lat + dy, nIdx);
        if (!fIdx || !fIdx.swV || !fNow || !fNow.swV) continue;
        const travelIdx = Math.atan2(fIdx.swV.x, fIdx.swV.y) * 180 / Math.PI;
        const travelNow = Math.atan2(fNow.swV.x, fNow.swV.y) * 180 / Math.PI;
        deltaDeg = ((travelIdx - travelNow + 540) % 360) - 180; // shortest arc
        targetTravel = base.travelDeg + deltaDeg;
        flowDpDeg = (travelIdx + 180 + 360) % 360;
        flowTp = fIdx.swP;
        if (fIdx.swP > 0 && fNow.swP > 0)
          targetTp = Math.max(4, Math.min(22, base.tp * fIdx.swP / fNow.swP));
        source = "flow-delta";
        break;
      }
      if (source === "partitions") source = "partitions-fallback";
    } else if (selIdx != null) source = "partitions-fallback";
    surfWaveTarget = { idx, source, travelDeg: (targetTravel + 360) % 360,
      dpDeg: (targetTravel + 180 + 360) % 360, tp: targetTp,
      deltaDeg, flowDpDeg, flowTp,
      baseDpDeg: base.dpDeg, baseTp: base.tp };
    // Circular lerp: vector blend + renormalize follows the
    // shortest arc; same 280 ms time constant as presets.
    const dt = surfWaveLastMs ? Math.min(250, nowMs - surfWaveLastMs) : 16;
    surfWaveLastMs = nowMs;
    const a = REDUCED ? 1 : 1 - Math.exp(-dt / 280);
    const tt = targetTravel * Math.PI / 180;
    let dx = surfWave.dir[0] + (Math.sin(tt) - surfWave.dir[0]) * a;
    let dy = surfWave.dir[1] + (Math.cos(tt) - surfWave.dir[1]) * a;
    const dl = Math.hypot(dx, dy) || 1;
    surfWave.dir = [dx / dl, dy / dl];
    surfWave.tp += (targetTp - surfWave.tp) * a;
    surfWave.travelDeg = (Math.atan2(surfWave.dir[0], surfWave.dir[1]) * 180 / Math.PI + 360) % 360;
    surfWave.dpDeg = (surfWave.travelDeg + 180) % 360;
    surfWave.L = 1.56 * surfWave.tp * surfWave.tp * SURFACE_WAVELENGTH_X;
    surfWave.k = 2 * Math.PI / surfWave.L;
    surfWave.omega = 2 * Math.PI / surfWave.tp / Math.sqrt(SURFACE_WAVELENGTH_X);
  }
  let surfMesh = null; // {prog,U,tex...,fade,NB,NC,gridKey,posBuf,lineBuf,triBuf,count,lineCount,triCount}
  let surfZoomFade = 0;
  let surfOffshore = 9000;
  let surfZoomWaveScale = 1; // wavelength widening at regional zoom vs aliasing // offshore fade start, widens at regional zoom
  function swellRGB(hFt) {
    hFt = Math.max(0, hFt || 0);
    const STOPS = document.documentElement.dataset.theme === "light" ? SW_STOPS_LIGHT : SW_STOPS;
    let a = STOPS[0], b = STOPS[STOPS.length - 1];
    if (hFt < 8) for (let i = 0; i + 1 < STOPS.length; i++) if (hFt >= STOPS[i][0] && hFt <= STOPS[i + 1][0]) { a = STOPS[i]; b = STOPS[i + 1]; break; }
    if (hFt >= 8) a = b = STOPS[STOPS.length - 1];
    // Linear interpolation, identical RGB to swellRGBA(hFt) so
    // mesh mid color equals the lever guide color at that height.
    const t = b[0] === a[0] ? 0 : (hFt - a[0]) / (b[0] - a[0]);
    return [0, 1, 2].map(i => (a[1][i] + (b[1][i] - a[1][i]) * t) / 255);
  }
  const SURF_COMMON = `
uniform sampler2D uGridA;
uniform vec2 uGridMin; uniform vec2 uGridSize; uniform float uGridCell;
uniform float uTime; uniform float uZoomFade;
uniform vec4 uPreset; // heightScale, waveScale, steep, spec
uniform vec3 uTrough; uniform vec3 uMid; uniform vec3 uCrestC; uniform float uFres;
uniform float uOffshore;
uniform vec2 uWaveDir;   // travel unit vector, x east y north
uniform vec4 uWave;      // k, omega, amp, secondary k ratio
float sampleSd(vec2 r){
  vec2 tc=(r-uGridMin)/uGridCell;
  vec2 base=floor(tc);
  vec2 f=tc-base;
  vec2 size=uGridSize/uGridCell+1.0;
  vec2 uv00=(base+0.5)/size;
  vec2 duv=vec2(1.0/size.x,0.0);
  vec2 dvv=vec2(0.0,1.0/size.y);
  float a=texture(uGridA,uv00).x;
  float b=texture(uGridA,uv00+duv).x;
  float c=texture(uGridA,uv00+dvv).x;
  float d=texture(uGridA,uv00+duv+dvv).x;
  return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);
}
float troch(float ph, float steep){
  return (cos(ph)+steep*cos(2.0*ph))/(1.0+steep);
}
float dtroch(float ph, float steep){
  return (-sin(ph)-2.0*steep*sin(2.0*ph))/(1.0+steep);
}
// True directional traveling plane waves (Kevin spec
// 2026-12-18): one globally coherent phase,
// ph = k*dot(worldPos, waveDir) - omega*uTime, primary 85%
// energy plus gentle secondary 15% offset 18 degrees. No
// radial math, no per-spot phase centers, no bullseyes.
// Shore attenuation smoothstep(0,120,distFromShore) meters.
// Exact analytical gradient for per-pixel normals.
uniform vec2 uMeshCenter; uniform float uMeshHalf;
void waveEval(vec2 r, out float h, out vec2 gradH, out float hn,
              out float alpha, out float contrast, out vec2 gerst,
              out float phase, out float sdOut){
  h=0.0; gradH=vec2(0.0); hn=0.0; alpha=0.0; contrast=1.0;
  gerst=vec2(0.0); phase=0.0; sdOut=-999.0;
  vec2 guv=(r-uGridMin)/uGridSize;
  if(guv.x<0.0||guv.x>1.0||guv.y<0.0||guv.y>1.0) return;
  float sd=sampleSd(r); sdOut=sd;
  if(sd<=-20.0) return;
  float shoreAtten=smoothstep(0.0,120.0,max(sd,0.0));
  float amp=uWave.z*shoreAtten*uPreset.x;
  float k=uWave.x/uPreset.y;
  float om=uWave.y/sqrt(uPreset.y);
  // primary
  float ph=k*dot(r,uWaveDir)-om*uTime;
  phase=ph;
  float a1=amp*sqrt(0.85);
  h+=a1*troch(ph,uPreset.z);
  gradH+=a1*k*uWaveDir*dtroch(ph,uPreset.z);
  gerst+=a1*uWaveDir*dtroch(ph,uPreset.z)*0.2;
  // secondary, offset 18 degrees, longer period
  float ca=cos(0.31415926), sa=sin(0.31415926);
  vec2 dir2=vec2(uWaveDir.x*ca-uWaveDir.y*sa,
                 uWaveDir.x*sa+uWaveDir.y*ca);
  float k2=k*uWave.w;
  float ph2=k2*dot(r,dir2)-om*0.8*uTime;
  float a2=amp*sqrt(0.15);
  h+=a2*troch(ph2,uPreset.z);
  gradH+=a2*k2*dir2*dtroch(ph2,uPreset.z);
  gerst+=a2*dir2*dtroch(ph2,uPreset.z)*0.2;
  hn=clamp(h/(0.35*max(uPreset.x,0.25)),-1.0,1.0);
  float shore=smoothstep(0.0,60.0,sd);
  float offshore=sd>uOffshore?max(0.0,1.0-(sd-uOffshore)/6000.0):1.0;
  float edgeFade=smoothstep(0.0,0.03,guv.x)*smoothstep(1.0,0.97,guv.x)
               *smoothstep(0.0,0.03,guv.y)*smoothstep(1.0,0.97,guv.y);
  // Geometry-edge dissolve: alpha reaches zero well inside the
  // mesh extent so no straight rectangular boundary can appear
  // in frame at any pitch (Kevin screenshot 2026-12-18).
  float meshEdge=1.0-smoothstep(0.68,0.98,length(r-uMeshCenter)/max(uMeshHalf,1.0));
  alpha=shore*offshore*uZoomFade*edgeFade*meshEdge;
}
`;
  const SURF_VS = `#version 300 es
precision highp float;
in vec2 aGround;
uniform mat4 uMatrix;
out vec2 vGround;
${SURF_COMMON}
void main(){
  vec2 r=aGround;
  vGround=r;
  float h, hn, alpha, contrast, phase, sdOut; vec2 gradH, gerst;
  waveEval(r,h,gradH,hn,alpha,contrast,gerst,phase,sdOut);
  if(alpha<=0.0){ gl_Position=vec4(2.0,2.0,2.0,1.0); return; }
  vec2 rDisp=r+gerst*float(HEIGHT_X_PLACEHOLDER)*0.35;
  float lng=LON0_PLACEHOLDER+rDisp.x/KX_PLACEHOLDER;
  float lat=LAT0_PLACEHOLDER+rDisp.y/KY_PLACEHOLDER;
  float mx=(lng+180.0)/360.0;
  float latR=radians(clamp(lat,-85.0,85.0));
  float my=(1.0-log(tan(latR)+1.0/cos(latR))/3.14159265359)/2.0;
  float meterMerc=1.0/(40075016.686*cos(radians(LAT0_PLACEHOLDER)));
  float mz=h*float(HEIGHT_X_PLACEHOLDER)*meterMerc;
  gl_Position=uMatrix*vec4(mx,my,mz,1.0);
}`;
  const SURF_FS = `#version 300 es
precision highp float;
in vec2 vGround;
uniform vec3 uViewDir;
out vec4 fragColor;
${SURF_COMMON}
// Fine dark grid etching: 30 m cells (double the prior
// frequency), 1px lines, fwidth anti-aliased, fading where a
// cell drops under a pixel instead of moire.
float gridLine(vec2 p){
  vec2 q=p/30.0;
  vec2 w=fwidth(q)+1e-6;
  vec2 a=abs(fract(q-0.5)-0.5)/w;
  float line=1.0-min(min(a.x,a.y),1.0);
  float fade=clamp(1.2-max(w.x,w.y),0.0,1.0);
  return line*fade;
}
void main(){
  float h, hn, alpha, contrast, phase, sdOut; vec2 gradH, gerst;
  waveEval(vGround,h,gradH,hn,alpha,contrast,gerst,phase,sdOut);
  if(alpha<0.004) discard;
  // Per-pixel analytical normal of the exaggerated surface.
  vec3 N=normalize(vec3(-gradH*float(HEIGHT_X_PLACEHOLDER),1.0));
  vec3 V=normalize(uViewDir);
  vec3 L=normalize(vec3(0.45,0.55,0.70));
  float dif=clamp((dot(N,L)+0.35)/1.35,0.0,1.0);
  // Blinn-Phong specular glint plus Fresnel rim, liquid glass.
  vec3 Hv=normalize(L+V);
  float spec=pow(clamp(dot(N,Hv),0.0,1.0),150.0);
  float fres=pow(1.0-clamp(dot(N,V),0.0,1.0),3.0);
  vec3 glint=vec3(0.878,0.969,1.0);      // #e0f7ff
  vec3 base=mix(uTrough,uMid,smoothstep(-1.0,0.2,hn));
  base=mix(base,uCrestC,smoothstep(0.2,1.0,hn));
  vec3 col=base*(0.45+0.75*dif)*(0.55+0.45*contrast);
  col+=spec*glint*uPreset.w*1.35*smoothstep(0.1,0.95,hn);
  col+=fres*uCrestC*uFres;
  // Direction obvious: shoreward front face (slope descending
  // along +waveDir) brighter than back slope, plus subtle
  // animated crest shimmer traveling along the ridge.
  float gm=length(gradH);
  float front=gm>0.00001?clamp(-dot(gradH/gm,uWaveDir),0.0,1.0):0.0;
  float slopeAmt=clamp(gm*float(HEIGHT_X_PLACEHOLDER)*1.6,0.0,1.0);
  col+=front*slopeAmt*vec3(0.10,0.22,0.26)*smoothstep(-0.6,0.6,hn);
  vec2 perp=vec2(-uWaveDir.y,uWaveDir.x);
  float shimmer=0.5+0.5*sin(dot(vGround,perp)*0.045-uTime*1.7);
  col+=shimmer*0.10*glint*smoothstep(0.45,0.95,hn)*uPreset.w;
  // Deep translucent navy grid, about 50% opacity, under glint.
  col=mix(col,vec3(0.008,0.063,0.145),gridLine(vGround)*0.5*smoothstep(0.0,35.0,sdOut));
  float ign=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(0.06711056,0.00583715))));
  col+=(ign-0.5)*(1.5/255.0);
  fragColor=vec4(col,alpha);
}`;
  function buildSurfMesh(gl) {
    if (!crestGrid || !crestBreaks) return null;
    const NB = crestBreaks.length, NC = 3, g = crestGrid;
    const fill = src => src.replace(/NB_PLACEHOLDER/g, String(NB))
      .replace(/HEIGHT_X_PLACEHOLDER/g, String(SURFACE_HEIGHT_X))
      .replace(/LON0_PLACEHOLDER/g, String(CREST_LON0))
      .replace(/LAT0_PLACEHOLDER/g, String(CREST_LAT0))
      .replace(/KX_PLACEHOLDER/g, CREST_KX.toFixed(2))
      .replace(/KY_PLACEHOLDER/g, CREST_KY.toFixed(2));
    const vsSrc = fill(SURF_VS), fsSrc = fill(SURF_FS);
    const shader = (type, src) => {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, src); gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
        console.warn("surface mesh shader:", gl.getShaderInfoLog(sh));
        return null;
      }
      return sh;
    };
    const vs = shader(gl.VERTEX_SHADER, vsSrc), fs = shader(gl.FRAGMENT_SHADER, fsSrc);
    if (!vs || !fs) return null;
    const prog = gl.createProgram();
    gl.attachShader(prog, vs); gl.attachShader(prog, fs); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return null;
    gl.getExtension("OES_texture_float");
    const floatLinear = gl.getExtension("OES_texture_float_linear");
    // MapLibre v5 renders in WebGL2: float textures need RGBA32F
    // internal format, and linear filtering needs the extension
    // (nearest fallback keeps it working where absent).
    const isGL2 = typeof WebGL2RenderingContext !== "undefined" && gl instanceof WebGL2RenderingContext;
    const internalFormat = isGL2 ? gl.R32F : gl.RGBA;
    const tex = (w, h, data, filter) => {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      const f = filter === gl.LINEAR && !floatLinear ? gl.NEAREST : filter;
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, f);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, f);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texImage2D(gl.TEXTURE_2D, 0, internalFormat, w, h, 0, isGL2 ? gl.RED : gl.RGBA, gl.FLOAT, data);
      return t;
    };
    // Single-channel signed-distance texture only. The prior
    // build uploaded four extra full-grid/component textures
    // that no shader sampled (tens of MB and cold-load time).
    const texA = new Float32Array(g.gw * g.gh);
    texA.set(g.sd);
    const fade = new Float32Array(NB * NC * 4);
    crestBreaks.forEach((br, bi) => {
      br.synth.forEach((c, ci) => {
        const o = (bi * NC + ci) * 4;
        fade[o + 1] = c.hs; fade[o + 2] = c.L;
      });
    });
    const U = n => gl.getUniformLocation(prog, n);
    return {
      prog, U, fade, NB, NC, gridKey: "", internalFormat,
      aGround: gl.getAttribLocation(prog, "aGround"),
      gridA: tex(g.gw, g.gh, texA, gl.LINEAR),
      posBuf: gl.createBuffer(), lineBuf: gl.createBuffer(), triBuf: gl.createBuffer(),
      lineCount: 0, triCount: 0, cx: 0, cy: 0, half: 0, spacing: 0,
    };
  }
  // Adaptive grid geometry over the visible water: rebuilt only
  // when the view center leaves the covered extent or the zoom
  // spacing bucket changes. Spacing about 6 CSS px of ground,
  // clamped 14-80 m, side capped 230 vertices (Uint16 indices).
  function ensureSurfGeometry(gl, m, W, H) {
    const ctr = m.getCenter();
    const [cx, cy] = crestToM(ctr.lng, ctr.lat);
    const pA = m.project([ctr.lng, ctr.lat]), pB = m.project([ctr.lng + 0.01, ctr.lat]);
    const mpp = (0.01 * CREST_KX) / Math.max(1, Math.hypot(pB.x - pA.x, pB.y - pA.y));
    const spacing = Math.max(16, mpp * 8);
    const pitchRad = (m.getPitch ? m.getPitch() : 0) * Math.PI / 180;
    const half = Math.max(2600, Math.min(300000, Math.max(W, H) * mpp * (0.85 + 1.9 * Math.tan(Math.min(pitchRad, 1.15)))));
    const sm = surfMesh;
    const moved = Math.hypot(cx - sm.cx, cy - sm.cy) > sm.half * 0.35;
    const ratio = sm.spacing ? spacing / sm.spacing : 0;
    if (sm.lineCount && !moved && ratio > 0.7 && ratio < 1.45 && Math.abs(half - sm.half) < sm.half * 0.5) return mpp;
    const n = Math.min(320, Math.max(40, Math.round(half * 2 / spacing) + 1));
    const step = half * 2 / (n - 1);
    const pos = new Float32Array(n * n * 2);
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const o = (j * n + i) * 2;
      pos[o] = cx - half + i * step;
      pos[o + 1] = cy - half + j * step;
    }
    const lines = [], tris = [];
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const a = j * n + i;
      if (i + 1 < n) lines.push(a, a + 1);
      if (j + 1 < n) lines.push(a, a + n);
      if (i + 1 < n && j + 1 < n) tris.push(a, a + 1, a + n, a + 1, a + n + 1, a + n);
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, sm.posBuf);
    gl.bufferData(gl.ARRAY_BUFFER, pos, gl.DYNAMIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, sm.lineBuf);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(lines), gl.DYNAMIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, sm.triBuf);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(tris), gl.DYNAMIC_DRAW);
    sm.lineCount = lines.length; sm.triCount = tris.length;
    sm.cx = cx; sm.cy = cy; sm.half = half; sm.spacing = step;
    return mpp;
  }

  // JS mirror of the GLSL waveEval, shared by the floating buoys
  // (Kevin spec 2026-12-18): same grid sampling, blend weights,
  // components, preset parameters, fade values, shoaling and
  // shoreline attenuation, so a buoy bobs and tilts on the exact
  // surface the shader displaces. getWaveElevation returns the
  // exaggerated scene elevation in meters plus gradient/normal.
  function sampleGridAJS(x, y) {
    const g = crestGrid;
    const tcx = (x - g.gx0) / g.gs, tcy = (y - g.gy0) / g.gs;
    const bx = Math.floor(tcx), by = Math.floor(tcy);
    const fx = tcx - bx, fy = tcy - by;
    const at = (i, j) => {
      i = Math.max(0, Math.min(g.gw - 1, i)); j = Math.max(0, Math.min(g.gh - 1, j));
      const k = j * g.gw + i;
      return [g.sd[k], 0, 0, 0];
    };
    const a = at(bx, by), b = at(bx + 1, by), c = at(bx, by + 1), d = at(bx + 1, by + 1);
    return [0, 1, 2, 3].map(i => (a[i] * (1 - fx) + b[i] * fx) * (1 - fy)
                                 + (c[i] * (1 - fx) + d[i] * fx) * fy);
  }
  function waveEvalJS(x, y, time) {
    // Exact mirror of GLSL waveEval: global directional plane
    // waves, primary 85% + secondary 15% offset 18 degrees,
    // shore attenuation smoothstep(0,120,sd).
    const out = { h: 0, gradH: [0, 0], hn: 0, alpha: 0, contrast: 1, gerst: [0, 0], sd: null, phase: 0 };
    if (!crestGrid || !surfWave) return out;
    const g = crestGrid, P = surfPresetCurrent, W = surfWave;
    const guvx = (x - g.gx0) / ((g.gw - 1) * g.gs), guvy = (y - g.gy0) / ((g.gh - 1) * g.gs);
    if (guvx < 0 || guvx > 1 || guvy < 0 || guvy > 1) return out;
    const sd = sampleGridAJS(x, y)[0];
    out.sd = sd;
    if (sd <= -20) return out;
    const smoothstep = (a, b, v) => { const t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
    const shoreAtten = smoothstep(0, 120, Math.max(sd, 0));
    const amp = W.amp * shoreAtten * P.heightScale;
    const ws = P.waveScale * surfZoomWaveScale;
    const k = W.k / ws, om = W.omega / Math.sqrt(ws);
    const troch = ph => (Math.cos(ph) + P.steep * Math.cos(2 * ph)) / (1 + P.steep);
    const dtroch = ph => (-Math.sin(ph) - 2 * P.steep * Math.sin(2 * ph)) / (1 + P.steep);
    const ph = k * (x * W.dir[0] + y * W.dir[1]) - om * time;
    out.phase = ph;
    const a1 = amp * Math.sqrt(0.85);
    out.h += a1 * troch(ph);
    out.gradH[0] += a1 * k * W.dir[0] * dtroch(ph);
    out.gradH[1] += a1 * k * W.dir[1] * dtroch(ph);
    out.gerst[0] += a1 * W.dir[0] * dtroch(ph) * 0.2;
    out.gerst[1] += a1 * W.dir[1] * dtroch(ph) * 0.2;
    const ca = Math.cos(0.31415926), sa = Math.sin(0.31415926);
    const dir2 = [W.dir[0] * ca - W.dir[1] * sa, W.dir[0] * sa + W.dir[1] * ca];
    const k2 = k * 0.64; // secondary period x1.25 -> k / 1.25^2
    const ph2 = k2 * (x * dir2[0] + y * dir2[1]) - om * 0.8 * time;
    const a2 = amp * Math.sqrt(0.15);
    out.h += a2 * troch(ph2);
    out.gradH[0] += a2 * k2 * dir2[0] * dtroch(ph2);
    out.gradH[1] += a2 * k2 * dir2[1] * dtroch(ph2);
    out.gerst[0] += a2 * dir2[0] * dtroch(ph2) * 0.2;
    out.gerst[1] += a2 * dir2[1] * dtroch(ph2) * 0.2;
    out.hn = Math.max(-1, Math.min(1, out.h / (0.35 * Math.max(P.heightScale, 0.25))));
    const shore = smoothstep(0, 60, sd);
    const offshore = sd > surfOffshore ? Math.max(0, 1 - (sd - surfOffshore) / 6000) : 1;
    const edgeFade = smoothstep(0, 0.03, guvx) * smoothstep(1, 0.97, guvx)
                   * smoothstep(0, 0.03, guvy) * smoothstep(1, 0.97, guvy);
    out.alpha = shore * offshore * surfZoomFade * edgeFade;
    return out;
  }
  function getWaveElevation(lng, lat, time) {
    const t = time == null ? surfTime : time;
    const [x, y] = crestToM(lng, lat);
    const ev = waveEvalJS(x, y, t);
    const gx = -ev.gradH[0] * SURFACE_HEIGHT_X, gy = -ev.gradH[1] * SURFACE_HEIGHT_X;
    const nl = Math.hypot(gx, gy, 1);
    return {
      lng, lat, time: t, rawH: ev.h,
      elevationM: ev.h * SURFACE_HEIGHT_X,
      gradH: ev.gradH, normal: [gx / nl, gy / nl, 1 / nl],
      gerst: ev.gerst, hn: ev.hn, alpha: ev.alpha, sd: ev.sd, phase: ev.phase,
      preset: clonePreset(surfPresetCurrent),
    };
  }
  // Floating buoys: glowing yellow-gold spheres on the surface at
  // offshore/lineup coordinates, drawn in the same custom layer
  // after the mesh with depth testing, so pitch/bearing/zoom and
  // occlusion against crests are correct. They hide with the
  // surface toggle, below the zoom fade, in spot view, and when
  // partitions data is unavailable (the layer never renders).
  const SURF_BUOYS = [
    { name: "Newport Pier outside", lng: -117.9408, lat: 33.6008 },
    { name: "Blackies lineup", lng: -117.9380, lat: 33.6030 },
    { name: "15th Street outside", lng: -117.9305, lat: 33.6015 },
    { name: "Low 30s outside", lng: -117.9530, lat: 33.6120 },
    { name: "Harbor channel", lng: -117.8980, lat: 33.5860 },
  ];
  let surfBuoyState = [];
  // Clickable buoys (Kevin 2026-12-18): tap a gold buoy for a
  // bob/tilt impulse, a splash ring at the waterline, and a
  // matte tooltip with the nearest break's model read. The
  // buoys sit at lineup spots, not station positions, so the
  // tooltip labels the CDIP MOP model, never buoy station data.
  const BUOY_HIT_R = 22; // px; 44 px hit zone around a ~14 px sphere
  const buoyImpulse = SURF_BUOYS.map(() => 0); // performance.now() start, 0 = idle
  let buoyTip = null; // {idx, el}
  let buoySplash = null; // {idx, el, until}
  let buoyOverlayRAF = 0;
  const buoyTipOpen = () => !!buoyTip;
  function buoyNearestBreak(buoy) {
    if (!crestBreaks || !crestBreaks.length) return null;
    let best = null, bestD = 1e18;
    for (const b of crestBreaks) {
      const d = Math.hypot((b.lat - buoy.lat) * 111, (b.lon - buoy.lng) * 92);
      if (d < bestD) { bestD = d; best = b; }
    }
    return best;
  }
  function buoyScreenPoint(idx) {
    const m = window.__socalMap;
    if (!m) return null;
    const b = SURF_BUOYS[idx];
    const p = m.project([b.lng, b.lat]);
    return { x: p.x, y: p.y };
  }
  function buoyTapAt(point) {
    if (!point || !crestActive() || spotCam || surfZoomFade <= 0) return false;
    for (let i = 0; i < SURF_BUOYS.length; i++) {
      const p = buoyScreenPoint(i);
      if (!p) continue;
      if (Math.hypot(point.x - p.x, point.y - p.y) <= BUOY_HIT_R) {
        if (buoyTip && buoyTip.idx === i) { closeBuoyTip(); return true; }
        openBuoyTip(i);
        return true;
      }
    }
    return false;
  }
  function openBuoyTip(idx) {
    closeBuoyTip();
    const buoy = SURF_BUOYS[idx];
    const br = buoyNearestBreak(buoy);
    const prim = br ? br.comps.reduce((a, c) => c.hs_m > a.hs_m ? c : a, br.comps[0]) : null;
    const entry = br && partEntries ? partEntries.find(e => normName(e.name) === normName(br.name)) : null;
    const age = entry && entry.t ? ageTxt(entry.t) : "";
    const el = document.createElement("div");
    el.className = "buoy-tip";
    el.setAttribute("role", "status");
    el.innerHTML = `<div class="bt-name">${esc(buoy.name)}</div>` +
      (br && prim
        ? `<div class="bt-read"><b>${(br.tot * 3.28084).toFixed(1)} ft</b> · ${Math.round(prim.tp_s)} s · ${compass16(prim.dp_deg)} ${Math.round(prim.dp_deg)}°</div>` +
          `<div class="bt-src">Model${age ? ` · ${esc(age)}` : ""}</div>`
        : `<div class="bt-src">Model unavailable</div>`);
    document.body.appendChild(el);
    buoyTip = { idx, el };
    if (!REDUCED) {
      buoyImpulse[idx] = performance.now();
      spawnBuoySplash(idx);
    }
    buoyOverlayLoop();
  }
  function closeBuoyTip() {
    if (buoyTip) { buoyTip.el.remove(); buoyTip = null; }
  }
  function spawnBuoySplash(idx) {
    if (buoySplash) buoySplash.el.remove();
    const el = document.createElement("div");
    el.className = "buoy-splash";
    el.setAttribute("aria-hidden", "true");
    el.innerHTML = `<span class="bs-ring"></span>` +
      Array.from({ length: 7 }, (_, i) => `<span class="bs-drop" style="--a:${(i / 7 * 360 + 18).toFixed(0)}deg"></span>`).join("");
    document.body.appendChild(el);
    buoySplash = { idx, el, until: performance.now() + 800 };
    requestAnimationFrame(() => el.classList.add("go"));
  }
  function buoyOverlayLoop() {
    if (buoyOverlayRAF) return;
    const step = () => {
      buoyOverlayRAF = 0;
      const m = window.__socalMap;
      const alive = buoySplash && performance.now() < buoySplash.until;
      if (!crestActive() || spotCam || surfZoomFade <= 0) {
        closeBuoyTip();
        if (buoySplash) { buoySplash.el.remove(); buoySplash = null; }
        return;
      }
      if (buoySplash && !alive) { buoySplash.el.remove(); buoySplash = null; }
      if (m && buoyTip) {
        const p = buoyScreenPoint(buoyTip.idx);
        const cont = m.getContainer();
        const W = cont.clientWidth, H = cont.clientHeight;
        const r = cont.getBoundingClientRect();
        const tw = buoyTip.el.offsetWidth, th = buoyTip.el.offsetHeight;
        // Above the buoy, clamped on screen; flips below near the
        // top edge, and never reaches the attribution corner.
        let x = r.left + p.x - tw / 2;
        x = Math.max(8, Math.min(window.innerWidth - tw - 8, x));
        let y = r.top + p.y - th - 26;
        if (y < r.top + 8) y = r.top + p.y + 24;
        y = Math.min(y, r.top + H - th - 44);
        buoyTip.el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
      }
      if (m && buoySplash) {
        const p = buoyScreenPoint(buoySplash.idx);
        const r = m.getContainer().getBoundingClientRect();
        buoySplash.el.style.transform = `translate(${(r.left + p.x).toFixed(1)}px, ${(r.top + p.y + 6).toFixed(1)}px)`;
      }
      if (buoyTip || buoySplash) buoyOverlayRAF = requestAnimationFrame(step);
    };
    buoyOverlayRAF = requestAnimationFrame(step);
  }
  const BUOY_VS = `#version 300 es
precision highp float;
in vec3 aPos; in vec3 aNormal;
uniform mat4 uMatrix; uniform vec3 uCenter; uniform float uRadius; uniform mat3 uTilt;
out vec3 vNormal; out vec3 vLocal;
void main(){
  vLocal=aPos;
  // uTilt basis is ground coords (x east, y NORTH, z up) but
  // uCenter is mercator (x east, y SOUTH, z up). Flip the
  // offset y with diag(1,-1,1) or north-pointing geometry
  // (the swell arrow) renders mirrored to the south.
  // vNormal stays in ground coords for lighting.
  vNormal=uTilt*aNormal;
  vec3 off=uTilt*(aPos*uRadius);
  off.y=-off.y;
  gl_Position=uMatrix*vec4(uCenter+off,1.0);
}`;
  const BUOY_FS = `#version 300 es
precision highp float;
in vec3 vNormal; in vec3 vLocal;
uniform vec3 uViewDir; uniform float uAlpha; uniform vec4 uFlat;
out vec4 fragColor;
void main(){
  if(uFlat.a>0.0){ fragColor=uFlat; return; }
  vec3 N=normalize(vNormal);
  vec3 V=normalize(uViewDir);
  vec3 L=normalize(vec3(0.45,0.55,0.70));
  float dif=clamp((dot(N,L)+0.4)/1.4,0.0,1.0);
  vec3 Hv=normalize(L+V);
  float spec=pow(clamp(dot(N,Hv),0.0,1.0),60.0);
  float fres=pow(1.0-clamp(dot(N,V),0.0,1.0),3.0);
  vec3 base=vec3(0.980,0.792,0.082); // #facc15
  vec3 col=base*(0.35+0.85*dif);
  col=mix(col,vec3(0.45,0.26,0.02),smoothstep(0.1,-0.8,vLocal.z)*0.55); // warm shadow below waterline
  col+=spec*vec3(1.0,0.95,0.80)*0.55;
  col+=fres*vec3(1.0,0.55,0.10)*0.45; // warm rim
  fragColor=vec4(col,uAlpha);
}`;
  function buildBuoyGL(gl) {
    const shader = (type, src) => {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, src); gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
        console.warn("buoy shader:", gl.getShaderInfoLog(sh));
        return null;
      }
      return sh;
    };
    const vs = shader(gl.VERTEX_SHADER, BUOY_VS), fs = shader(gl.FRAGMENT_SHADER, BUOY_FS);
    if (!vs || !fs) return null;
    const prog = gl.createProgram();
    gl.attachShader(prog, vs); gl.attachShader(prog, fs); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return null;
    const LAT = 18, LON = 26, pos = [], nor = [], idx = [];
    for (let j = 0; j <= LAT; j++) {
      const th = j / LAT * Math.PI, st = Math.sin(th), ct = Math.cos(th);
      for (let i = 0; i <= LON; i++) {
        const ph = i / LON * 2 * Math.PI;
        const v = [st * Math.cos(ph), st * Math.sin(ph), ct];
        pos.push(v[0], v[1], v[2]); nor.push(v[0], v[1], v[2]);
      }
    }
    for (let j = 0; j < LAT; j++) for (let i = 0; i < LON; i++) {
      const a = j * (LON + 1) + i, b = a + 1, c = a + LON + 1, d = c + 1;
      idx.push(a, c, b, b, c, d);
    }
    const buf = (target, data) => {
      const b = gl.createBuffer();
      gl.bindBuffer(target, b); gl.bufferData(target, data, gl.STATIC_DRAW);
      return b;
    };
    // Direction arrow: flat shaft + head in local coords,
    // y along waveDir, drawn above each buoy.
    const arrowPos = new Float32Array([
      -0.10, -0.55, 0,   0.10, -0.55, 0,   0.10, 0.18, 0,
      -0.10, -0.55, 0,   0.10,  0.18, 0,  -0.10, 0.18, 0,
      -0.30,  0.18, 0,   0.30,  0.18, 0,   0.00, 0.72, 0,
    ]);
    const arrowNor = new Float32Array(arrowPos.length);
    for (let i = 0; i < arrowNor.length; i += 3) arrowNor[i + 2] = 1;
    return {
      prog, U: n => gl.getUniformLocation(prog, n),
      arrowPosBuf: buf(gl.ARRAY_BUFFER, arrowPos),
      arrowNorBuf: buf(gl.ARRAY_BUFFER, arrowNor),
      arrowCount: 9,
      aPos: gl.getAttribLocation(prog, "aPos"),
      aNormal: gl.getAttribLocation(prog, "aNormal"),
      posBuf: buf(gl.ARRAY_BUFFER, new Float32Array(pos)),
      norBuf: buf(gl.ARRAY_BUFFER, new Float32Array(nor)),
      idxBuf: buf(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(idx)),
      count: idx.length,
    };
  }
  function tiltMatrix(n) {
    // Rotation aligning +z to the surface normal (Rodrigues),
    // column-major for uniformMatrix3fv.
    const ax = -n[1], ay = n[0], az = 0;
    const s = Math.hypot(ax, ay), c = Math.max(-1, Math.min(1, n[2]));
    if (s < 1e-6) return [1, 0, 0, 0, 1, 0, 0, 0, 1];
    const x = ax / s, y = ay / s, z = 0, t = 1 - c;
    return [
      t * x * x + c, t * x * y + s * z, t * x * z - s * y,
      t * x * y - s * z, t * y * y + c, t * y * z + s * x,
      t * x * z + s * y, t * y * z - s * x, t * z * z + c,
    ];
  }
  function drawBuoys(gl, mat, mpp, viewDir) {
    const bg = surfMesh && surfMesh.buoyGL;
    surfBuoyState = [];
    if (!bg) return;
    const meterMerc = 1 / (40075016.686 * Math.cos(CREST_LAT0 * Math.PI / 180));
    // Marker radius tracks screen size (about 14 px across),
    // clamped so it stays a buoy, not a balloon, at close zoom.
    const radiusM = Math.max(22, Math.min(90, mpp * 7));
    gl.useProgram(bg.prog);
    gl.depthFunc(gl.ALWAYS); // markers: no mesh-depth pockmarks on spheres
    gl.uniformMatrix4fv(bg.U("uMatrix"), false, mat);
    gl.uniform3f(bg.U("uViewDir"), viewDir[0], viewDir[1], viewDir[2]);
    gl.bindBuffer(gl.ARRAY_BUFFER, bg.posBuf);
    gl.enableVertexAttribArray(bg.aPos);
    gl.vertexAttribPointer(bg.aPos, 3, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, bg.norBuf);
    gl.enableVertexAttribArray(bg.aNormal);
    gl.vertexAttribPointer(bg.aNormal, 3, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bg.idxBuf);
    for (let bi = 0; bi < SURF_BUOYS.length; bi++) {
      const buoy = SURF_BUOYS[bi];
      const ev = getWaveElevation(buoy.lng, buoy.lat, surfTime);
      if (ev.alpha < 0.05) continue;
      // Sit on the displaced surface point: same Gerstner pull
      // the vertex shader applies, center lifted 45% of radius.
      const [gx, gy] = crestToM(buoy.lng, buoy.lat);
      const [dlng, dlat] = crestToLL(gx + ev.gerst[0] * SURFACE_HEIGHT_X * 0.35,
                                     gy + ev.gerst[1] * SURFACE_HEIGHT_X * 0.35);
      const mx = (dlng + 180) / 360;
      const latR = Math.max(-85, Math.min(85, dlat)) * Math.PI / 180;
      const my = (1 - Math.log(Math.tan(latR) + 1 / Math.cos(latR)) / Math.PI) / 2;
      // Tap impulse: 800 ms decaying bob + tilt shake on top of
      // the wave motion (never under reduced motion; the tap
      // handler does not start it then).
      let impulseZ = 0, tiltN = ev.normal;
      const impT = buoyImpulse[bi] ? (performance.now() - buoyImpulse[bi]) / 800 : 1;
      if (impT < 1) {
        const decay = 1 - impT;
        impulseZ = radiusM * 0.85 * Math.sin(impT * Math.PI * 2) * decay;
        const nx = ev.normal[0] + 0.38 * Math.sin(impT * Math.PI * 4) * decay;
        const ny = ev.normal[1] + 0.28 * Math.cos(impT * Math.PI * 4) * decay;
        const nl = Math.hypot(nx, ny, ev.normal[2]) || 1;
        tiltN = [nx / nl, ny / nl, ev.normal[2] / nl];
      } else if (buoyImpulse[bi]) buoyImpulse[bi] = 0;
      const centerZM = ev.elevationM + radiusM * 0.65 + impulseZ;
      gl.uniform3f(bg.U("uCenter"), mx, my, centerZM * meterMerc);
      gl.uniform1f(bg.U("uRadius"), radiusM * meterMerc);
      gl.uniformMatrix3fv(bg.U("uTilt"), false, tiltMatrix(tiltN));
      gl.uniform1f(bg.U("uAlpha"), Math.min(1, ev.alpha * 1.4));
      gl.uniform4f(bg.U("uFlat"), 0, 0, 0, 0);
      gl.drawElements(gl.TRIANGLES, bg.count, gl.UNSIGNED_SHORT, 0);
      // Swell-direction arrow in FRONT of the buoy along waveDir
      // (1.8x radius), floating on its own sampled wave height,
      // zero overlap with the sphere (no z-fighting).
      let arrowState = null;
      if (surfWave && bg.arrowPosBuf) {
        const ax = gx + surfWave.dir[0] * radiusM * 1.8;
        const ay = gy + surfWave.dir[1] * radiusM * 1.8;
        const [alng, alat] = crestToLL(ax, ay);
        const aev = getWaveElevation(alng, alat, surfTime);
        const [adlng, adlat] = crestToLL(ax + aev.gerst[0] * SURFACE_HEIGHT_X * 0.35,
                                         ay + aev.gerst[1] * SURFACE_HEIGHT_X * 0.35);
        const amx = (adlng + 180) / 360;
        const alatR = Math.max(-85, Math.min(85, adlat)) * Math.PI / 180;
        const amy = (1 - Math.log(Math.tan(alatR) + 1 / Math.cos(alatR)) / Math.PI) / 2;
        const arrowZM = aev.elevationM + radiusM * 0.55;
        const fwd = [surfWave.dir[0], surfWave.dir[1], 0];
        const up = aev.normal;
        let side = [fwd[1] * up[2] - fwd[2] * up[1],
                    fwd[2] * up[0] - fwd[0] * up[2],
                    fwd[0] * up[1] - fwd[1] * up[0]];
        const sl = Math.hypot(side[0], side[1], side[2]) || 1;
        side = side.map(v => v / sl);
        const f2 = [up[1] * side[2] - up[2] * side[1],
                    up[2] * side[0] - up[0] * side[2],
                    up[0] * side[1] - up[1] * side[0]];
        gl.uniformMatrix3fv(bg.U("uTilt"), false, [
          side[0], side[1], side[2], f2[0], f2[1], f2[2], up[0], up[1], up[2]]);
        gl.uniform3f(bg.U("uCenter"), amx, amy, arrowZM * meterMerc);
        gl.uniform1f(bg.U("uRadius"), radiusM * 2.2 * meterMerc);
        gl.uniform4f(bg.U("uFlat"), 0.878, 0.969, 1.0, Math.min(1, ev.alpha * 1.4) * 0.92);
        gl.bindBuffer(gl.ARRAY_BUFFER, bg.arrowPosBuf);
        gl.vertexAttribPointer(bg.aPos, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, bg.arrowNorBuf);
        gl.vertexAttribPointer(bg.aNormal, 3, gl.FLOAT, false, 0, 0);
        gl.drawArrays(gl.TRIANGLES, 0, bg.arrowCount);
        gl.bindBuffer(gl.ARRAY_BUFFER, bg.posBuf);
        gl.vertexAttribPointer(bg.aPos, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, bg.norBuf);
        gl.vertexAttribPointer(bg.aNormal, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bg.idxBuf);
        // Arrow tip in ground coords: local +y (0.72) along f2,
        // scaled by the arrow draw radius (2.2x buoy radius).
        const tipM = 0.72 * radiusM * 2.2;
        const [tipLng, tipLat] = crestToLL(ax + f2[0] * tipM, ay + f2[1] * tipM);
        arrowState = { lng: alng, lat: alat, elevationM: aev.elevationM,
          centerZM: arrowZM, offsetM: radiusM * 1.8, radiusM,
          tipLng, tipLat, tipOffsetM: [f2[0] * tipM, f2[1] * tipM],
          tipDotWaveDir: f2[0] * tipM * surfWave.dir[0] + f2[1] * tipM * surfWave.dir[1] };
      }
      surfBuoyState.push({ name: buoy.name, lng: buoy.lng, lat: buoy.lat,
        elevationM: ev.elevationM, centerZM, radiusM,
        normal: ev.normal, alpha: ev.alpha, time: surfTime,
        waveDir: surfWave ? [...surfWave.dir] : null, arrow: arrowState,
        travelDeg: surfWave ? surfWave.travelDeg : null });
    }
    gl.disableVertexAttribArray(bg.aPos);
    gl.disableVertexAttribArray(bg.aNormal);
    gl.depthFunc(gl.LEQUAL);
  }
  // Verification/debug surface (synthetic preset override is only
  // ever set from tests; the UI never touches it).
  window.__surfaceDebug = {
    setHeightFt(ft, snap) { surfPresetOverrideFt = ft; updateSurfacePreset(performance.now(), !!snap); },
    clearHeightOverride() { surfPresetOverrideFt = null; },
    elevation: (lng, lat, time) => getWaveElevation(lng, lat, time),
    buoys: () => SURF_BUOYS.map(b => ({ ...b })),
    state: () => ({
      tier: surfPresetTier, heightFt: surfPresetHeightFt,
      current: clonePreset(surfPresetCurrent), target: clonePreset(surfPresetTarget),
      time: surfTime, zoomFade: surfZoomFade, windAlpha, windAlphaTarget, crestOn, flowWind, buoyState: surfBuoyState, gridMs: window.__surfaceGridMs || null,
      buoyTip: buoyTip ? { idx: buoyTip.idx, name: SURF_BUOYS[buoyTip.idx].name, text: buoyTip.el.textContent } : null,
      buoyHitR: BUOY_HIT_R, buoySplash: !!buoySplash,
      buoyImpulse: [...buoyImpulse],
      wave: surfWave ? { ...surfWave } : null,
      waveTarget: surfWaveTarget ? { ...surfWaveTarget } : null,
      waveBase: surfWaveBase ? { ...surfWaveBase } : null,
      guide: surfPresetHeightFt == null ? null : {
        heightFt: surfPresetHeightFt,
        guideRGBA: swellRGBA(surfPresetHeightFt),
        base255: swellRGB(surfPresetHeightFt).map(v => Math.round(v * 255)),
        guideY: relLuminance(swellRGB(surfPresetHeightFt)),
        meshBase255: meshBaseRGB(surfPresetHeightFt).map(v => Math.round(v * 255)),
        meshBaseY: relLuminance(meshBaseRGB(surfPresetHeightFt)),
        meshBaseYCap: MESH_BASE_Y_CAP,
        currentMid255: surfPresetCurrent.mid.map(v => Math.round(v * 255)),
        currentTrough255: surfPresetCurrent.trough.map(v => Math.round(v * 255)),
        currentCrest255: surfPresetCurrent.crest.map(v => Math.round(v * 255)),
      },
    }),
  };
  const surfLayer = {
    id: "surface-mesh", type: "custom", renderingMode: "3d",
    onAdd(map, gl) {
      surfMesh = buildSurfMesh(gl);
      if (surfMesh) surfMesh.buoyGL = buildBuoyGL(gl);
    },
    onRemove(map, gl) {
      if (!surfMesh) return;
      [surfMesh.posBuf, surfMesh.lineBuf, surfMesh.triBuf].forEach(b => gl.deleteBuffer(b));
      gl.deleteTexture(surfMesh.gridA);
      gl.deleteProgram(surfMesh.prog);
      if (surfMesh.buoyGL) {
        const bg = surfMesh.buoyGL;
        [bg.posBuf, bg.norBuf, bg.idxBuf].forEach(b => gl.deleteBuffer(b));
        gl.deleteProgram(bg.prog);
      }
      surfMesh = null;
    },
    render(gl, matrix) {
      if (!surfMesh || !crestActive() || spotCam || surfZoomFade <= 0) return;
      const m = window.__socalMap;
      const W = m.getContainer().clientWidth, H = m.getContainer().clientHeight;
      const t0 = performance.now();
      const mpp = ensureSurfGeometry(gl, m, W, H);
      const sm = surfMesh, U = sm.U;
      // Fine-component amplitude fade at coast zoom (amplitude
      // only, base wavelength never respaced).
      for (let i = 0; i < sm.NB * sm.NC; i++) {
        const L = sm.fade[i * 4 + 2];
        sm.fade[i * 4] = L > 0 ? Math.max(0.05, Math.min(1, (L / mpp - 2.0) / 6.0)) : 0;
      }
      gl.useProgram(sm.prog);
      // MapLibre v5 custom-layer render passes a projection-data
      // object; v4 passed the matrix array directly. Accept both.
      const mat = (Array.isArray(matrix) || ArrayBuffer.isView(matrix)) ? matrix
        : matrix && matrix.defaultProjectionData && matrix.defaultProjectionData.mainMatrix;
      if (!mat) return;
      gl.uniformMatrix4fv(U("uMatrix"), false, mat);
      gl.uniform2f(U("uGridMin"), crestGrid.gx0, crestGrid.gy0);
      gl.uniform2f(U("uGridSize"), (crestGrid.gw - 1) * crestGrid.gs, (crestGrid.gh - 1) * crestGrid.gs);
      gl.uniform1f(U("uGridCell"), crestGrid.gs);
      updateSurfacePreset(performance.now(), false);
      updateSurfaceWave(performance.now());
      surfFadeValues = sm.fade;
      surfTime = (REDUCED ? 2.5 : performance.now() / 1000) * CREST_TIMESCALE;
      gl.uniform1f(U("uTime"), surfTime);
      const P = surfPresetCurrent;
      gl.uniform4f(U("uPreset"), P.heightScale, P.waveScale * surfZoomWaveScale, P.steep, P.spec);
      gl.uniform3f(U("uTrough"), P.trough[0], P.trough[1], P.trough[2]);
      gl.uniform3f(U("uMid"), P.mid[0], P.mid[1], P.mid[2]);
      gl.uniform3f(U("uCrestC"), P.crest[0], P.crest[1], P.crest[2]);
      gl.uniform1f(U("uFres"), P.fres);
      const brg = (m.getBearing ? m.getBearing() : 0) * Math.PI / 180;
      const pit = (m.getPitch ? m.getPitch() : 0) * Math.PI / 180;
      gl.uniform3f(U("uViewDir"),
        -Math.sin(brg) * Math.sin(pit), -Math.cos(brg) * Math.sin(pit), Math.cos(pit));
      gl.uniform1f(U("uZoomFade"), surfZoomFade);
      gl.uniform1f(U("uOffshore"), surfOffshore);
      gl.uniform2f(U("uMeshCenter"), sm.cx, sm.cy);
      gl.uniform1f(U("uMeshHalf"), sm.half);
      if (surfWave) {
        gl.uniform2f(U("uWaveDir"), surfWave.dir[0], surfWave.dir[1]);
        gl.uniform4f(U("uWave"), surfWave.k, surfWave.omega, surfWave.amp, 0.64);
      }
      gl.uniform1i(U("uGridA"), 0);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, sm.gridA);
      gl.bindBuffer(gl.ARRAY_BUFFER, sm.posBuf);
      gl.enableVertexAttribArray(sm.aGround);
      gl.vertexAttribPointer(sm.aGround, 2, gl.FLOAT, false, 0, 0);
      gl.enable(gl.BLEND);
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);
      // Single opaque shaded surface pass (dark grid etching is
      // in the fragment shader). Depth write so far troughs hide
      // behind near crests at pitch.
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(true);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, sm.triBuf);
      gl.drawElements(gl.TRIANGLES, sm.triCount, gl.UNSIGNED_INT, 0);
      gl.disableVertexAttribArray(sm.aGround);
      drawBuoys(gl, mat, mpp, [
        -Math.sin(brg) * Math.sin(pit), -Math.cos(brg) * Math.sin(pit), Math.cos(pit)]);
      window.__surfaceDrawMs = performance.now() - t0;
    },
  };
  function ensureSurfLayer(m) {
    if (!m.getLayer || m.getLayer("surface-mesh")) return;
    let before;
    try {
      const layers = m.getStyle().layers || [];
      const sym = layers.find(l => l.type === "symbol" && (l.layout || {})["text-field"]);
      before = sym && sym.id;
    } catch (e) { }
    // Style may not be loaded yet on fast cached-partitions
    // cold loads: retry next frame instead of failing forever.
    try { m.addLayer(surfLayer, before); } catch (e) { /* retry in drawCrestField */ }
  }
  function drawCrestField(m, W, H, dpr, force) {
    if (!crestGrid || !crestBreaks) return;
    const zNow = m.getZoom ? m.getZoom() : 9.4;
    // LA-SD regional framing keeps the coastal surface band
    // visible (Kevin spec 2026-12-18): smoothstep fade, zero
    // at zoom 7.0 and below, full at 8.2.
    const zt = Math.max(0, Math.min(1, (zNow - 7.0) / 1.2));
    surfZoomFade = zt * zt * (3 - 2 * zt);
    // Coastal band widens offshore at regional zoom so the
    // LA-SD band reads as ocean, not a ribbon: 26 km at z<=8.2
    // narrowing to 9 km at z>=10.7.
    const ot = Math.max(0, Math.min(1, (10.7 - zNow) / 2.5));
    surfOffshore = 9000 + 17000 * ot;
    const wt = Math.max(0, Math.min(1, (11 - zNow) / 2.5));
    surfZoomWaveScale = 1 + 1.4 * wt;
    if (surfZoomFade <= 0) {
      if (m.getLayer && m.getLayer("surface-mesh")) {
        try { m.setLayoutProperty("surface-mesh", "visibility", "none"); } catch (e) { }
      }
      window.__surfaceDrawMs = 0;
      return;
    }
    ensureSurfLayer(m);
    if (m.getLayer && m.getLayer("surface-mesh")) {
      try { m.setLayoutProperty("surface-mesh", "visibility", "visible"); } catch (e) { }
    }
    // Existing flow loop drives repaint; no second loop. Reduced
    // motion renders a static time, repainted only on map moves.
    if (m.triggerRepaint) m.triggerRepaint();
  }
  // ---------------- pitched spot view (brief: research/SPOT_VIEW_BRIEF.md)
  // Planning stays flat; experiencing a break is pitched. Entered only
  // from the sheet's Spot view button, one break at a time. The crest
  // field renders that break's CDIP MOP bulk values: spacing is the
  // true deep-water wavelength L = 1.56 Tp^2, orientation dp + 90,
  // weight and color by hs_m in the shared swell language, motion
  // shoreward at phase speed on a labeled 20x time scale. Hard clip
  // to the water side of the COAST polyline with a shore fade; short
  // periods are handled by a stronger distance fade, never by
  // respacing crests. No set grouping or rhythm beyond period.
  const SPOTVIEW_TIMESCALE = 20;
  // Shared motion curve cubic-bezier(.32,.72,.24,1) as a MapLibre easing.
  function spotEase(t) {
    const x1 = 0.32, y1 = 0.72, x2 = 0.24, y2 = 1;
    let lo = 0, hi = 1, u = t;
    for (let i = 0; i < 24; i++) {
      const x = 3 * (1 - u) * (1 - u) * u * x1 + 3 * (1 - u) * u * u * x2 + u * u * u;
      if (Math.abs(x - t) < 1e-5) break;
      if (x < t) lo = u; else hi = u;
      u = (lo + hi) / 2;
    }
    return 3 * (1 - u) * (1 - u) * u * y1 + 3 * (1 - u) * u * u * y2 + u * u * u;
  }
  // Camera bearing derived per break: local shoreline bearing from the
  // COAST segment nearest the pin, minus 90, so land is up and ocean
  // down. The candidate whose 500 m test point lands on land wins, so
  // harbor-detour segments cannot flip the view.
  function spotBearing(lon, lat) {
    const cosLat = Math.cos(lat * Math.PI / 180) || 1;
    // Nearest point on the polyline, then the chord bearing over
    // +-600 m of line around it: a single simplified segment is too
    // noisy to orient a camera (Blackies' nearest segment alone
    // reads 105 degrees against the stretch's 117).
    let best = 1e12, nearAt = 0;
    const cum = [0];
    for (let i = 0; i + 1 < COAST.length; i++) {
      const dx = (COAST[i + 1][0] - COAST[i][0]) * cosLat * 111320;
      const dy = (COAST[i + 1][1] - COAST[i][1]) * 111320;
      cum.push(cum[i] + Math.hypot(dx, dy));
    }
    for (let i = 0; i + 1 < COAST.length; i++) {
      const ax = COAST[i][0], ay = COAST[i][1];
      const dx = (COAST[i + 1][0] - ax) * cosLat, dy = COAST[i + 1][1] - ay;
      const px = (lon - ax) * cosLat, py = lat - ay;
      const t = Math.max(0, Math.min(1, (px * dx + py * dy) / (dx * dx + dy * dy || 1)));
      const d2 = (px - dx * t) ** 2 + (py - dy * t) ** 2;
      if (d2 < best) { best = d2; nearAt = cum[i] + t * (cum[i + 1] - cum[i]); }
    }
    const atDist = d => {
      d = Math.max(0, Math.min(cum[cum.length - 1], d));
      let i = 0;
      while (i + 2 < cum.length && cum[i + 1] < d) i++;
      const t = (d - cum[i]) / ((cum[i + 1] - cum[i]) || 1);
      return [COAST[i][0] + (COAST[i + 1][0] - COAST[i][0]) * t,
              COAST[i][1] + (COAST[i + 1][1] - COAST[i][1]) * t];
    };
    const pA = atDist(nearAt - 600), pB = atDist(nearAt + 600);
    const segB = Math.atan2((pB[0] - pA[0]) * cosLat, pB[1] - pA[1]) * 180 / Math.PI;
    for (const cand of [segB - 90, segB + 90]) {
      const r = cand * Math.PI / 180;
      const tLon = lon + 500 * Math.sin(r) / (111320 * cosLat);
      const tLat = lat + 500 * Math.cos(r) / 111320;
      if (!isWater(tLon, tLat)) return ((cand % 360) + 360) % 360;
    }
    return ((segB - 90) % 360 + 360) % 360;
  }
  function swellAlpha(h) {
    const STOPS = document.documentElement.dataset.theme === "light" ? SW_STOPS_LIGHT : SW_STOPS;
    h = Math.max(0, h || 0);
    if (h >= 8) return STOPS[STOPS.length - 1][1][3];
    for (let i = 0; i + 1 < STOPS.length; i++) {
      if (h >= STOPS[i][0] && h <= STOPS[i + 1][0]) {
        const t = (h - STOPS[i][0]) / (STOPS[i + 1][0] - STOPS[i][0]);
        return STOPS[i][1][3] + (STOPS[i + 1][1][3] - STOPS[i][1][3]) * t;
      }
    }
    return STOPS[0][1][3];
  }
  // coastGeom restricted to segments near the break (the full 162
  // segment scan per crest segment per frame is the one real cost).
  function spotCoastGeom(sv, lon, lat) {
    let best = 1e12, cross = 0;
    for (const seg of sv.coastSegs) {
      const ax = seg[0], ay = seg[1], dx = seg[2] - ax, dy = seg[3] - ay;
      const t = Math.max(0, Math.min(1, ((lon - ax) * dx + (lat - ay) * dy) / (dx * dx + dy * dy || 1)));
      const px = ax + dx * t, py = ay + dy * t;
      const d2 = (lon - px) ** 2 + (lat - py) ** 2;
      if (d2 < best) { best = d2; cross = dx * (lat - ay) - dy * (lon - ax); }
    }
    return { d: Math.sqrt(best), cross };
  }
  function drawSpotCrests(m, W, H) {
    const sv = spotCam, mo = sv.mop, ctx = flowCtx;
    const tp = mo.tp_s, dp = mo.dp_deg, hsFt = mo.hs_m * M2FT;
    const L = 1.56 * tp * tp; // deep-water wavelength, meters
    const phase = REDUCED ? L * 0.35 : (1.56 * tp * SPOTVIEW_TIMESCALE * (performance.now() - sv.t0) / 1000) % L;
    const tr = (dp + 180) * Math.PI / 180, cr = (dp + 90) * Math.PI / 180;
    const u = { x: Math.sin(tr), y: Math.cos(tr) }; // travel, shoreward
    const v = { x: Math.sin(cr), y: Math.cos(cr) }; // along the crest
    const cosLat = Math.cos(sv.lat * Math.PI / 180) || 1;
    // Display choice, stated per brief: crest stroke alpha floored at
    // 0.55 so small heights stay legible on dark water. The SW_STOPS
    // ramp itself is unchanged; the floor rides the multiplier.
    const alphaMul = Math.max(1, 0.55 / Math.max(0.05, swellAlpha(hsFt)));
    // Density treatment: the offshore distance fade tightens as the
    // wavelength shrinks, so a 7 s day fades before moire forms in
    // the pitch-compressed far field. Spacing stays wavelength-true.
    const D50 = Math.max(700, Math.min(3200, 14 * L));
    const sMin = -D50 * 1.9, sMax = 700, tMax = 2600, step = 90;
    const buckets = new Map();
    const addSeg = (a, b, alpha) => {
      if (alpha < 0.02) return;
      const key = Math.min(13, Math.round(alpha * 14));
      let p = buckets.get(key);
      if (!p) { p = new Path2D(); buckets.set(key, p); }
      p.moveTo(a.x, a.y); p.lineTo(b.x, b.y);
    };
    const crestAt = s => {
      const dOff = -s;
      const offFade = 1 / (1 + Math.exp((dOff - D50) / (0.30 * D50)));
      if (offFade < 0.02) return;
      let prev = null;
      for (let t = -tMax; t <= tMax; t += step) {
        const e = t + step / 2; // segment midpoint for clip and fades
        const mx = u.x * s + v.x * e, my = u.y * s + v.y * e;
        const mLon = sv.lon + mx / (111320 * cosLat), mLat = sv.lat + my / 111320;
        const g = spotCoastGeom(sv, mLon, mLat);
        if (g.cross >= 0) { prev = null; continue; } // hard clip: land, bay, harbor
        const distM = g.d * 100000; // degrees to meters, approx at this latitude
        const shore = Math.min(1, distM / 180);
        const shoreFade = shore * shore * (3 - 2 * shore);
        const latFade = 1 / (1 + Math.exp((Math.abs(e) - 1900) / 350));
        const alpha = offFade * shoreFade * latFade;
        const p0 = m.project([sv.lon + (u.x * s + v.x * t) / (111320 * cosLat), sv.lat + (u.y * s + v.y * t) / 111320]);
        const p1 = m.project([sv.lon + (u.x * s + v.x * (t + step)) / (111320 * cosLat), sv.lat + (u.y * s + v.y * (t + step)) / 111320]);
        addSeg(p0, p1, alpha);
        prev = p1;
      }
    };
    for (let s = phase; s > sMin; s -= L) crestAt(s);
    for (let s = phase + L; s <= sMax; s += L) crestAt(s);
    const wdt = 1.7 + Math.min(2.0, hsFt * 0.4);
    ctx.lineCap = "round"; ctx.setLineDash([]);
    for (const pass of [0, 1]) {
      for (const [key, path] of buckets) {
        const a = key / 14;
        if (pass === 0) { ctx.strokeStyle = `rgba(6,26,54,${0.30 * a})`; ctx.lineWidth = wdt + 1.8; }
        else { ctx.strokeStyle = swellRGBA(hsFt, a * alphaMul); ctx.lineWidth = wdt; }
        ctx.stroke(path);
      }
    }
  }
  // Every camera move a tap starts goes through camEase, which remembers
  // where the move is heading. A tap mid-move then acts on the
  // destination, not on wherever the map happens to be that frame, and
  // a new move carries on any tilt, turn or zoom it cuts short.
  let camGoal = null, camHooked = false;
  function camEase(m, o, instant) {
    if (!camHooked) {
      camHooked = true;
      m.on("moveend", () => { camGoal = null; });
      m.on("movestart", e => { if (e.originalEvent) camGoal = null; });
    }
    const keep = {};
    if (camGoal && m.isEasing()) for (const k of ["zoom", "pitch", "bearing"]) if (camGoal[k] != null) keep[k] = camGoal[k];
    const go = { ...keep, ...o };
    m.easeTo({ ...go, duration: instant || REDUCED ? 0 : 340, easing: spotEase }); // ends the old move first, which clears camGoal
    camGoal = m.isEasing() ? go : null;
  }
  // The camera once the move in progress has landed.
  function camLanding(m) {
    const read = () => { const c = m.getCenter(); return { center: [c.lng, c.lat], zoom: m.getZoom(), bearing: m.getBearing(), pitch: m.getPitch() }; };
    const now = read();
    if (!camGoal || !m.isEasing()) return now;
    m.easeTo({ ...camGoal, duration: 0 }); // no frame is drawn between these three lines
    const end = read();
    m.jumpTo(now);
    return end;
  }
  function enterSpotView(d) {
    const m = window.__socalMap;
    if (!m || spotCam || !d || !d.mop || d.mop.hs_m == null || !(d.mop.tp_s > 0) || d.mop.dp_deg == null) return;
    meshTileStop();
    const spot = d.spot, mo = d.mop;
    const coastSegs = [];
    for (let i = 0; i + 1 < COAST.length; i++) {
      const mx = (COAST[i][0] + COAST[i + 1][0]) / 2, my = (COAST[i][1] + COAST[i + 1][1]) / 2;
      if (Math.abs(mx - spot.lon) < 0.07 && Math.abs(my - spot.lat) < 0.07)
        coastSegs.push([COAST[i][0], COAST[i][1], COAST[i + 1][0], COAST[i + 1][1]]);
    }
    spotCam = {
      name: spot.name, lat: spot.lat, lon: spot.lon, mop: mo, t0: performance.now(),
      saved: camLanding(m),
      coastSegs: coastSegs.length ? coastSegs : COAST.slice(0, -1).map((p, i) => [p[0], p[1], COAST[i + 1][0], COAST[i + 1][1]]),
      labels: [],
    };
    document.body.classList.add("spotview-on");
    document.body.classList.remove("sheet-open"); // the flow loop pauses under an open sheet; the crest field rides that loop
    if (washViewCtx && washView) { washViewCtx.clearRect(0, 0, washView.width, washView.height); washPainted = false; }
    // Neighbor labels, distance-faded. Pins themselves stay as they are.
    if (window.maplibregl) {
      const seen = new Set(), placed = [];
      const cands = [...allSpots(), ...SPOT_LIBRARY]
        .map(sp => ({ sp, distM: Math.hypot((sp.lat - spot.lat) * 111320, (sp.lon - spot.lon) * 92000) }))
        .filter(x => x.distM <= 3200)
        .sort((a, b) => a.distM - b.distM);
      for (const { sp, distM } of cands) {
        if (seen.has(normName(sp.name))) continue;
        // One label per stretch of beach: library aliases of a core
        // spot and tight neighbors collapse to the nearest label.
        if (placed.some(p => Math.hypot((sp.lat - p.lat) * 111320, (sp.lon - p.lon) * 92000) < 400)) continue;
        seen.add(normName(sp.name));
        placed.push(sp);
        const el = document.createElement("div");
        el.className = "sv-label";
        const inner = document.createElement("span");
        inner.textContent = sp.name;
        // Opacity on the inner span: MapLibre manages the marker
        // element's own opacity under pitch.
        inner.style.opacity = String(Math.max(0.25, Math.min(1, 1.15 - distM / 3200)));
        el.appendChild(inner);
        spotCam.labels.push(new maplibregl.Marker({ element: el, anchor: "bottom", offset: [0, -12] }).setLngLat([sp.lon, sp.lat]).addTo(m));
      }
    }
    // Info card: matte content surface. Names the break whose model
    // point drives the field; verdict and water cap state ride along
    // so entering the mode never hides or softens the cap.
    let card = $("#spotview-card");
    if (!card) { card = document.createElement("div"); card.id = "spotview-card"; document.body.appendChild(card); }
    const L = Math.round(1.56 * mo.tp_s * mo.tp_s);
    const capTxt = d.cap && Date.now() < d.cap.until.getTime() ? ` · ${esc(d.cap.reason)}` : [skipWord(d, d, new Date()), gapNote(d, d, new Date())].filter(Boolean).map(w => " · " + w).join("");
    card.innerHTML = `<div class="sv-k">${esc(spot.name)}</div>
      <div class="sv-v">${esc(d.verdict)}${capTxt}</div>
      <div class="sv-m">Nearshore wave model <b>${fmtFt(mo.hs_m * M2FT)} ft</b> · ${Math.round(mo.tp_s)} s · ${compass(mo.dp_deg)} ${Math.round(mo.dp_deg)}°${mo.proxy ? " · proxy" : ""}${mo.t ? ` · ${ageTxt(mo.t)}` : ""}</div>
      <button type="button" class="sv-exit" aria-label="Exit spot view">Exit</button>`;
    card.hidden = false;
    $(".sv-exit", card).onclick = () => exitSpotView();
    const H = m.getContainer().clientHeight;
    // Center offshore of the pin (toward the swell source) so the
    // pitched frame is mostly water with the break in the lower
    // third above the card, not a city view with a water strip.
    const cosLat = Math.cos(spot.lat * Math.PI / 180) || 1;
    const offR = mo.dp_deg * Math.PI / 180;
    const center = [
      spot.lon + 750 * Math.sin(offR) / (111320 * cosLat),
      spot.lat + 750 * Math.cos(offR) / 111320,
    ];
    camEase(m, {
      center, zoom: 13.2, pitch: 55,
      bearing: spotBearing(spot.lon, spot.lat),
      offset: [0, Math.round(H / 10)],
    });
    flowPaused = false;
    startFlow();
    if (REDUCED) setTimeout(() => drawStaticFlow(true), 60);
  }
  function exitSpotView(instant) {
    if (!spotCam) return;
    const m = window.__socalMap, saved = spotCam.saved;
    spotCam.labels.forEach(mk => mk.remove());
    spotCam = null;
    document.body.classList.remove("spotview-on");
    const card = $("#spotview-card"); if (card) card.hidden = true;
    if (flowCtx && flowCanvas) flowCtx.clearRect(0, 0, flowCanvas.width, flowCanvas.height);
    if (m) camEase(m, { ...saved, offset: [0, 0] }, instant);
    if (sheetName || previewData) document.body.classList.add("sheet-open");
    syncFlow();
  }
  function toggleFav(name) {
    // Starring a searched break saves it too: only saved breaks load
    // their verdict, and a posted break must not sit there unread.
    if (previewData && previewData.spot.name === name && !favs.includes(name)) { savePreview(); return; }
    favs = favs.includes(name) ? favs.filter(f => f !== name) : [...favs, name];
    try { localStorage.setItem("socal-favs", JSON.stringify(favs)); } catch (e) { }
    if (lastAll) paintSpots(lastAll); else { renderSheet(); renderHomeStrip(); }
  }
  // ---------------- home strip: the answer with no tap ---------------
  // A glass strip docked above the lever (persona panel fixes 3-4).
  // With favorites it lists them (name, verdict, size, water state);
  // without, it shows the best spot for the selected hour. Either way
  // the cold open answers the question most people brought, and the
  // map opens framed on the coast (or on the favorites) instead of
  // inland. Tapping a chip opens that spot's sheet.
  let homeFramed = false;
  // Cold open exact camera (Kevin spec 2026-12-18): center
  // [-117.9335, 33.6025], zoom 15.1, bearing -35, pitch 60,
  // Balboa Peninsula diagonal down the right, ocean left.
  // jumpTo on first load overrides MapLibre init and any
  // URL-hash fallback; never animated, no snap back to pitch 0.
  // Fires once per session: flattening sticks, nothing
  // re-pitches. Tilt returns to bearing -35, pitch 60.
  const HOME_CAM = { center: [-117.9335, 33.6025], zoom: 15.1, bearing: -35, pitch: 60 };
  function frameHome() {
    const m = window.__socalMap;
    if (!m || homeFramed) return;
    homeFramed = true;
    try { m.jumpTo(HOME_CAM); } catch (err) { }
    buildTiltButton();
  }
  // One obvious action back to flat planning, and back to pitched.
  // Label follows live pitch, so the pitch gesture and the button
  // never disagree.
  function buildTiltButton() {
    if ($("#tiltbtn")) return;
    const m = window.__socalMap;
    const btn = document.createElement("button");
    btn.id = "tiltbtn"; btn.type = "button";
    document.body.appendChild(btn);
    // Mid-move, the tilt it is heading for: a second tap turns it back.
    const pitched = () => (camGoal && camGoal.pitch != null ? camGoal.pitch : m.getPitch()) > 10;
    const sync = () => {
      const to = pitched() ? "2D" : "3D"; // names the view a tap gives
      btn.textContent = to; btn.setAttribute("aria-label", `Switch to ${to} map`);
    };
    btn.onclick = () => {
      camEase(m, pitched() ? { pitch: 0, bearing: 0 } : { pitch: HOME_CAM.pitch, bearing: HOME_CAM.bearing });
      sync();
    };
    m.on("pitchend", sync); m.on("moveend", sync);
    sync();
  }
  function buildHomeStrip() {
    if ($("#homestrip")) return;
    const el = document.createElement("div");
    el.id = "homestrip";
    el.style.display = "none";
    el.innerHTML = '<div class="hs-row"></div>';
    // A tap opens the spot named when the finger landed, even if the
    // forecast moved on under it. The keyboard (detail 0) has no finger.
    let down = null;
    el.addEventListener("pointerdown", e => { const b = e.target.closest("[data-hs]"); down = b && b.dataset.hs; });
    el.addEventListener("click", e => { const b = e.target.closest("[data-hs]"); if (b) openSpotSheet(e.detail && down || b.dataset.hs); down = null; });
    document.body.appendChild(el);
    window.addEventListener("resize", positionHomeStrip);
    // The strip's dock is computed from the lever's rect, so any later
    // change in the lever's height (its content settling after data
    // loads) silently eats the gap. Track the lever's size and
    // re-dock whenever it changes.
    hsWatchLever();
  }
  // The lever is built by app.js at runtime and its content settles
  // in passes after the strip first docks, so watch the lever's DOM:
  // any change inside it re-docks the strip. (A ResizeObserver was
  // tried first and never re-fired here: the lever's content box
  // does not move when its content does.) The observer re-attaches
  // whenever positionHomeStrip sees a different lever node, and it
  // cannot loop: positionHomeStrip writes the strip's style, never
  // the lever's DOM.
  let hsMO = null, hsNode = null;
  function hsWatchLever() {
    const sc = $("#scrub");
    if (!sc || typeof MutationObserver === "undefined" || sc === hsNode) return;
    if (hsMO) hsMO.disconnect();
    hsNode = sc;
    hsMO = new MutationObserver(() => positionHomeStrip());
    hsMO.observe(sc, { childList: true, subtree: true, attributes: true, characterData: true });
  }
  function positionHomeStrip() {
    const el = $("#homestrip"), sc = $("#scrub");
    if (!el || !sc) return;
    hsWatchLever();
    if (sc.offsetHeight) {
      // offsetTop, not the drawn rect: the lever slides while the sheet
      // is open and nothing docked to it should follow.
      const base = window.innerHeight - sc.offsetTop + 18, hs = el.offsetHeight;
      el.style.bottom = base + "px";
      // The check-in card arrives late, so it stacks above the strip:
      // the chips under the thumb never move for it.
      let up = base + (hs ? hs + 6 : 0);
      const cic = $("#cicard");
      if (cic && cic.style.display !== "none") {
        cic.style.bottom = up + "px";
        if (!cic.classList.contains("cic-out")) up += cic.offsetHeight + 8;
      }
      // Phones: the map credit and scale sit above the stack, not under it.
      document.documentElement.style.setProperty("--ctl-bottom", up + "px");
    }
  }
  function capWord(x, when) {
    if (!x.cap || !(when < x.cap.until)) return "";
    if (capIs(x.cap, "county")) return "county posted";
    if (capIs(x.cap, "dirty")) return "dirty water";
    return "rain runoff";
  }
  // No usable rain reading for this spot: the feed failed, or its gauge
  // published no windows. The verdict then stands on waves and wind
  // alone, so every place that prints it says so (and noRainCap keeps
  // it off "Good to go"). Rain already fallen stops mattering 72 h
  // out, so later forecast hours stay quiet.
  function rainMissing(x, when) {
    return !!(x.runoff && x.runoff.state === "unknown" && !capWord(x, when) && when - Date.now() < 72 * 3600000);
  }
  // Why it is a "Skip it" when the water is not the reason. Water always
  // comes first (capWord). v is the call being shown, x its spot.
  const skipWord = (x, v, when) => (v.verdict === "Skip it" && v.skip && !capWord(x, when) ? v.skip : "");
  // Data the call had to do without. A missing wind reading is said, but
  // it does not lower the call (Kevin's call, Dec 30, 2026).
  const windMissing = v => !v.wind && v.verdict !== "No data" && v.verdict !== "Loading";
  function gapNote(x, v, when) {
    const rain = rainMissing(x, when), wind = windMissing(v) && !capWord(x, when);
    return rain && wind ? "No rain or wind data" : rain ? "No rain data" : wind ? "No wind data" : "";
  }
  // A chip has room for one name: "Blackies / Newport Pier" goes by its
  // first, the card has both. Names up to 20 letters widen the chip
  // rather than lose their end; longer ones still shorten.
  const chipName = n => n.split(" / ")[0];
  const fit = n => chipName(n).length <= 20 ? " fit" : "";
  // Side by side, an unseen copy of the longest usual line holds each
  // chip's width from the first paint, so the data landing or the hour
  // changing never slides a neighbor out from under a finger.
  const chipRoom = (many, noRain) => many ? `<span class="hs-room" aria-hidden="true"><span class="hs-dot"></span>Pick your window${noRain ? " · No rain data" : ""} · 8.5 ft</span>` : "";
  const waitChip = (n, many) => `<button type="button" class="hs-chip wait${fit(n)}" data-hs="${esc(n)}"><span class="hs-l1">★ ${esc(chipName(n))}</span><span class="hs-l2">Loading…</span>${chipRoom(many)}</button>`;
  // Chips are updated in place: a repaint must not swap one out from
  // under a finger, or send a swiped row back to its start.
  function setChips(el, chips) {
    const row = $(".hs-row", el);
    chips.forEach((html, i) => {
      const old = row.children[i];
      if (old && old._html === html) return;
      const t = document.createElement("template"); t.innerHTML = html;
      const chip = t.content.firstElementChild;
      if (old && old.tagName === chip.tagName) {
        old.className = chip.className;
        if (chip.dataset.hs) old.dataset.hs = chip.dataset.hs;
        old.innerHTML = chip.innerHTML; old._html = html;
      } else {
        chip._html = html;
        if (old) old.replaceWith(chip); else row.appendChild(chip);
      }
    });
    while (row.children.length > chips.length) row.lastElementChild.remove();
  }
  function renderHomeStrip() {
    buildHomeStrip();
    const el = $("#homestrip"); if (!el) return;
    if (!lastAll || !lastAll.length) {
      // Same chips, same height, before the first load lands, so the map
      // credit above it settles once. A favorite opens its loading card.
      const known = favs.filter(n => allSpots().some(s => s.name === n));
      const chips = known.map(n => waitChip(n, known.length > 1)); // or, with none saved, the best spot
      setChips(el, chips.length ? chips : [`<div class="hs-chip wait"><span class="hs-l1">Best spot right now</span><span class="hs-l2">Loading…</span></div>`]);
      el.style.display = "";
      positionHomeStrip();
      return;
    }
    const when = selIdx == null ? new Date() : selDate();
    const view = x => {
      const v = selIdx != null ? hourView(x, selIdx) : null;
      return { cls: v ? v.cls : x.cls, verdict: v ? v.verdict : x.verdict, tot: v ? v.tot : x.totalFt, score: v ? v.score : x.score, wind: (v || x).wind, skip: (v || x).skip };
    };
    // Two or more: the water temperature stays on the cards, so the
    // next chip's verdict fits beside the first on a phone.
    const many = favs.length > 1;
    const chip = x => {
      const v = view(x);
      const cw = capWord(x, when), sk = skipWord(x, v, when), gap = gapNote(x, v, when);
      // When the water cap is the story, it leads the line and the
      // size drops off (audit H-1): the cap reason used to be the
      // part the ellipsis cut.
      const l2 = cw
        ? `<span class="hs-dot ${v.cls}"></span>${esc(cw.charAt(0).toUpperCase() + cw.slice(1))} · ${esc(v.verdict)}`
        : `<span class="hs-dot ${v.cls}"></span>${sk ? sk + " · " : ""}${esc(v.verdict)}${gap ? " · " + gap : ""}${v.tot == null ? "" : " · " + fmtFt(v.tot) + " ft"}${many || x.buoyWtmp == null || gap ? "" : " · " + Math.round(x.buoyWtmp) + "°"}`;
      return `<button type="button" class="hs-chip${fit(x.spot.name)}" data-hs="${esc(x.spot.name)}"><span class="hs-l1">${favs.includes(x.spot.name) ? "★ " : ""}${esc(chipName(x.spot.name))}</span><span class="hs-l2">${l2}</span>${chipRoom(many, rainMissing(x, new Date()))}</button>`;
    };
    const favData = favs.map(n => lastAll.find(x => x.spot.name === n)).filter(Boolean);
    let chips;
    // Just saved, its data still on the way.
    const waiting = favs.filter(n => !lastAll.some(x => x.spot.name === n) && allSpots().some(s => s.name === n));
    if (favData.length || waiting.length) {
      chips = favData.map(chip).concat(waiting.map(n => waitChip(n, many)));
    } else {
      const best = [...lastAll].sort((a, b) => view(b).score - view(a).score)[0];
      chips = [chip(best)];
    }
    setChips(el, chips);
    el.style.display = "";
    positionHomeStrip();
    maybeShowCiCard();
  }
  // County status (OC Health postings) for every break, from our own
  // server's /api/county. The server matches each posting to its breaks
  // (_county_breaks in coast.py) and sends the county's own words; the
  // OUTLETS names are a second check on the page text. Creek and
  // river-mouth spots always show a county line. The others show one
  // when they are posted or when the page could not be read.
  let countyPromise = null, countyDoc = null;
  function fetchCounty() {
    if (!window.SOCAL_API) return Promise.resolve(null);
    if (!countyPromise) countyPromise = fetch(window.SOCAL_API + "/api/county").then(r => (r.ok ? r.json() : null)).catch(() => null);
    return countyPromise;
  }
  // How often the county had a break posted, counted from our own morning
  // archive (server/county_history.py). Only breaks that were posted at
  // least once are in the file, and only they get the line: "0 of 26"
  // would read as an all-clear. History, never a water call.
  let countyHist = null, histPromise = null;
  function fetchCountyHist() {
    if (!histPromise) histPromise = fetch("county-history.json").then(r => (r.ok ? r.json() : null)).catch(() => null).then(h => { countyHist = h && h.v === 1 ? h : null; });
    return histPromise;
  }
  fetchCountyHist(); // small and first, so even a card opened while loading has room for it
  function historyLine(spot) {
    const h = countyHist, n = h && h.breaks && h.breaks[SPOTS.some(c => c.name === spot.name) ? spot.name : libraryName(spot)];
    if (!n || !(h.read > 0)) return "";
    const day = d => new Date(d + "T12:00:00Z"), far = day(h.last) - day(h.first) > 300 * 86400000;
    const f = d => ptStr(day(d), { month: "short", day: "numeric", ...(far ? { year: "numeric" } : {}) });
    const mornings = k => `${k} morning${k === 1 ? "" : "s"}`;
    return `<div class="w-line w-hist">County history: posted on ${n} of the ${mornings(h.read)} we could read, ${f(h.first)} to ${f(h.last)}.${h.unread ? ` ${mornings(h.unread)} unread.` : ""} Not every beach is sampled.</div>`;
  }
  // A spot the user dropped takes the break it sits on.
  function libraryName(spot) {
    if (OUTLETS[spot.name] || SPOT_LIBRARY.some(b => b.name === spot.name)) return spot.name;
    const km = b => Math.hypot((b.lat - spot.lat) * 111, (b.lon - spot.lon) * 92);
    const near = SPOT_LIBRARY.filter(b => km(b) < 0.6).sort((a, b) => km(a) - km(b))[0];
    return near ? near.name : spot.name;
  }
  // The postings at a spot: null when there are none, else a list of the
  // county's words (empty when only the page text named the place). A
  // spot the user dropped takes the break it sits on.
  function countyWords(c, spot) {
    if (!c || !c.ok) return null;
    const all = c.breaks || {}, o = OUTLETS[spot.name];
    if (all[spot.name]) return all[spot.name];
    if (o) return o.match.some(m => (c.postings || "").toLowerCase().includes(m)) ? [] : null;
    return all[libraryName(spot)] || null;
  }
  function fillCountyLines(root) {
    const els = $$("[data-county]", root || document);
    if (!els.length) return;
    fetchCounty().then(c => {
      for (const el of els) {
        const spot = { name: el.dataset.county, lat: +el.dataset.lat, lon: +el.dataset.lon };
        const link = ` <a href="https://ocbeachinfo.com" target="_blank" rel="noopener">ocbeachinfo.com</a>`;
        const words = countyWords(c, spot);
        el.hidden = !!(c && c.ok) && !words && !OUTLETS[spot.name];
        if (!c || !c.ok) el.innerHTML = `County status unavailable.${link}`;
        else if (words) {
          el.classList.add("posted");
          el.innerHTML = `<b>County posted.</b>${words.map(w => ` ${esc(w)}.`).join("")}${link}`;
        } else el.innerHTML = `Not county-posted.${link}`;
      }
    });
  }
  async function refreshCountyPosted() {
    // What the county has posted, for the verdict cap. Bounded wait: a
    // slow county endpoint never blocks the app; the cap just falls
    // back to the runoff state alone. The history comes along so the card
    // has its line from the start and does not grow later.
    const soon = p => Promise.race([p, new Promise(r => setTimeout(() => r(null), 2500))]);
    [countyDoc] = await Promise.all([soon(fetchCounty()), soon(fetchCountyHist())]);
  }
  // Verdict feedback: one tap per spot per hour the verdict describes.
  // Kept on the device (localStorage "socal-feedback") in the exact
  // shape the server endpoint accepts, and POSTed too; the server
  // stores it only when configured (see server/api/feedback.py).
  // Anonymous: a random device id, spot and hour only.
  const FB_KEY = "socal-feedback";
  function fbBucket() { const t = selIdx != null ? selDate() : new Date(); if (selIdx == null) t.setMinutes(0, 0, 0); return t.toISOString(); }
  function fbLoad() { try { return JSON.parse(localStorage.getItem(FB_KEY)) || []; } catch (e) { return []; } }
  function fbExisting(spot, bucket) { return fbLoad().find(r => r.spot === spot && r.bucket === bucket) || null; }
  function fbDevice() {
    try { let id = localStorage.getItem("socal-device"); if (!id) { id = Math.random().toString(36).slice(2) + Date.now().toString(36); localStorage.setItem("socal-device", id); } return id; } catch (e) { return "anon"; }
  }
  function fbRate(spot, bucket, rating, snap) {
    const list = fbLoad().filter(r => !(r.spot === spot && r.bucket === bucket));
    const rec = Object.assign({ v: 1, ts: new Date().toISOString(), device: fbDevice(), spot, bucket, rating }, snap || {});
    list.push(rec);
    try { localStorage.setItem(FB_KEY, JSON.stringify(list.slice(-500))); } catch (e) { }
    if (window.SOCAL_API) { try { fetch(window.SOCAL_API + "/api/feedback", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(rec), keepalive: true }).catch(() => { }); } catch (e) { } }
    return rec;
  }
  // ---------------- post-session check-in + logbook ----------------
  // Spec: research/checkin-build-spec.md. The logbook lives on the
  // device (localStorage "socal-logbook"); records also POST to
  // /api/checkin, which stores them only when configured, like
  // feedback. One check-in per break per local day; saving again edits.
  // Nothing from the logbook is ever displayed publicly, and water
  // answers are graded model input, never a displayed verdict.
  const CI_KEY = "socal-logbook";
  const SIZE_BANDS = [
    { label: "Flat to ankle", feet: "under 1 ft" },
    { label: "Knee to waist", feet: "about 1 to 3 ft" },
    { label: "Waist to chest", feet: "about 3 to 4 ft" },
    { label: "Chest to head", feet: "about 4 to 6 ft" },
    { label: "Overhead and up", feet: "6 ft and up" },
  ];
  const WATER_OPTS = [
    { v: "normal", label: "Looked normal" },
    { v: "clear", label: "Clear" },
    { v: "murky", label: "Murky or foamy" },
    { v: "smell", label: "Smelled bad" },
    { v: "trash", label: "Trash in the water" },
  ];
  const RATING_WORDS = { better: "Better than that", right: "About right", worse: "Worse than that" };
  function ciLocalDate(dt) { return ptYmd(dt || Date.now()); } // the break's day, not the phone's
  function ciLoad() { try { return JSON.parse(localStorage.getItem(CI_KEY)) || []; } catch (e) { return []; } }
  function ciTodayRec(spot) { const today = ciLocalDate(); return ciLoad().find(r => r.spot === spot && r.date === today) || null; }
  function ciBandOf(ft) { return ft < 1 ? 0 : ft < 3 ? 1 : ft < 4 ? 2 : ft < 6 ? 3 : 4; }
  function ciPost(rec) {
    if (window.SOCAL_API) { try { fetch(window.SOCAL_API + "/api/checkin", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(rec), keepalive: true }).catch(() => { }); } catch (e) { } }
  }
  function ciCount(k) {
    if (window.SOCAL_API) { try { fetch(window.SOCAL_API + "/api/count", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ k }), keepalive: true }).catch(() => { }); } catch (e) { } }
  }
  function ciSave(rec) {
    const list = ciLoad().filter(r => !(r.spot === rec.spot && r.date === rec.date));
    list.push(rec);
    try { localStorage.setItem(CI_KEY, JSON.stringify(list.slice(-500))); } catch (e) { }
    ciPost(rec);
    return rec;
  }
  function ciInstruments(d) {
    const inst = {};
    // An old reading is not what the water was doing: leave the buoy out.
    if (d.buoyWvht != null && !d.buoyOld) inst.buoy_ft = Math.round(d.buoyWvht * 100) / 100;
    if (d.period != null && !d.buoyOld) inst.buoy_period_s = Math.round(d.period);
    if (d.mop && d.mop.hs_m != null) inst.mop_ft = Math.round(d.mop.hs_m * 3.28084 * 100) / 100;
    return Object.keys(inst).length ? inst : null;
  }
  function spotView(d) {
    // Everything a card shows, for the current selection: live (buoy-fed)
    // when selIdx is null, the forecast hour otherwise.
    if (selIdx != null && d.verdict !== "Loading") {
      const fc = hourView(d, selIdx);
      const dayIdx = Math.floor(selIdx / 24), hour = selIdx % 24;
      const tl = dayTimeline(d, dayIdx);
      const nt = tideNextAt(selDate());
      return {
        big: fc.tot, subSwell: fc.sw, subWw: fc.ww, per: fc.per, dirTxt: fc.sd != null ? ` ${compass(fc.sd)}` : "",
        windTxt: fc.wind ? `${Math.round(fc.wind.mph)} mph ${compass(fc.wind.dir)} (${fc.wind.label.toLowerCase()})` : windMissing(fc) ? "No data" : "—",
        tideTxt: nt ? `${nt.kind} ${nt.ft.toFixed(1)} ft · ${ptStr(nt.when, { hour: "numeric", minute: "2-digit" })}` : "No data",
        verdict: fc.verdict, cls: fc.cls, skip: skipWord(d, fc, selDate()), why: fc.capped || fc.verdict === "No data" ? fc.why.slice(0, 1) : [], source: "Offshore model (forecast)", from: `Forecast · ${selLabel()}`,
        timeline: tl, bestWin: tl ? bestWinFor(tl, dayIdx === 0) : null, selHour: hour,
        dialS: fc.sd != null ? { deg: (fc.sd + 180) % 360, ft: fc.sw } : null,
        dialW: fc.wind ? { deg: (fc.wind.dir + 180) % 360, mph: fc.wind.mph, label: fc.wind.label } : null,
      };
    }
    return {
      big: d.totalFt, subSwell: d.swellFt, subWw: d.windwaveFt, per: d.period,
      buoyOld: d.buoyOld,
      stale: !!(!d.buoyOld && d.buoyObs && Date.now() - new Date(d.buoyObs).getTime() > BUOY_MAX_AGE_H * 3600000),
      dirTxt: d.swellDirLabel ? ` ${esc(d.swellDirLabel)}` : (d.swellDir != null ? ` ${compass(d.swellDir)}` : ""),
      windTxt: d.wind ? `${Math.round(d.wind.mph)} mph ${compass(d.wind.dir)} (${d.wind.label.toLowerCase()})` : windMissing(d) ? "No data" : "—",
      tideTxt: d.tide ? `${d.tide.kind} ${d.tide.ft.toFixed(1)} ft · ${ptStr(d.tide.when, { hour: "numeric", minute: "2-digit" })}` : d.verdict === "Loading" ? "—" : "No data",
      verdict: d.verdict, cls: d.cls, skip: skipWord(d, d, new Date()), why: (d.cap && Date.now() < d.cap.until.getTime()) || d.verdict === "No data" ? d.why.slice(0, 1) : [], source: d.source,
      // Now is measured and the bars are forecast, so the two can differ
      // for the same hour: the card says which one it is showing.
      from: d.verdict === "Loading" || d.totalFt == null ? "Now" : d.buoyObs && !d.buoyOld ? "Offshore buoy now" : "Offshore model now",
      timeline: d.timeline, bestWin: d.bestWin, selHour: ptParts(Date.now()).h,
      dialS: d.swellDir != null ? { deg: (d.swellDir + 180) % 360, ft: d.swellFt } : (degFromLabel(d.swellDirLabel) != null ? { deg: (degFromLabel(d.swellDirLabel) + 180) % 360, ft: d.swellFt } : null),
      dialW: d.wind ? { deg: (d.wind.dir + 180) % 360, mph: d.wind.mph, label: d.wind.label } : null,
    };
  }
  function dialSVG(view) {
    // One glance: where the swell is heading (blue) and where the wind
    // is blowing (neutral, dashed by kind: solid offshore, dashed
    // onshore, dotted cross-shore). The wind arrow stays off the
    // verdict palette (audit D-1: its green/red collided with the
    // pill on the same card). Arrows point the way the water and air
    // actually move; length grows with size.
    if (view.verdict === "Loading") return '<svg class="dial" viewBox="0 -7 46 53" aria-hidden="true"><circle cx="23" cy="23" r="20.5" class="dial-r"/></svg>';
    if (!view.dialS && !view.dialW) return "";
    const arrow = (a, color, maxLen, dash) => {
      if (!a) return "";
      const len = Math.max(6, Math.min(maxLen, a.len));
      return `<g transform="rotate(${a.deg} 23 23)"><line x1="23" y1="23" x2="23" y2="${23 - len}" stroke="${color}" stroke-width="2" stroke-linecap="round"${dash ? ` stroke-dasharray="${dash}"` : ""}/><path d="M23 ${23 - len - 4} l-3.4 6 h6.8 z" fill="${color}"/></g>`;
    };
    const s = view.dialS ? { deg: view.dialS.deg, len: 6 + Math.min(view.dialS.ft || 0, 12) * 0.95 } : null;
    const wdash = !view.dialW ? "" : view.dialW.label === "Onshore" ? "3.5 2.5" : view.dialW.label === "Cross-shore" ? "1.5 2.4" : "";
    const w = view.dialW ? { deg: view.dialW.deg, len: 6 + view.dialW.mph * 0.5 } : null;
    return `<svg class="dial" viewBox="0 -7 46 53" role="img" aria-label="Swell and wind directions. Arrows show where each is heading. Wind: solid line offshore, dashed onshore, dotted cross-shore."><circle cx="23" cy="23" r="20.5" class="dial-r"/><text x="23" y="0" class="dial-n">N</text>${arrow(w, "var(--text-2)", 15, wdash)}${arrow(s, "#4db2ff", 17)}<circle cx="23" cy="23" r="1.8" class="dial-c"/></svg>`;
  }
  function renderSpot(d, isNearest, view, inSheet) {
    // The headline is the scored number: total height at the break
    // (audit C-1). The swell component and wind waves ride as the
    // subline, labeled, so the big number and the verdict agree.
    const swell = fmtFt(view.big);
    // Still loading: the same rows as the finished card, empty, so the
    // data fills them in place. Listed breaks also get the nearshore
    // column and the wave tile; the five main spots a water temperature.
    const wait = d.verdict === "Loading", named = L => L.some(x => x.name === d.spot.name);
    const core = named(SPOTS), model = core || named(SPOT_LIBRARY);
    const subBits = wait ? ["&nbsp;", "&nbsp;"] : [];
    if (view.subSwell != null) subBits.push(`${fmtFt(view.subSwell)} ft swell${view.per ? ` @ ${Math.round(view.per)}s` : ""}${view.dirTxt}`);
    else if (view.per) subBits.push(`@ ${Math.round(view.per)}s${view.dirTxt}`);
    if (view.subWw != null && view.subWw >= 0.5) subBits.push(`${fmtFt(view.subWw)} ft wind waves`);
    const subLine = subBits.length ? ` <small>${subBits.map(b => `<span>${b}</span>`).join(" ")}</small>` : "";
    const tideTxt = view.tideTxt;
    const windTxt = view.windTxt;
    // Water temperature: the buoy's own WTMP is the live source (the
    // NWS zone text carried it until Dec 2026, when the SRF dropped
    // the field; the NWS line stays as a fallback if it returns).
    const temp = d.buoyWtmp != null ? `${Math.round(d.buoyWtmp)}°`
      : nwsCache && nwsCache.temp && nwsTempPlausible(nwsCache.temp) ? esc(nwsCache.temp.replace(/ degrees/i, "°")) : wait && core ? "—" : "";
    const distTxt = userPos ? `<span>Distance <b>${distMi(userPos.lat, userPos.lon, d.spot.lat, d.spot.lon).toFixed(1)} mi${isNearest ? " (nearest)" : ""}</b></span>` : "";
    // Water conditions: the rain story, told as what it means for getting
    // in. Runoff state, the rain behind it, and the water temperature.
    // While the water rule holds the verdict, the water block moves to
    // the top of the card and its reason is the headline, so a dirty
    // day never reads as a big-wave "Skip it".
    const waterLeads = !!(view.why.length && view.verdict !== "No data");
    let water = "";
    // The block never depends on the gauge having loaded: the county
    // posting, "Stay out", and the outlook must survive a dead rain
    // feed. Only the placeholder card (still loading) has no runoff.
    const rs = d.gauge && d.gauge.in ? runoffStatus(d.gauge.in) : d.runoff;
    if (rs) {
      const outlet = OUTLETS[d.spot.name] || null;
      let line;
      if (rs.state === "raining") line = "Raining. 72 h clock starts when rain stops.";
      else if (rs.state === "dirty") {
        const when = `${ptStr(rs.clears, { weekday: "short" })} ${ptStr(rs.clears, { hour: "numeric" })}`;
        line = outlet
          ? `Dirty water. Clock ends ${when}; county samples may run longer.`
          : waterLeads && capIs(d.cap, "from rain") ? `Until ${when}.` : `Dirty water until ${when}.`;
      } else if (rs.state === "unknown") line = `No rain data. Runoff unknown.${outlet ? "" : ` <a href="https://ocbeachinfo.com" target="_blank" rel="noopener">ocbeachinfo.com</a>`}`;
      else if (outlet) line = "Past 72 h. County samples decide.";
      // Silent when the outlook or a cap does flag the water. Rounded
      // down, so a total under the threshold never prints as 0.20.
      else line = waterLeads || (d.outlook && d.outlook.level !== "low") ? "" : `No runoff flag. ${(Math.floor(rs.g72 * 100 + 1e-6) / 100).toFixed(2)} in of rain in ${stormWindow(d.gauge.in)}, under the 0.20 in threshold.`;
      const county = `<div class="w-line county" data-county="${esc(d.spot.name)}" data-lat="${+d.spot.lat}" data-lon="${+d.spot.lon}"${outlet ? "" : " hidden"}>County: checking…</div>`;
      const stay = outlet && d.cap && Date.now() < d.cap.until.getTime() ? `<div class="w-line w-stay"><b>Stay out.</b></div>` : "";
      water = `<div class="water${waterLeads ? " lead" : ""}">${waterLeads ? `<div class="w-lead">${esc(view.why[0])}</div>` : `<div class="w-k">Water</div>`}${county}${stay}${line ? `<div class="w-line">${line}</div>` : ""}${outlookLine(d.outlook, d.cap)}${historyLine(d.spot)}</div>`;
    }
    let dayline = "";
    if (view.timeline) {
      const dayIdx = selIdx == null ? 0 : Math.floor(selIdx / 24);
      const cells = view.timeline.map(c => {
        const inWin = view.bestWin && c.h >= view.bestWin.start && c.h < view.bestWin.end;
        return `<button type="button" class="dl-c ${c.cls}${c.night ? " night" : ""}${inWin ? " win" : ""}${c.h === view.selHour ? " sel" : ""}" data-idx="${dayIdx * 24 + c.h}" style="--s:${Math.max(6, c.score)}" title="${hrLabel(c.h)} · score ${c.score}" aria-label="${hrLabel(c.h)}, score ${c.score}. Tap to see this hour."></button>`;
      }).join("");
      const dayWord = selIdx == null || Math.floor(selIdx / 24) === 0 ? "Today" : ptStr(selDate(), { weekday: "short" });
      let bestTxt;
      if (view.bestWin) {
        const n = ptParts(selIdx == null ? Date.now() : selDate()), mid = ptAt(n.y, n.m, n.d, view.bestWin.start + 1);
        const tm = tideAt(mid);
        const tideTxt = tm ? ` · tide ${tm.rising ? "rising" : "falling"}` : "";
        const winWord = view.bestWin.avg >= 45 ? "Best" : "Least bad";
        bestTxt = `${winWord} ${hrLabel(view.bestWin.start)} to ${hrLabel(view.bestWin.end)}${tideTxt}`;
      } else if (view.timeline.filter(c => !c.night).every(c => c.capped)) {
        // Every daylight hour is under the water cap (audit T-1): no
        // window exists, and the header says so instead of pointing
        // at the least bad capped hours.
        const r = capIs(d.cap, "county") ? "county posting" : capIs(d.cap, "outlook") ? "dirty water outlook" : "dirty water";
        bestTxt = `No window: ${r}`;
      } else bestTxt = "Best was earlier";
      // Every hour capped: the bars are one flat line, so they get no
      // room to rise.
      const flat = view.timeline.every(c => c.score <= 20);
      dayline = `<div class="dayline${flat ? " flat" : ""}"><div class="dl-head"><span>${dayWord} · forecast</span><span class="dl-best">${bestTxt}</span></div><div class="dl-strip">${cells}</div><div class="dl-hours"><span>5 AM</span><span>8 AM</span><span>11 AM</span><span>2 PM</span><span>5 PM</span><span>8 PM</span></div></div>`;
    }
    const fav = favs.includes(d.spot.name);
    let sv = "";
    if (inSheet && d.mop && d.mop.hs_m != null && d.mop.tp_s > 0 && d.mop.dp_deg != null) {
      sv = `<button type="button" class="sv-open" data-spotview="${esc(d.spot.name)}">Spot view</button>`;
    }
    let ci = "";
    if (inSheet) {
      const exCi = ciTodayRec(d.spot.name);
      // One row of actions. Remove sits at the far end, named, instead of
      // a bare × beside the star.
      const del = d.spot.custom ? `<button type="button" class="rm-spot" data-del="${esc(d.spot.name)}" aria-label="Remove ${esc(d.spot.name)}">Remove</button>` : "";
      ci = `<div class="cirow">${sv}<button type="button" class="ci-open" data-ci="${esc(d.spot.name)}">${exCi ? "Edit check-in" : "Check in"}</button>${exCi ? `<span class="ci-done">Checked in</span>` : ""}${del}</div>`;
    }
    return `<div class="spot${fav ? " fav" : ""}${wait ? " wait" : ""}">
      <div class="top">${inSheet ? "" : `<span class="name">${esc(d.spot.name)}</span>`}<span class="verdict ${view.cls}">${esc(view.verdict)}</span>${view.skip ? `<span class="v-why">${view.skip}</span>` : ""}<span class="top-r">${d.spot.custom && !inSheet ? `<button class="del" data-del="${esc(d.spot.name)}" aria-label="Remove ${esc(d.spot.name)}" title="Remove this spot">×</button>` : ""}<button class="star${fav ? " on" : ""}" data-fav="${esc(d.spot.name)}" aria-label="Save ${esc(d.spot.name)} as a favorite" title="Save as favorite">${fav ? "★" : "☆"}</button></span></div>
      ${waterLeads ? water : ""}
      <div class="sizes"><div class="sz">${inSheet ? `<div class="from">${esc(view.from)}</div>` : ""}<div class="big${view.stale ? " stale" : ""}">${swell} ft${subLine}</div></div>${wait && model ? MOP_WAIT : mopCol(d.mop)}</div>
      ${view.buoyOld ? `<div class="src-line stale-buoy">Last buoy reading ${ageTxt(d.buoyObs)}. Using the offshore model.</div>` : view.stale ? `<div class="src-line stale-buoy">Buoy reading is old: ${ageTxt(d.buoyObs)}</div>` : ""}
      <div class="cond">${dialSVG(view)}<div class="grid"><span>Wind <b>${windTxt}</b></span><span>Tide <b>${tideTxt}</b></span>${temp ? `<span>Water <b>${temp}</b></span>` : ""}${distTxt}</div></div>
      ${view.why.length && !(waterLeads && water) ? `<div class="why">${esc(view.why[0])}</div>` : ""}
      ${inSheet ? '<div class="nws-slot"></div>' : ""}
      ${dayline}
      ${waterLeads ? "" : water}
      ${inSheet && d.mop && d.mop.hs_m != null ? '<div data-meshtile></div>' : ""}
      ${wait ? `<div class="skel sk-day"></div><div class="skel sk-water"></div>${historyLine(d.spot)}${inSheet && model ? '<div class="skel sk-tile"></div>' : ""}<div class="skel sk-row"></div>` : ci}
    </div>`;
  }
  // The sheet's headline. "Best" is only said when one spot is ahead
  // and worth going to: spots on one buoy often tie, and naming the
  // first of a tie would be sort order dressed up as advice.
  // rows: [{ name, ft, per, score, verdict, word, skip, noRain, noWind }],
  // word = capWord, skip = skipWord.
  function headline(rows) {
    const h = headlineCall(rows), k = rows.filter(x => x.noRain).length;
    const gap = !k ? "" : k === rows.length ? "No rain data. Runoff unknown." : `No rain data at ${k} of ${rows.length} spots`;
    const w = rows.filter(x => x.noWind).length;
    const calm = !w ? "" : w === rows.length ? "No wind data" : `No wind data at ${w} of ${rows.length} spots`;
    return { ...h, s: [h.s, gap, calm].filter(Boolean).join(" · ") };
  }
  // "Big", or "Big at 3, windy at 2" when the spots differ.
  function skipCounts(rows) {
    const k = {};
    for (const x of rows) if (x.skip) k[x.skip] = (k[x.skip] || 0) + 1;
    const w = Object.keys(k).sort((a, b) => k[b] - k[a]);
    return w.length === 1 && k[w[0]] === rows.length ? w[0] : w.map((x, i) => `${i ? x.toLowerCase() : x} at ${k[x]}`).join(", ");
  }
  function headlineCall(rows) {
    const n = rows.length, known = rows.filter(x => x.verdict !== "No data");
    // Nothing to rank: no spot is "Best" without a reading.
    if (!known.length) return { t: "No surf data right now", s: "", one: null };
    const top = Math.max(...known.map(x => x.score));
    const lead = known.filter(x => x.score === top);
    const where = k => (k === n ? `all ${n} spots` : `${k} of ${n} spots`);
    if (n > 1 && rows.every(x => x.verdict === "Skip it")) {
      const wet = rows.filter(x => x.word), words = [...new Set(wet.map(x => x.word))];
      const w = words.length === 1 ? words[0] : "water flagged";
      return { t: `Skip it at ${where(n)}`, s: wet.length ? `${w.charAt(0).toUpperCase() + w.slice(1)}${wet.length < n ? ` at ${where(wet.length)}` : ""}` : skipCounts(rows), one: null };
    }
    if (lead.length > 1) return { t: `${lead[0].verdict} at ${where(lead.length)}`, s: lead.length < n ? lead.map(x => x.name).join(", ") : "", one: null };
    const b = lead[0];
    return { t: `Best: ${b.name} · ${b.ft == null ? "—" : fmtFt(b.ft)} ft${b.per ? ` @ ${Math.round(b.per)}s` : ""} · ${b.verdict}`, s: "", one: b.name };
  }
  function paintSpots(all) {
    const box = $("#spots"); if (!box) return;
    const sorted = [...all].sort((a, b) => (favs.includes(b.spot.name) - favs.includes(a.spot.name)) || (b.score - a.score));
    let nearest = null, nd = 1e9;
    if (userPos) for (const d of all) { const dd = distMi(userPos.lat, userPos.lon, d.spot.lat, d.spot.lon); if (dd < nd) { nd = dd; nearest = d.spot.name; } }
    if (all.length) {
      const byScore = [...all].sort((a, b) => b.score - a.score);
      recNames = new Set(byScore.filter((d, i) => i === 0 || d.score >= 60).map(d => d.spot.name));
      // Pins take the selected hour's score and color, exactly like
      // the sheet and the home strip (persona panel fix 5). Live when
      // the lever is at Now.
      scoreByName = {};
      for (const d of all) {
        const v = selIdx != null ? hourView(d, selIdx) : null;
        scoreByName[d.spot.name] = v ? { score: v.score, cls: v.cls } : { score: d.score, cls: d.cls };
      }
    }
    updateChip(all); renderSheet(); renderTide(); renderHomeStrip(); paintPins();
    // The rest fills the Surf tab, which is hidden. Building it on every
    // lever step cost more than everything else; opening the tab paints it.
    if (!box.offsetParent) return;
    box.innerHTML = sorted.map((d, i) => `<div style="animation-delay:${i * 45}ms" class="spot-wrap">${renderSpot(d, d.spot.name === nearest, spotView(d))}</div>`).join("");
    fillCountyLines(box);
    $$("[data-fav]", box).forEach(b => b.onclick = () => toggleFav(b.dataset.fav));
    $$("[data-del]", box).forEach(b => b.onclick = () => removeCustomSpot(b.dataset.del));
    const g = $("#glance");
    if (g && all.length && selIdx != null) {
      const when = selDate();
      const rows = all.map(d => ({ d, fc: scoreForHour(d, selIdx) })).filter(x => x.fc)
        .map(({ d, fc }) => ({ d, name: d.spot.name, ft: fc.tot, per: fc.per, score: fc.score, verdict: fc.verdict, word: capWord(d, when), skip: skipWord(d, fc, when), noRain: rainMissing(d, when), noWind: windMissing(fc) && !capWord(d, when) }));
      if (!rows.length) g.innerHTML = ""; // every spot has a hole at this hour
      else {
        const h = headline(rows), one = h.one && rows.find(x => x.name === h.one).d;
        const tl = one ? dayTimeline(one, Math.floor(selIdx / 24)) : null;
        const bw2 = tl ? bestWinFor(tl, Math.floor(selIdx / 24) === 0) : null;
        g.innerHTML = `<div class="glance-card"><div class="g-k">${esc(selLabel())}</div><div class="g-v">${esc(h.t)}</div>${h.s ? `<div class="g-s">${esc(h.s)}</div>` : ""}${bw2 ? `<div class="g-s">Best ${hrLabel(bw2.start)} to ${hrLabel(bw2.end)}</div>` : ""}</div>`;
      }
    } else if (g && all.length) {
      const now = new Date();
      const h = headline(all.map(d => ({ name: d.spot.name, ft: d.totalFt, per: d.period, score: d.score, verdict: d.verdict, word: capWord(d, now), skip: skipWord(d, d, now), noRain: rainMissing(d, now), noWind: windMissing(d) && !capWord(d, now) })));
      const near = userPos ? [...all].sort((a, b) => distMi(userPos.lat, userPos.lon, a.spot.lat, a.spot.lon) - distMi(userPos.lat, userPos.lon, b.spot.lat, b.spot.lon))[0] : null;
      const one = h.one && all.find(d => d.spot.name === h.one);
      const bwTxt = one && one.bestWin ? `<div class="g-s">Best ${hrLabel(one.bestWin.start)} to ${hrLabel(one.bestWin.end)}</div>` : "";
      g.innerHTML = `<div class="glance-card"><div class="g-v">${esc(h.t)}</div>${h.s ? `<div class="g-s">${esc(h.s)}</div>` : ""}${near ? `<div class="g-s">Nearest: ${esc(near.spot.name)} · ${distMi(userPos.lat, userPos.lon, near.spot.lat, near.spot.lon).toFixed(1)} mi</div>` : ""}${bwTxt}</div>`;
    }
  }
  // Re-entrancy guard: a second loadSurf while one is running used to
  // race it and could drop a just-added spot. Now it queues one rerun.
  let surfInFlight = false, surfQueued = false, pageListenersOn = false;
  async function loadSurf() {
    if (surfInFlight) { surfQueued = true; return; }
    surfInFlight = true;
    try { await loadSurfInner(); }
    finally { surfInFlight = false; if (surfQueued) { surfQueued = false; loadSurf(); } }
  }
  async function loadSurfInner() {
    const box = $("#spots"); if (!box) return;
    if (!pageListenersOn) {
      pageListenersOn = true;
      // Modern dialog behavior: Escape closes the topmost layer.
      document.addEventListener("keydown", e => {
        if (e.key !== "Escape") return;
        const wrap = $("#so-inwrap");
        if (wrap && !wrap.hidden) { closeSearch(true); return; }
        if (spotCam) { exitSpotView(); return; }
        if (document.body.classList.contains("sheet-open")) { closeSheet(); return; }
        if (drawerOpen()) { closeDrawer(); $("#btn-panel").focus({ preventScroll: true }); }
      });
      // Day-timeline cells are buttons: tapping an hour moves the lever
      // to it, so the card shows that hour's call (panel fix: the bars
      // carried no detail and did nothing on tap).
      document.addEventListener("click", e => {
        const c = e.target.closest && e.target.closest(".dl-c");
        if (!c || c.dataset.idx == null) return;
        stopPlay();
        selIdx = +c.dataset.idx;
        const r = $("#sc-range"); if (r) r.value = selIdx;
        syncScrub();
        holdHours(() => { if (lastAll) paintSpots(lastAll); });
      });
    }
    // Offline shell: register the service worker (progressive
    // enhancement) with update hardening so an installed PWA
    // picks up a new shell promptly instead of running the
    // stale one after swipe-close/reopen (Kevin 2026-12-18:
    // old buoy arrows persisted after the fix deployed).
    // updateViaCache "none" bypasses the HTTP cache for sw.js;
    // registration.update() on load and on return to visible;
    // controllerchange reloads once (timestamp guard in
    // sessionStorage prevents a reload loop, and first install
    // with no prior controller never reloads).
    if ("serviceWorker" in navigator) {
      try {
        const hadController = !!navigator.serviceWorker.controller;
        let swReloading = false;
        navigator.serviceWorker.addEventListener("controllerchange", () => {
          if (!hadController || swReloading) return;
          try {
            const last = +(sessionStorage.getItem("socal-sw-reload") || 0);
            if (Date.now() - last < 60000) return;
            sessionStorage.setItem("socal-sw-reload", String(Date.now()));
          } catch (e) { }
          swReloading = true;
          // Mid-intro, it stays up until this page goes (the reload can take
          // a second to land) and the next page picks it up right there.
          introHold = true;
          addEventListener("pagehide", () => { const at = introAt(); if (at) try { sessionStorage.setItem("socal-intro-at", String(Math.round(at))); } catch (e) { } });
          location.reload();
        });
        navigator.serviceWorker.register("sw.js", { updateViaCache: "none" })
          .then(reg => {
            const check = () => { try { reg.update(); } catch (e) { } };
            check();
            document.addEventListener("visibilitychange", () => {
              if (!document.hidden) check();
            });
          })
          .catch(() => { });
      } catch (e) { }
    }
    addSpotUI(); scrubUI();
    if (!lastAll) renderHomeStrip();
    loadNWS().then(paintNWS);
    if (!serverTried) { serverTried = true; serverSpots = await loadServerSpots(); }
    await refreshCountyPosted();
    await Promise.race([fetchOutlooks(), new Promise(r => setTimeout(r, 2500))]);
    await Promise.race([fetchMop(), new Promise(r => setTimeout(r, 2500))]);
    try {
      const all = await Promise.all(allSpots().map(loadSpot));
      lastAll = all;
      paintSpots(all);
    } catch (e) {
      box.innerHTML = `<p class="muted" style="font-size:12.5px">Surf data could not load. Check your connection and reopen.</p>`;
      surfLoaded = false;
    }
  }
  setInterval(() => { if (!document.hidden) { gaugesCache = null; tideCache = null; nwsCache = null; serverTried = false; outlookPromise = null; countyPromise = null; mopPromise = null; loadSurf(); } }, 30 * 60 * 1000);

  // ---------------- map-first chrome: chip, spot sheet, search -------
  // The map is the product now. Dots open a spot sheet with the full
  // card; a chip over the map answers "where is best"; search finds a
  // place, previews it scored, and saves it from the same sheet. The
  // old Surf tab is retired (its button is hidden, its blocks moved
  // into the sheet); the drawer keeps Layers and Sources only.
  let sheetName = null, previewData = null, autoOpened = false;
  // The sheet's fixed top bar: the spot you tapped, or the form's name.
  const sheetTitle = t => { const h = $(".sheet-t"); if (h) h.textContent = t; };
  // The county-wide headline sits with the All spots list. NWS lines ride
  // inside the spot's card (renderSheet), so they are parked here before
  // any redraw of the card would throw them away.
  function moveTop() {
    const top = $("#sheet-top"); if (!top) return;
    for (const id of ["#glance", "#nws"]) { const n = $(id); if (n) top.appendChild(n); }
  }
  function buildChrome() {
    if (!$("#sheet")) {
      const scrim = document.createElement("div");
      scrim.id = "sheet-scrim";
      scrim.onclick = () => closeSheet();
      document.body.appendChild(scrim);
      const el = document.createElement("section");
      el.id = "sheet";
      el.innerHTML = `<div class="sheet-head"><div class="sheet-handle"></div><h2 class="sheet-t"></h2><button class="sheet-x" type="button" aria-label="Close">×</button></div><div id="sheet-body"><div id="sheet-card"></div><div id="sheet-save"></div><div id="sheet-top"></div><div id="sheet-all"></div></div>`;
      document.body.appendChild(el);
      $(".sheet-x", el).onclick = () => closeSheet();
      // Replaying, a press on the card would land on a redrawn button.
      el.addEventListener("pointerdown", () => { if (playTimer) stopPlay(); });
      buildSheetSurface(el);
    }
    if (!$("#maplegend")) {
      const lg = document.createElement("div");
      lg.id = "maplegend"; lg.hidden = true;
      lg.innerHTML = `<div class="lg-row" data-lg="crest"><span class="lg-sw crest"></span><span class="lg-name">Surface</span> <em>loading…</em></div><div class="lg-row" data-lg="wind"><span class="lg-sw wind"></span>Wind</div>`;
      document.body.appendChild(lg);
    }
    if (!$("#searchfield")) {
      const sf = document.createElement("button");
      sf.id = "searchfield"; sf.type = "button";
      sf.setAttribute("aria-label", "Search spots");
      sf.innerHTML = `<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.4"/><line x1="15.5" y1="15.5" x2="21" y2="21" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg><span>Search spots</span>`;
      sf.onclick = () => openSearch();
      document.body.appendChild(sf);
    }
    if (!$("#bestchip")) {
      const chip = document.createElement("button");
      chip.id = "bestchip"; chip.type = "button"; chip.hidden = true;
      document.body.appendChild(chip);
    }
    // In the page from the start, so the buttons beside it never slide.
    const sb = $("#btn-search"); if (sb) sb.onclick = () => openSearch();
    if (!$("#searchov")) {
      const ov = document.createElement("div");
      ov.id = "searchov"; ov.hidden = true;
      ov.innerHTML = `<div class="so-msg"></div><div class="so-results"></div>`;
      document.body.appendChild(ov);
    }
    if (!$("#so-inwrap")) {
      // The field lives inside the brand capsule: opening search morphs
      // the capsule into the field, results hang below it as a card.
      const wrap = document.createElement("div");
      wrap.id = "so-inwrap"; wrap.hidden = true;
      wrap.innerHTML = `<input class="so-in" type="text" placeholder="Beach or place" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="search"><button class="so-cancel" type="button">Cancel</button>`;
      const brand = $("#brand"); if (brand) brand.appendChild(wrap);
      $(".so-cancel", wrap).onclick = () => closeSearch(true);
      $(".so-in", wrap).addEventListener("keydown", e => { if (e.key === "Enter") runSearch(); });
    }
    moveTop();
  }
  // chipReadIdx / chipFadeUntil (motion audit finding 9): through the
  // whole crossfade (out 360 ms, swap, in 360 ms) a click opens the spot
  // that was fully shown before the fade began, the one the user read.
  let chipSpots = [], chipIdx = 0, chipTimer = null, chipReadIdx = 0, chipFadeUntil = 0;
  function chipText() {
    const c = chipSpots[chipIdx % chipSpots.length];
    return c ? `${esc(c.name)} · ${c.ft == null ? "—" : fmtFt(c.ft) + " ft"}${selIdx != null ? " · " + esc(selLabel()) : ""}` : "";
  }
  function updateChip(all) {
    const chip = $("#bestchip"); if (!chip || !all || !all.length) return;
    // Location + size only. The chip rotates through the spots, best
    // first, crossfading every few seconds; tapping opens whichever
    // spot is showing. (A scrolling ticker was the other option; the
    // rotation keeps the map calm.)
    // The chip follows the lever like everything else (audit H-2):
    // scrubbed, it shows the selected hour's total, labeled with the
    // hour; live, the measured total.
    chipSpots = [...all].map(d => {
      const fc = selIdx != null ? hourView(d, selIdx) : null;
      return { name: d.spot.name, ft: fc ? fc.tot : d.totalFt, score: fc ? fc.score : d.score };
    }).sort((a, b) => b.score - a.score);
    chipIdx = 0; chipReadIdx = 0; chipFadeUntil = 0;
    chip.textContent = chipText();
    chip.hidden = false;
    chip.onclick = () => { const i = Date.now() < chipFadeUntil ? chipReadIdx : chipIdx; const c = chipSpots[i % chipSpots.length]; if (c) openSpotSheet(c.name); };
    if (chipTimer) clearInterval(chipTimer);
    if (chipSpots.length > 1 && !REDUCED) chipTimer = setInterval(() => {
      if (document.body.classList.contains("sheet-open")) return; // no rotation under an open sheet
      chipReadIdx = chipIdx; chipFadeUntil = Date.now() + 720;
      chip.classList.add("fade");
      setTimeout(() => { chipIdx = (chipIdx + 1) % chipSpots.length; chip.textContent = chipText(); chip.classList.remove("fade"); }, 360);
    }, 4200);
  }
  function showSheet() {
    if (deskMQ.matches) closeDrawer();
    document.body.classList.add("sheet-open");
    $("#sheet").classList.add("open"); $("#sheet-scrim").classList.add("on");
  }
  function openSpotSheet(name) {
    if (spotCam) exitSpotView(true); // a pin tap in spot view leaves the mode first
    stopPlay(); // the sheet covers the play button (audit finding 3)
    buildChrome();
    previewSeq++;
    ciMode = false; lbMode = false; sheetRegions(true);
    sheetName = name; previewData = null;
    try { localStorage.setItem("socal-last-spot", name); } catch (e) { } // pitched cold open target
    fetchPartitions().then(() => { if (sheetName === name && lastAll) { const dd = lastAll.find(x => x.spot.name === name); if (dd) meshTileMount(dd); } });
    showSheet();
    renderSheet(); sheetToTop();
    const s = allSpots().find(x => x.name === name);
    if (s) sheetCamera(s.lon, s.lat);
  }
  function openPreviewSheet(d) {
    if (spotCam) exitSpotView(true);
    stopPlay(); // the sheet covers the play button (audit finding 3)
    buildChrome();
    ciMode = false; lbMode = false; sheetRegions(true);
    previewData = d; sheetName = null;
    try { localStorage.setItem("socal-last-spot", d.spot.name); } catch (e) { }
    fetchPartitions().then(() => { if (previewData === d) meshTileMount(d); });
    showSheet();
    renderSheet();
    sheetCamera(d.spot.lon, d.spot.lat);
  }
  // Camera on sheet open (motion audit finding 17): it lands with the
  // sheet (340 ms, --dur-3) and puts the spot in the middle of the map
  // left visible above the sheet, measured from the sheet just rendered.
  // It is clamped to sit at least 28 px below the top capsule (#brand),
  // so a tall sheet never pushes the spot up under the header. (It was
  // 700 ms with a fixed -110 px offset, which a tall sheet covered.)
  function sheetCamera(lon, lat) {
    const m = window.__socalMap; if (!m) return;
    const box = m.getContainer().getBoundingClientRect();
    const sh = $("#sheet"), brand = $("#brand");
    // Docked: the middle of the map right of the panel.
    if (deskMQ.matches) { camEase(m, { center: [lon, lat], offset: [sh ? Math.round((sh.offsetLeft + sh.offsetWidth) / 2) : 0, 0] }); return; }
    const sheetTop = window.innerHeight - (sh ? sh.offsetHeight - UNDER : 0) - box.top;
    const minY = (brand ? brand.getBoundingClientRect().bottom - box.top : 0) + 28;
    const y = Math.max(minY, sheetTop / 2);
    camEase(m, { center: [lon, lat], offset: [0, Math.round(y - box.height / 2)] });
  }
  // The handle at the top drags the sheet down, one to one with the
  // finger. A flick or a quarter of its height closes it; anything less
  // springs back. Pulled up, it gives a little and resists. A flick
  // leaves at the finger's speed, and grabbing it mid-slide picks it up
  // where it is.
  // ---------------- surfaces: the sheet and the drawer ----------------
  // Both ride a spring, not a timed curve (apple-design pass). Where a
  // surface rests lives in CSS; this moves it there from wherever it is
  // on screen, at whatever speed it already has, so a tap, a grab or a
  // reversal halfway never jumps or stops dead. The spring is worked out
  // up front and handed to the browser as keyframes, so it keeps going
  // while the map is busy.
  // x0: distance from the target in px, v0: px/s, z: damping ratio,
  // r: response in seconds. Returns t => [distance, speed].
  function spring(x0, v0, z, r) {
    const w = 2 * Math.PI / r;
    if (z >= 1) { const b = v0 + w * x0; return t => { const e = Math.exp(-w * t); return [(x0 + b * t) * e, (v0 - w * b * t) * e]; }; }
    const d = w * Math.sqrt(1 - z * z), b = (v0 + z * w * x0) / d;
    return t => { const e = Math.exp(-z * w * t), c = Math.cos(d * t), n = Math.sin(d * t); return [e * (x0 * c + b * n), e * ((b * d - z * w * x0) * c - (x0 * d + z * w * b) * n)]; };
  }
  const UNDER = 80; // --under in glass.css: surface kept below the screen edge
  // How far a flick would coast, in px, from its speed in px/s.
  const coast = v => v / 1000 * 0.998 / (1 - 0.998);
  // Past its open edge a surface gives less the further it is pulled.
  const rubber = (over, size) => over * size * 0.55 / (size + 0.55 * over);
  function makeSurface(o) {
    const el = o.el;
    let run = null, held = null, was = o.open();
    const shade = (y, far) => Math.min(1, Math.max(0, 1 - y / far));
    // Position (px short of open) and speed on screen right now.
    const live = () => {
      if (held) return [held.y, 0];
      if (!run) return [was ? 0 : o.far(), 0];
      const [x, v] = run.at((run.a.currentTime || 0) / 1000); return [run.to + x, v];
    };
    const drop = () => { if (run) { run.a.cancel(); if (run.s) run.s.cancel(); run = null; } };
    function settle(v) {
      const [y, v1] = live(), op = +getComputedStyle(el).opacity, far = o.far(), open = o.open(), to = open ? 0 : far, sc = o.scrim && o.scrim();
      if (v == null) v = v1;
      was = open; held = null; el.style.transform = ""; if (sc) sc.style.opacity = "";
      const show = { visibility: "visible" };
      if (REDUCED) { // fades in place, nothing slides
        const from = run ? op : open ? (y < far ? 1 : 0) : 1, so = sc ? +getComputedStyle(sc).opacity : 0;
        drop();
        if (from === (open ? 1 : 0)) return;
        const hold = o.move(open ? 0 : y), t = { duration: 200, easing: "ease" };
        run = { to: 0, at: () => [0, 0], a: el.animate([{ ...show, transform: hold, opacity: from }, { ...show, transform: hold, opacity: open ? 1 : 0 }], t) };
        if (sc) run.s = sc.animate([{ ...show, opacity: open ? 0 : Math.max(so, .5) }, { ...show, opacity: open ? 1 : 0 }], t);
      } else {
        if (Math.abs(y - to) < 0.5 && Math.abs(v) < 5) { drop(); return; }
        // A little bounce only when a throw put it there; a tap lands flat.
        const at = spring(y - to, v, open && Math.abs(v) > 300 && !v1 ? 0.8 : 1, open ? 0.34 : 0.28);
        const pts = [];
        for (let n = 0; n <= 90; n++) {
          const [x, u] = at(n / 60);
          if (n && ((Math.abs(x) < 0.5 && Math.abs(u) < 20) || (!open && x >= 0))) break; // off screen counts as arrived
          pts.push(to + x);
        }
        pts.push(to);
        const t = { duration: (pts.length - 1) * 1000 / 60 };
        const a = el.animate(pts.map(q => ({ ...show, transform: o.move(q), ...(o.fades && o.fades() ? { opacity: shade(q, far) } : {}) })), t);
        const b = sc ? sc.animate(pts.map(q => ({ ...show, opacity: shade(q, far) })), t) : null;
        // Start on this frame, not the next: a reversal never holds still.
        const now = document.timeline.currentTime; if (now != null) { a.startTime = now; if (b) b.startTime = now; }
        drop();
        run = { to, at, a, s: b };
      }
      const mine = run; run.a.onfinish = () => { if (run === mine) run = null; };
    }
    const sync = () => { if (o.open() !== was) settle(); };
    // The finger: 1:1 from where it took hold, whatever was moving.
    function grab(id, py, t) {
      const [y] = live();
      held = { id, y, from: py - y, log: [[py, t]] }; drop(); put(y);
    }
    function put(y) {
      held.y = y >= 0 ? y : -rubber(-y, el.offsetHeight);
      el.style.transform = o.move(held.y);
      const sc = o.scrim && o.scrim(); if (sc) sc.style.opacity = shade(held.y, o.far());
    }
    function pull(py, t) { held.log.push([py, t]); while (held.log.length > 2 && t - held.log[0][1] > 80) held.log.shift(); put(py - held.from); }
    function release(t, up) {
      const l = held.log, a = l[0], b = l[l.length - 1];
      const v = up && t - b[1] < 80 && b[1] > a[1] ? (b[0] - a[0]) / (b[1] - a[1]) * 1000 : 0;
      // Where the throw would have carried it decides. A third of the way
      // is enough, because half of a tall sheet is a long reach for a
      // thumb, and so is any quick flick down.
      if (up && (v > 500 || held.y + coast(v) > (el.offsetHeight - UNDER) / 3)) o.close();
      settle(v);
    }
    // The title bar or grab strip takes any pointer.
    const head = o.head;
    head.addEventListener("pointerdown", e => {
      if (held || !o.open() || !o.drags() || !e.isPrimary || e.button || e.target.closest("button")) return;
      head.setPointerCapture(e.pointerId); grab(e.pointerId, e.clientY, e.timeStamp);
    });
    head.addEventListener("pointermove", e => { if (held && held.id === e.pointerId) pull(e.clientY, e.timeStamp); });
    for (const k of ["pointerup", "pointercancel"]) head.addEventListener(k, e => { if (held && held.id === e.pointerId) release(e.timeStamp, k === "pointerup"); });
    // Anywhere else, a finger pulling down on content already at its top
    // takes the surface with it; every other move stays a scroll.
    let tc = null;
    el.addEventListener("touchstart", e => {
      if (tc && tc.on) return;
      const p = e.changedTouches[0];
      tc = e.touches.length > 1 || held || !o.drags() || head.contains(e.target) || e.target.closest("input, textarea") ? null : { id: p.identifier, x: p.clientX, y: p.clientY, on: false };
      for (let n = e.target; tc && n && n !== el.parentNode; n = n.parentNode) if (n.scrollTop > 0) tc = null;
    }, { passive: true });
    el.addEventListener("touchmove", e => {
      const p = tc && [...e.changedTouches].find(q => q.identifier === tc.id); if (!p) return;
      if (!tc.on) {
        const dx = p.clientX - tc.x, dy = p.clientY - tc.y;
        if (!e.cancelable || dy <= 0 || dy <= Math.abs(dx) || !o.open()) { if (dx || dy) tc = null; return; }
        tc.on = true; grab("touch", p.clientY, e.timeStamp);
      }
      e.preventDefault(); if (held) pull(p.clientY, e.timeStamp);
    }, { passive: false });
    for (const k of ["touchend", "touchcancel"]) el.addEventListener(k, e => {
      if (!tc || ![...e.changedTouches].some(q => q.identifier === tc.id)) return;
      const on = tc.on; tc = null; if (on && held) release(e.timeStamp, k === "touchend");
    });
    // Every path that opens or closes a surface does it with a class.
    new MutationObserver(sync).observe(document.body, { attributes: true, attributeFilter: ["class"] });
    if (o.own) new MutationObserver(sync).observe(el, { attributes: true, attributeFilter: ["class"] });
  }
  function buildSheetSurface(el) {
    const head = $(".sheet-head", el);
    makeSurface({
      el, head, own: true, scrim: () => $("#sheet-scrim"), drags: () => !deskMQ.matches, fades: () => deskMQ.matches,
      open: () => el.classList.contains("open") && !document.body.classList.contains("spotview-on"),
      far: () => deskMQ.matches ? el.offsetWidth + 24 : el.offsetHeight * 1.06,
      move: y => deskMQ.matches ? `translateX(${-y}px)` : `translate(-50%, ${y}px)`, close: () => closeSheet(),
    });
    // Content fades out under the title bar only once it has scrolled.
    const body = $("#sheet-body", el);
    body.addEventListener("scroll", () => body.classList.toggle("over", body.scrollTop > 6), { passive: true });
  }
  function buildDrawerSurface() {
    const el = $("#panel"), phone = matchMedia("(max-width: 760px)");
    const head = document.createElement("div");
    head.className = "drawer-grab"; el.prepend(head);
    makeSurface({
      el, head, drags: () => phone.matches, fades: () => !phone.matches,
      open: () => !document.body.classList.contains("panel-hidden"),
      far: () => phone.matches ? el.offsetHeight * 1.02 : el.offsetWidth + 24,
      move: y => phone.matches ? `translateY(${y}px)` : `translateX(${-y}px)`,
      close: () => document.body.classList.add("panel-hidden"),
    });
  }
  function closeSheet() {
    meshTileStop();
    if (spotCam) exitSpotView();
    const el = $("#sheet"); if (el) el.classList.remove("open");
    const sc = $("#sheet-scrim"); if (sc) sc.classList.remove("on");
    document.body.classList.remove("sheet-open");
    resumeFlow();
    sheetName = null; previewData = null;
    ciMode = false; lbMode = false; sheetRegions(true);
  }
  // The check-in form and the logbook take over the sheet's card box;
  // while either is up, renderSheet stands down and the sheet's other
  // regions hide.
  let ciMode = false, lbMode = false;
  // Tapping an hour rewrites the lines above the bars. Scroll the sheet by
  // whatever they gained, so the next bar is still under the thumb; if
  // they lost height with nothing left to scroll, keep the room on top.
  function holdHours(draw) {
    const sh = $("#sheet-body"), top = $("#sheet-card"), y = () => { const e = $("#sheet-card .dl-strip"); return e ? e.getBoundingClientRect().top : null; };
    const y0 = y(); draw();
    if (!sh || !top || y0 == null) return;
    top.style.paddingTop = "";
    const y1 = y(); if (y1 == null) return;
    const d = y1 - y0, short = -d - sh.scrollTop;
    sh.scrollTop += d;
    if (short > 0) top.style.paddingTop = short + "px";
  }
  // A new spot or form starts at its top, not where the last one was left.
  const sheetToTop = () => { const sh = $("#sheet-body"); if (sh) sh.scrollTop = 0; };
  function sheetRegions(show) {
    const card = $("#sheet-card"); if (card) card.style.paddingTop = "";
    for (const id of ["#sheet-top", "#sheet-save", "#sheet-all"]) { const n = $(id); if (n) n.style.display = show ? "" : "none"; }
  }
  // Save the searched break in the open sheet, favorite included. Its data
  // is usually here already, so it joins the list with no reload.
  function savePreview() {
    const d = previewData; if (!d) return;
    ++previewSeq; // a load still running must not reopen it as unsaved
    const name = addCustom(d.spot.name, d.spot.lat, d.spot.lon);
    previewData = null; sheetName = name;
    const ready = lastAll && d.verdict !== "Loading";
    if (ready) {
      lastAll = [...lastAll.filter(x => x.spot.name !== name), { ...d, spot: customSpots.find(s => s.name === name) || d.spot }];
      paintSpots(lastAll);
    } else { renderSheet(); renderHomeStrip(); }
    if (!ready || surfInFlight) loadSurf();
  }
  function renderSheet() {
    const cardBox = $("#sheet-card"); if (!cardBox) return;
    if (ciMode || lbMode) return;
    if (!sheetName && !previewData) { return; }
    moveTop();
    let d = previewData;
    if (!d && lastAll) d = lastAll.find(x => x.spot.name === sheetName) || null;
    let nearest = null, nd = 1e9;
    if (userPos && lastAll) for (const x of lastAll) { const dd = distMi(userPos.lat, userPos.lon, x.spot.lat, x.spot.lon); if (dd < nd) { nd = dd; nearest = x.spot.name; } }
    if (!d) { const s = allSpots().find(x => x.name === sheetName); d = s ? loadingCard(s) : null; }
    // While this card or the coast behind it still loads, the sheet is
    // already full height, so data landing fills it in place instead of
    // lifting everything under the thumb.
    $("#sheet").classList.toggle("wait", !lastAll || !d || d.verdict === "Loading");
    cardBox.innerHTML = d ? renderSpot(d, d.spot.name === nearest, spotView(d), true) : "";
    sheetTitle(d ? d.spot.name : sheetName || "");
    const slot = $(".nws-slot", cardBox), nws = $("#nws"); if (slot && nws) slot.appendChild(nws);
    $$("[data-fav]", cardBox).forEach(b => b.onclick = () => toggleFav(b.dataset.fav));
    $$("[data-del]", cardBox).forEach(b => b.onclick = () => { const n = b.dataset.del; closeSheet(); removeCustomSpot(n); });
    fillCountyLines(cardBox);
    $$("[data-ci]", cardBox).forEach(b => b.onclick = () => { if (d) openCheckin(d); });
    $$("[data-spotview]", cardBox).forEach(b => b.onclick = () => { if (d) enterSpotView(d); });
    const saveBox = $("#sheet-save");
    if (previewData) {
      const nm = previewData.spot.name;
      const exists = allSpots().some(s => s.name === nm);
      saveBox.innerHTML = exists ? "" : `<button class="save-btn" type="button">☆ Save spot</button>`;
      const sb = $(".save-btn", saveBox);
      if (sb) sb.onclick = savePreview;
    } else saveBox.innerHTML = "";
    const allBox = $("#sheet-all");
    if (lastAll && lastAll.length > 1) {
      const rows = [...lastAll].sort((a, b) => b.score - a.score).map(x => {
        const v = selIdx != null ? hourView(x, selIdx) : null;
        const cls = v ? v.cls : x.cls, vd = v ? v.verdict : x.verdict, tot = v ? v.tot : x.totalFt;
        const when = selIdx == null ? new Date() : selDate();
        const cw = capWord(x, when), sk = skipWord(x, v || x, when), gap = gapNote(x, v || x, when);
        return `<button type="button" class="arow${x.spot.name === sheetName ? " on" : ""}" data-arow="${esc(x.spot.name)}"><span class="a-dot ${cls}"></span><span class="a-name">${esc(x.spot.name)}${gap ? `<small class="a-gap">${gap}</small>` : ""}</span><span class="a-v">${esc(vd)} · ${cw ? esc(cw) : sk ? `${sk.toLowerCase()} · ${fmtFt(tot)} ft` : tot == null ? "—" : fmtFt(tot) + " ft"}</span></button>`;
      }).join("");
      allBox.innerHTML = `<div class="all-k">All spots${selIdx != null ? " · " + esc(selLabel()) : ""}</div>${rows}`;
      $$("[data-arow]", allBox).forEach(b => b.onclick = () => openSpotSheet(b.dataset.arow));
    } else allBox.innerHTML = "";
    meshTileMount(d);
    if (ciPending && d && d.verdict !== "Loading") { ciPending = null; openCheckin(d); }
  }
  // ---------------- check-in sheet + logbook view ----------------
  let ciView = null, ciDraft = null;
  function openCheckin(d) {
    meshTileStop();
    ciView = d;
    const ex = ciTodayRec(d.spot.name);
    ciDraft = ex
      ? { rating: ex.rating, size: ex.size_band != null ? ex.size_band : null, water: [...(ex.water || [])] }
      : { rating: null, size: null, water: [] };
    ciMode = true; lbMode = false;
    sheetRegions(false);
    renderCheckin();
    sheetToTop();
  }
  function exitCi() { ciMode = false; ciView = null; sheetRegions(true); renderSheet(); }
  function renderCheckin() {
    const cardBox = $("#sheet-card"); if (!cardBox || !ciView) return;
    const d = ciView, dr = ciDraft;
    moveTop(); sheetTitle("Check-in");
    const callTxt = `We said ${d.verdict}${d.totalFt == null ? "" : ` · ${fmtFt(d.totalFt)} ft`}`;
    const rateBtns = ["better", "right", "worse"].map(r => `<button type="button" class="ci-b${dr.rating === r ? " on" : ""}" data-ci-rate="${r}">${RATING_WORDS[r]}</button>`).join("");
    const sizeBtns = SIZE_BANDS.map((b, i) => `<button type="button" class="ci-b ci-size${dr.size === i ? " on" : ""}" data-ci-size="${i}">${b.label}<small>${b.feet}</small></button>`).join("");
    const waterBtns = WATER_OPTS.map(o => `<button type="button" class="ci-b${dr.water.includes(o.v) ? " on" : ""}" data-ci-water="${o.v}">${o.label}</button>`).join("");
    cardBox.innerHTML = `<div class="ci-form">
      <div class="ci-sub">${esc(d.spot.name)}</div>
      <div class="ci-call">${esc(callTxt)}</div>
      <div class="ci-q">How was it?</div>
      <div class="ci-btns ci-row3">${rateBtns}</div>
      <div class="ci-q">What size were most sets? <span class="ci-opt">optional</span></div>
      <div class="ci-btns ci-col">${sizeBtns}</div>
      <div class="ci-q">What did the water look like? <span class="ci-opt">optional</span></div>
      <div class="ci-btns">${waterBtns}</div>
      <button type="button" class="ci-save" data-ci-save${dr.rating ? "" : " disabled"}>Save</button>
      <div class="ci-hint"${dr.rating ? ` style="visibility:hidden"` : ""}>Pick how it was. Rest optional.</div>
      <button type="button" class="ci-back" data-ci-back>Back</button>
    </div>`;
    $$("[data-ci-rate]", cardBox).forEach(b => b.onclick = () => { ciDraft.rating = b.dataset.ciRate; renderCheckin(); });
    $$("[data-ci-size]", cardBox).forEach(b => b.onclick = () => { const i = parseInt(b.dataset.ciSize, 10); ciDraft.size = ciDraft.size === i ? null : i; renderCheckin(); });
    $$("[data-ci-water]", cardBox).forEach(b => b.onclick = () => {
      const v = b.dataset.ciWater, w = ciDraft.water;
      if (w.includes(v)) ciDraft.water = w.filter(x => x !== v);
      else if (v === "normal" || v === "clear") ciDraft.water = [v];
      else ciDraft.water = [...w.filter(x => x !== "normal" && x !== "clear"), v];
      renderCheckin();
    });
    const sv = $("[data-ci-save]", cardBox); if (sv) sv.onclick = () => saveCheckin();
    const bk = $("[data-ci-back]", cardBox); if (bk) bk.onclick = () => exitCi();
  }
  function saveCheckin() {
    const d = ciView, dr = ciDraft; if (!d || !dr.rating) return;
    const now = new Date();
    const rec = {
      v: 1, ts: now.toISOString(), device: fbDevice(), spot: d.spot.name,
      date: ciLocalDate(now), hour: ptParts(now).h,
      call: { verdict: d.verdict, swell_ft: d.swellFt == null ? null : Math.round(d.swellFt * 100) / 100, total_ft: d.totalFt == null ? null : Math.round(d.totalFt * 100) / 100 },
      rating: dr.rating,
    };
    if (dr.size != null) rec.size_band = dr.size;
    if (dr.water.length) rec.water = [...dr.water];
    const inst = ciInstruments(d); if (inst) rec.instruments = inst;
    ciSave(rec);
    hideCiCard();
    buildLogbookLink();
    const parts = [`call graded ${RATING_WORDS[rec.rating]}`];
    if (rec.size_band != null) parts.push(`size ${SIZE_BANDS[rec.size_band].label}`);
    if (rec.water && rec.water.length) parts.push(`water ${rec.water.map(w => WATER_OPTS.find(o => o.v === w).label).join(", ")}`);
    const cardBox = $("#sheet-card"); if (!cardBox) return;
    cardBox.innerHTML = `<div class="ci-form">
      <div class="ci-h">Logged</div>
      <p class="ci-receipt">${esc(rec.spot)} · ${esc(parts.join(", "))}. No name, no account.</p>
      <button type="button" class="ci-save" data-ci-done>Done</button>
    </div>`;
    const dn = $("[data-ci-done]", cardBox); if (dn) dn.onclick = () => exitCi();
  }
  function ciSeason() {
    const list = ciLoad(); const { y, m } = ptParts(Date.now());
    let start, word;
    if (m === 11) { start = ptAt(y, 11, 1); word = "this season"; }
    else if (m <= 3) { start = ptAt(y - 1, 11, 1); word = "this season"; }
    else { start = ptAt(y, 0, 1); word = "this year"; }
    return { n: list.filter(r => new Date(r.ts) >= start).length, word };
  }
  function ciTally() {
    let graded = 0, landed = 0;
    for (const r of ciLoad()) {
      if (r.size_band == null || !r.instruments) continue;
      const ft = r.instruments.mop_ft != null ? r.instruments.mop_ft : r.instruments.buoy_ft;
      if (ft == null) continue;
      graded++; if (ciBandOf(ft) === r.size_band) landed++;
    }
    return { graded, landed };
  }
  function buildLogbookLink() {
    const tab = $("#tab-layers"); if (!tab) return;
    let el = $(".surf-logbook", tab);
    if (!el) { el = document.createElement("div"); el.className = "surf-logbook"; tab.insertBefore(el, tab.firstChild); }
    const s = ciSeason();
    el.innerHTML = `<h3>Logbook</h3><p class="lb-line">${s.n ? `${s.n} session${s.n === 1 ? "" : "s"} ${s.word}` : "No sessions yet"}</p><button type="button" class="lb-open">Open</button>`;
    $(".lb-open", el).onclick = () => openLogbook();
  }
  function openLogbook() {
    stopPlay(); // the sheet covers the play button (audit finding 3)
    buildChrome();
    ciCount("logbook");
    lbMode = true; ciMode = false;
    showSheet();
    sheetRegions(false);
    renderLogbook();
    sheetToTop();
  }
  function renderLogbook() {
    const cardBox = $("#sheet-card"); if (!cardBox) return;
    moveTop(); sheetTitle("Logbook");
    const list = [...ciLoad()].sort((a, b) => b.ts.localeCompare(a.ts));
    const t = ciTally();
    let tallyHtml = "";
    if (t.graded >= 5) { tallyHtml = `<p class="lb-tally">${t.landed} of ${t.graded} size calls matched.</p>`; ciCount("tally"); }
    const rows = list.map(r => {
      const when = ptStr(new Date(r.ts), { weekday: "short", month: "short", day: "numeric" });
      const inst = r.instruments ? [
        r.instruments.buoy_ft != null ? `Buoy ${r.instruments.buoy_ft.toFixed(1)} ft${r.instruments.buoy_period_s != null ? ` @ ${r.instruments.buoy_period_s} s` : ""}` : "",
        r.instruments.mop_ft != null ? `Model ${r.instruments.mop_ft.toFixed(1)} ft` : "",
      ].filter(Boolean).join(" · ") : "";
      const size = r.size_band != null ? ` · ${SIZE_BANDS[r.size_band].label}` : "";
      const water = r.water && r.water.length ? ` · ${r.water.map(w => WATER_OPTS.find(o => o.v === w).label).join(", ")}` : "";
      return `<div class="lb-row"><div class="lb-when">${esc(when)} · ${esc(r.spot)}</div><div class="lb-what">We said ${esc(r.call.verdict)}${r.call.total_ft != null ? ` · ${fmtFt(r.call.total_ft)} ft` : r.call.swell_ft != null ? ` · ${fmtFt(r.call.swell_ft)} ft swell` : ""} · You: ${esc(RATING_WORDS[r.rating] || r.rating)}${size}${water}</div>${inst ? `<div class="lb-inst">${esc(inst)}</div>` : ""}</div>`;
    }).join("");
    cardBox.innerHTML = `<div class="lb">${tallyHtml}${list.length ? rows : `<p class="lb-empty">No sessions yet.</p>`}<button type="button" class="ci-back" data-lb-close>Close</button></div>`;
    const cb = $("[data-lb-close]", cardBox); if (cb) cb.onclick = () => closeSheet();
  }
  // ---------------- B card: same-day check-in prompt ----------------
  // Spec: research/checkin-build-spec.md. Evaluated once per cold
  // open, only when the app already has a position (the existing
  // once-per-session read or its 1-hour cache; never a new request),
  // the nearest known break is within 1 km, and no check-in or
  // dismissal exists for today. Sits below the home strip; the strip
  // shifts up to make room. Same-day only: state is keyed by date.
  let ciCardDone = false, ciPending = null;
  function ciCardState() { try { return JSON.parse(localStorage.getItem("socal-checkin-card") || "null"); } catch (e) { return null; } }
  function ciCardSet(state) { try { localStorage.setItem("socal-checkin-card", JSON.stringify({ date: ciLocalDate(), state })); } catch (e) { } }
  function buildCiCard() {
    if ($("#cicard")) return;
    const el = document.createElement("div");
    el.id = "cicard"; el.style.display = "none";
    document.body.appendChild(el);
  }
  // The card leaves the way it came: it fades and drops 18px (.cic-out),
  // then leaves the layout.
  function hideCiCard() {
    const el = $("#cicard");
    if (el && el.style.display !== "none") {
      el.classList.add("cic-out");
      setTimeout(() => { if (el.classList.contains("cic-out")) { el.style.display = "none"; el.classList.remove("cic-out"); } }, 300);
    }
    positionHomeStrip();
  }
  function maybeShowCiCard() {
    if (ciCardDone || !userPos) return;
    const st = ciCardState();
    if (st && st.date === ciLocalDate()) { ciCardDone = true; return; }
    const known = allSpots();
    const cands = [...known, ...SPOT_LIBRARY.filter(s => !known.some(x => x.name === s.name))];
    let best = null, bd = 1e9;
    for (const sp of cands) { const dd = distMi(userPos.lat, userPos.lon, sp.lat, sp.lon); if (dd < bd) { bd = dd; best = sp; } }
    if (!best || bd > 0.62) return;
    if (ciTodayRec(best.name)) { ciCardDone = true; return; }
    ciCardDone = true;
    buildCiCard();
    const el = $("#cicard"); if (!el) return;
    el.innerHTML = `<span class="cic-q">Log today at ${esc(best.name)}?</span><span class="cic-btns"><button type="button" class="cic-b go" data-cic="log">Log it</button><button type="button" class="cic-b" data-cic="elsewhere">Somewhere else</button><button type="button" class="cic-b" data-cic="nosurf">Didn't surf</button></span>`;
    // The strip's entrance language: rise 18px and fade in. A transition
    // out of .cic-out, so a tap halfway turns it back from where it is.
    el.classList.add("cic-out");
    el.style.display = "";
    void el.offsetWidth;
    el.classList.remove("cic-out");
    positionHomeStrip();
    $("[data-cic='log']", el).onclick = () => {
      ciCardSet("logged"); hideCiCard();
      const loaded = lastAll && lastAll.find(x => x.spot.name === best.name);
      if (loaded) { openSpotSheet(best.name); openCheckin(loaded); }
      else { ciPending = { lat: best.lat, lon: best.lon }; openFoundSpot({ name: best.name, lat: best.lat, lon: best.lon }, 0.3); }
    };
    $("[data-cic='elsewhere']", el).onclick = () => { ciCardSet("elsewhere"); hideCiCard(); };
    $("[data-cic='nosurf']", el).onclick = () => { ciCardSet("nosurf"); hideCiCard(); };
  }
  function openSearch() {
    buildChrome();
    const ov = $("#searchov"), wrap = $("#so-inwrap"); if (!ov || !wrap) return;
    const inp = $(".so-in", wrap); inp.value = ""; $(".so-results", ov).innerHTML = ""; $(".so-msg", ov).textContent = "";
    const brand = $("#brand"); if (brand) brand.classList.add("searching");
    // one entrance per open: the first time the overlay shows (motion audit finding 15)
    ov.classList.add("so-enter");
    ov.addEventListener("animationend", function done(e) { if (e.target !== ov) return; ov.classList.remove("so-enter"); ov.removeEventListener("animationend", done); });
    wrap.hidden = false;
    if (favs.length) {
      const res = $(".so-results", ov), msg = $(".so-msg", ov);
      const rows = favs.map(n => {
        const x = lastAll && lastAll.find(y => y.spot.name === n);
        if (!x && !SPOT_LIBRARY.some(s => s.name === n)) return "";
        const v = x && selIdx != null ? hourView(x, selIdx) : null;
        const verdict = x ? (v ? v.verdict : x.verdict) : "";
        const sw = x ? (v ? v.tot : x.totalFt) : null;
        const when = selIdx == null ? new Date() : selDate();
        const cw = x ? capWord(x, when) || skipWord(x, v || x, when).toLowerCase() : "", gap = x ? gapNote(x, v || x, when) : "";
        return `<button type="button" data-favrow="${esc(n)}"><b>★ ${esc(n)}</b>${verdict ? ` · ${esc(verdict)}` : ""}${cw ? ` · ${cw}` : ""}${gap ? ` · ${gap}` : ""}${sw != null ? ` · ${fmtFt(sw)} ft` : ""}</button>`;
      }).join("");
      if (rows) {
        msg.textContent = "Your favorites";
        res.innerHTML = rows;
        $$("[data-favrow]", res).forEach(b => b.onclick = () => {
          const n = b.dataset.favrow;
          closeSearch();
          if (lastAll && lastAll.some(x => x.spot.name === n)) openSpotSheet(n);
          else { const sp = SPOT_LIBRARY.find(s => s.name === n); if (sp) openFoundSpot({ name: sp.name, lat: sp.lat, lon: sp.lon }, 0.3); }
        });
      }
    }
    syncSearchCard();
    setTimeout(() => inp.focus({ preventScroll: true }), 60);
  }
  function closeSearch(cancelled) {
    const ov = $("#searchov"), wrap = $("#so-inwrap");
    const brand = $("#brand"); if (brand) brand.classList.remove("searching");
    if (wrap) { wrap.hidden = true; const inp = $(".so-in", wrap); if (inp) inp.blur(); }
    if (ov) { ov.hidden = true; ov.classList.remove("so-enter"); }
    // Nothing chosen: the keyboard goes back to the button that opened it.
    if (cancelled) { const b = [$("#btn-search"), $("#searchfield")].find(x => x && x.offsetWidth); if (b) b.focus({ preventScroll: true }); }
  }
  function syncSearchCard() {
    const ov = $("#searchov"); if (!ov) return;
    ov.hidden = !($(".so-msg", ov).textContent.trim() !== "" || $(".so-results", ov).children.length > 0);
  }
  async function runSearch() {
    const ov = $("#searchov"); if (!ov) return;
    const q = $(".so-in", $("#so-inwrap")).value.trim();
    const msg = $(".so-msg", ov), results = $(".so-results", ov);
    if (!q) { msg.textContent = "Type a beach or place."; return; }
    msg.textContent = "Looking…"; results.innerHTML = "";
    const lib = libMatch(q);
    const libHtml = lib.map((sp, i) => `<button type="button" data-lib="${i}"><b>${esc(sp.name)}</b> · ${esc(sp.area)} <span class="sr-tag">spot</span></button>`).join("");
    let rs = [], down = false;
    try { rs = await getJSON(`https://nominatim.openstreetmap.org/search?format=jsonv2&limit=5&viewbox=-118.75,34.05,-116.95,32.95&bounded=1&q=${encodeURIComponent(q)}`); } catch (e) { down = true; }
    if (!lib.length && !rs.length) { msg.textContent = down ? "Search is down. Try again." : "Not found. Try a break or city."; syncSearchCard(); return; }
    msg.textContent = "";
    results.innerHTML = libHtml + rs.map((r, i) => `<button type="button" data-sr="${i}">${esc(r.display_name)}</button>`).join("");
    syncSearchCard();
    $$("[data-lib]", results).forEach(b => b.onclick = () => {
      const sp = lib[+b.dataset.lib];
      closeSearch();
      openFoundSpot({ name: sp.name, lat: sp.lat, lon: sp.lon }, 0.3);
    });
    $$("[data-sr]", results).forEach(b => b.onclick = () => {
      const r = rs[+b.dataset.sr];
      closeSearch();
      const lat = parseFloat(r.lat), lon = parseFloat(r.lon);
      openFoundSpot({ name: freeName(placeName(r), lat, lon), lat, lon }, 1.0);
    });
  }

  // ---------------- Layers tab, rebuilt for surf ----------------
  // The upstream rain layer list is hidden (CSS) and replaced with surf
  // layers only (Kevin cleanup 2026-12-18).
  function buildLayers() {
    const tab = $("#tab-layers");
    if (!tab || $(".surf-layers", tab)) return;
    // Map section retired (Kevin 2026-12-18): Landmarks, NWS alerts,
    // Classic radar, Raindrops removed from the drawer and forced off
    // upstream, whatever a persisted preference says. Upstream layer
    // code stays dormant in app.js; nothing here can turn it back on.
    for (const k of ["landmarks", "alerts", "otheralerts", "rain", "drops"]) {
      const up = document.querySelector(`[data-layer="${k}"]`);
      if (up && up.checked) { up.checked = false; up.dispatchEvent(new Event("change", { bubbles: true })); }
    }
    const el = document.createElement("div");
    el.className = "surf-layers";
    // Swell flow/glow and the Wave size wash controls are gone too:
    // the surface mesh carries wave size (Kevin 2026-12-18).
    el.innerHTML = `<h3>Surf</h3>
      <label class="tog"><input type="checkbox" data-surf="fronts"> Surface</label>
      <label class="tog"><input type="checkbox" data-surf="wind"> Wind flow</label>
      <label class="tog"><input type="checkbox" data-surf="pins"> Spot pins</label>`;
    tab.appendChild(el);
    const surfState = { wind: flowWind, pins: pinsOn, fronts: crestOn };
    $$("[data-surf]", el).forEach(inp => {
      inp.checked = !!surfState[inp.dataset.surf];
      inp.onchange = () => {
        const k = inp.dataset.surf;
        try { localStorage.setItem(`socal-lyr-${k}`, inp.checked ? "on" : "off"); } catch (e) { }
        if (k === "fronts") { crestOn = inp.checked; if (crestOn) ensureCrestField(); syncFlow(); }
        if (k === "wind") { flowWind = inp.checked; syncFlow(); }
        if (k === "pins") { pinsOn = inp.checked; paintPins(); }
      };
    });
  }
  // ---------------- Sources tab, rebuilt for surf ----------------
  function buildSources() {
    const tab = $("#tab-sources");
    if (!tab || $(".surf-sources", tab)) return;
    const el = document.createElement("div");
    el.className = "surf-sources";
    el.innerHTML = `<h3>Sources</h3>
      <ul class="src-list">
        <li><b>NDBC buoys</b> 46222, 46224, 46086</li>
        <li><b>CDIP MOP</b> model. Data courtesy of <a href="https://cdip.ucsd.edu" target="_blank" rel="noopener">CDIP</a>.</li>
        <li><b>Open-Meteo</b> marine and wind models</li>
        <li><b>NOAA Tides</b> 9410580 Newport</li>
        <li><b>NWS</b> Surf Zone Forecast</li>
        <li><b>Rain gauges</b> LA County and regional ALERT</li>
        <li>Basemap © OpenStreetMap contributors, via OpenFreeMap. Search by Nominatim.</li>
      </ul>
      <p class="src-note">Local model, not a forecast office. Check conditions in person; follow lifeguard and OC Health guidance. Built on LA Rain (BSD 2-Clause, Pachter Lab). <a href="terms.html">Terms</a></p>
      <p class="src-note" style="opacity:.55;font-size:11px">Build ${SURF_BUILD}</p>`;
    tab.appendChild(el);
  }
  // Surf-first: the app opens on surf. Old rain links (?view=rain, flood,
  // or map) land on the map view instead, where the rain layers still
  // live behind the Layers tab, off the home screen.
  const surfSec = $("#tab-surf");
  if (surfSec && "MutationObserver" in window) {
    const syncSurfOn = () => document.body.classList.toggle("surf-on", surfSec.classList.contains("active"));
    new MutationObserver(syncSurfOn).observe(surfSec, { attributes: true, attributeFilter: ["class"] });
    syncSurfOn();
  }
  // spot pins and the map tap once the map exists
  let pinTries = 0;
  const pinTimer = setInterval(() => { if (window.__socalMap) { paintPins(); wireMapTap(); initFlow(); frameHome(); clearInterval(pinTimer); } else if (++pinTries > 40) clearInterval(pinTimer); }, 500);
  buildChrome(); // sheet, chip, search exist before anything can open them
  try {
    const qv = new URLSearchParams(location.search).get("view");
    if (qv === "map" || qv === "rain" || qv === "flood") { applyPreset("surf"); showTab("live"); }
    else setMode("surf");
  } catch (e) { setMode("surf"); }
  buildLayers(); // after the preset lands, so proxy states start in sync
  buildLogbookLink();
  buildSources();
  // Layers/Sources pill: Hearth's sliding selection pill, ported
  // (health-dashboard use-selection-pill). One element under the
  // active segment; its box is measured to the subpixel with any
  // press scale in the chain undone, set instantly, and a FLIP
  // transform (translateX + scaleX) glides it from where it was on
  // screen, so position and width travel together and a mid-glide
  // tap redirects from the pill's current visual position. Snaps
  // under reduced motion. Runs after app.js's own tab click handler
  // (registered first) has moved .active.
  const tabsEl = $(".tabs");
  const tabPill = document.createElement("div");
  tabPill.className = "tabs-pill";
  if (tabsEl) tabsEl.prepend(tabPill);
  const pillState = { placed: false, anim: null, pending: false };
  function pillLayoutBox(target, container) {
    const r = target.getBoundingClientRect();
    let left = r.left, top = r.top, width = r.width, height = r.height;
    for (let el = target; el && el !== container; el = el.parentElement) {
      const tr = getComputedStyle(el).transform;
      if (!tr || tr === "none") continue;
      const sx = new DOMMatrixReadOnly(tr).a, sy = new DOMMatrixReadOnly(tr).d;
      if (Math.abs(sx - 1) < 1e-3 && Math.abs(sy - 1) < 1e-3) continue;
      const e = el.getBoundingClientRect();
      const cx = e.left + e.width / 2, cy = e.top + e.height / 2;
      left = cx + (left - cx) / sx; width /= sx;
      top = cy + (top - cy) / sy; height /= sy;
    }
    const c = container.getBoundingClientRect();
    return { left: left - c.left - container.clientLeft + container.scrollLeft,
             top: top - c.top - container.clientTop + container.scrollTop, width, height };
  }
  function placeTabPill(animate) {
    if (!tabsEl) return;
    const target = tabsEl.querySelector("button.active");
    if (!target || !target.offsetWidth) { tabPill.style.opacity = "0"; return; }
    const m = new DOMMatrixReadOnly(getComputedStyle(tabPill).transform);
    const wasLeft = (parseFloat(tabPill.style.left) || 0) + m.e;
    const wasWidth = (parseFloat(tabPill.style.width) || 0) * m.a;
    if (pillState.anim) { pillState.anim.cancel(); pillState.anim = null; }
    pillState.pending = false;
    const box = pillLayoutBox(target, tabsEl);
    tabPill.style.left = box.left + "px";
    tabPill.style.top = box.top + "px";
    tabPill.style.width = box.width + "px";
    tabPill.style.height = box.height + "px";
    tabPill.style.opacity = "1";
    if (!pillState.placed) { pillState.placed = true; tabsEl.classList.add("has-pill"); return; }
    if (!animate || !wasWidth || !box.width) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const dx = wasLeft - box.left, sx = wasWidth / box.width;
    if (Math.abs(dx) < 0.5 && Math.abs(sx - 1) < 0.01) return;
    const cs = getComputedStyle(document.documentElement);
    const dur = parseFloat(cs.getPropertyValue("--dur-2")) || 240;
    const ease = cs.getPropertyValue("--ease").trim() || "cubic-bezier(.32,.72,.24,1)";
    const a = tabPill.animate(
      [{ transform: `translateX(${dx}px) scaleX(${sx})` }, { transform: "none" }],
      { duration: dur, easing: ease });
    pillState.anim = a;
    a.onfinish = () => {
      if (pillState.anim !== a) return;
      pillState.anim = null;
      if (pillState.pending) { pillState.pending = false; placeTabPill(false); }
    };
  }
  function replaceTabPill() {
    if (pillState.anim && pillState.anim.playState === "running") { pillState.pending = true; return; }
    placeTabPill(false);
  }
  $$(".tabs button").forEach(b => b.addEventListener("click", () => placeTabPill(true)));
  window.addEventListener("resize", replaceTabPill);
  new MutationObserver(() => { if (!document.body.classList.contains("panel-hidden")) placeTabPill(false); })
    .observe(document.body, { attributes: true, attributeFilter: ["class"] });
  showTab("layers"); // the drawer is settings now: Layers first, Sources second
  placeTabPill(false);
  // The drawer stays closed on load, on every screen. The hamburger
  // (#btn-panel, wired upstream) is what opens it.
  document.body.classList.add("panel-hidden");
  buildDrawerSurface();
})();
