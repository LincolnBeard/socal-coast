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
  const SPOTS = [
    { name: "Blackies / Newport Pier", lat: 33.607, lon: -117.929 },
    { name: "Newport, low 30s", lat: 33.618, lon: -117.945 },
    { name: "Huntington Pier", lat: 33.655, lon: -118.003 },
    { name: "Crystal Cove", lat: 33.575, lon: -117.842 },
    { name: "San Clemente Pier", lat: 33.418, lon: -117.622 },
  ];
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => [...(r || document).querySelectorAll(s)];
  const compass = d => ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][Math.round(((d % 360) / 45)) % 8];
  const hrLabel = h => `${((h + 11) % 12) + 1} ${h < 12 || h === 24 ? "AM" : "PM"}`;
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ---------------- modes ----------------
  // drops is deliberately absent from the presets: the raindrops layer is
  // governed by the rain rule below, not by mode switches.
  const PRESETS = {
    rain: { rain: 1, gauges: 1, alerts: 1, nwps: 0, usgs: 0, flow: 0, burn: 0, chp: 0, power: 0, lsr: 0, asos: 0, radar: 0, fema: 0, otheralerts: 0, landmarks: 1 },
    flood: { rain: 1, gauges: 1, alerts: 1, nwps: 1, usgs: 1, flow: 1, burn: 1, chp: 1, power: 0, lsr: 1, asos: 0, radar: 0, fema: 0, otheralerts: 0, landmarks: 0 },
    surf: { rain: 1, gauges: 1, alerts: 1, nwps: 0, usgs: 0, flow: 0, burn: 0, chp: 0, power: 0, lsr: 0, asos: 0, radar: 0, fema: 0, otheralerts: 1, landmarks: 1 },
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
  if (surfTabBtn) surfTabBtn.addEventListener("click", () => { if (!surfLoaded) { surfLoaded = true; loadSurf(); } });

  // ---------------- raindrops: on by default when it is raining ----------------
  // The falling-raindrops layer follows the weather, not a fixed default:
  // on load, if any gauge in the coastal box (Long Beach to San Clemente)
  // is recording rain, drops start on; dry, they start off. A manual
  // toggle in Layers always wins for the rest of the session.
  let dropsTouched = false;
  const dropsBox = $('[data-layer="drops"]');
  if (dropsBox) dropsBox.addEventListener("click", () => { dropsTouched = true; });
  async function autoDrops() {
    if (dropsTouched || !dropsBox) return;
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
    let score = 100; const why = [];
    if (sizeFt == null) return { score: 0, verdict: "No data", cls: "bad", why: ["Swell feed unavailable right now."] };
    if (sizeFt < 0.7) { score -= 35; why.push("Swell under 1 ft, likely too small to catch much."); }
    else if (sizeFt <= 3) why.push("Swell is in the 1 to 3 ft sweet spot.");
    else if (sizeFt <= 4.5) { score -= 30; why.push("Swell over 3 ft and building."); }
    else { score -= 65; why.push("Swell over 4.5 ft offshore, serious size."); }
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
    score = Math.max(0, Math.min(100, score));
    if (score >= 75) return { score, verdict: "Good to go", cls: "good", why };
    if (score >= 45) return { score, verdict: "Pick your window", cls: "ok", why };
    return { score, verdict: "Skip it", cls: "bad", why };
  }
  let gaugesCache = null;
  const pres = (g, k) => (g && typeof g[k] === "number" ? g[k] : null);
  function stormTotal(g) {
    // Some networks omit the 72h window (null); cumulative totals must be
    // non-decreasing, so the max of the published 24h/48h/72h values is the
    // honest storm total. The 7d window is not used (a feed publishes
    // garbage there).
    const vs = ["24h", "48h", "72h"].map(k => pres(g, k)).filter(v => v != null);
    return vs.length ? Math.max(...vs) : 0;
  }
  async function pickGauge(lat, lon) {
    // Of the three nearest gauges, the wettest reports for the spot.
    // Strictly-nearest is fragile in this feed: the closest gauge to
    // Newport reads all zeros (a water-level station), and several
    // networks omit windows. Wettest-of-near is robust, and conservative
    // is the right bias for a runoff call.
    try {
      if (!gaugesCache) gaugesCache = (await getJSON(API + "/api/gauges")).gauges || [];
      const near = gaugesCache
        .map(g => ({ g, d: (g.lat - lat) ** 2 + (g.lon - lon) ** 2 }))
        .sort((a, b) => a.d - b.d).slice(0, 3).map(x => x.g);
      if (!near.length) return null;
      return near.reduce((a, b) => (stormTotal(b.in || {}) > stormTotal(a.in || {}) ? b : a));
    } catch (e) { return null; }
  }
  // ---------------- runoff engine (ours) ----------------
  // Standard guidance: avoid ocean contact for 72 hours after rain. A spot
  // is dirty when its gauge recorded >= 0.25 in across the storm. The feed
  // gives cumulative window totals, not an hourly series, so the engine
  // bounds the rain end: the longest window already dry (<= 0.01 in) is
  // how long ago the rain ended at the latest, and the clock runs 72h
  // from there. It clears late, never early, on purpose. Same model as
  // server/coast_server.py.
  const RUNOFF_WINDOWS = [[1, "1h"], [3, "3h"], [6, "6h"], [12, "12h"], [24, "24h"], [48, "48h"], [72, "72h"]];
  function runoffStatus(g) {
    if (!g) return { state: "unknown" };
    const g72 = stormTotal(g);
    if (g72 < 0.25) return { state: "clean", g72 };
    if ((pres(g, "1h") || 0) >= 0.02) return { state: "raining", g72 };
    let dry = null;
    for (const [h, k] of RUNOFF_WINDOWS) { const v = pres(g, k); if (v != null && v <= 0.01) dry = h; }
    const left = 72 - (dry || 0);
    return { state: "dirty", g72, hoursLeft: left, clears: new Date(Date.now() + left * 3600000) };
  }
  // ---------------- NWS surf zone forecast ----------------
  let nwsCache = null;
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
        adv: pick(/\.\.\.([A-Z][A-Z ]+?ADVISORY[^.]*)\.\.\./),
      };
      return nwsCache;
    } catch (e) { return null; }
  }
  function paintNWS(n) {
    const el = $("#nws"); if (!el) return;
    if (!n || (!n.rip && !n.surf)) { el.innerHTML = ""; return; }
    const bits = [];
    if (n.rip) bits.push(`Rip current risk <b>${esc(n.rip)}</b>`);
    if (n.surf) bits.push(`Surf <b>${esc(n.surf)}</b>`);
    if (n.temp) bits.push(`Water <b>${esc(n.temp)}</b>`);
    const adv = n.adv ? `<div class="g-s">${esc(n.adv.toLowerCase().replace(/\b\w/g, c => c.toUpperCase()))}</div>` : "";
    el.innerHTML = `<div class="glance-card nws"><div class="g-k">NWS · Orange County coast</div><div class="g-v" style="font-size:13.5px">${bits.join(" · ")}</div>${adv}</div>`;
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
  let tideCache = null;
  async function nextTide() {
    try {
      if (!tideCache) {
        const now = new Date();
        const ymd = d => d.toISOString().slice(0, 10).replace(/-/g, "");
        tideCache = (await getJSON(`https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=predictions&application=socal-coast&begin_date=${ymd(now)}&range=48&datum=MLLW&station=9410580&time_zone=lst_ldt&units=english&interval=hilo&format=json`)).predictions || [];
      }
      const now = Date.now();
      for (const p of tideCache) {
        const t = new Date(p.t.replace(" ", "T")).getTime();
        if (t > now) return { kind: p.type === "H" ? "High" : "Low", ft: parseFloat(p.v), when: new Date(t) };
      }
    } catch (e) { }
    return null;
  }
  async function loadSpot(spot) {
    const [marine, wx, gauge, tide] = await Promise.all([
      getJSON(`https://marine-api.open-meteo.com/v1/marine?latitude=${spot.lat}&longitude=${spot.lon}&current=wave_height,wave_direction,wave_period&hourly=swell_wave_height,swell_wave_period,swell_wave_direction,wind_wave_height&forecast_days=1&timezone=America%2FLos_Angeles`).catch(() => null),
      getJSON(`https://api.open-meteo.com/v1/forecast?latitude=${spot.lat}&longitude=${spot.lon}&current=wind_speed_10m,wind_direction_10m&hourly=wind_speed_10m,wind_direction_10m&forecast_days=1&timezone=America%2FLos_Angeles&wind_speed_unit=mph`).catch(() => null),
      pickGauge(spot.lat, spot.lon),
      nextTide(),
    ]);
    let swellFt = null, period = null, swellDir = null, sizeFt = null, windwaveFt = null, source = "Offshore model";
    if (marine && marine.hourly) {
      const h = new Date().getHours();
      const i = Math.min(h, marine.hourly.swell_wave_height.length - 1);
      if (marine.hourly.swell_wave_height[i] != null) swellFt = marine.hourly.swell_wave_height[i] * M2FT;
      period = marine.hourly.swell_wave_period[i];
      swellDir = marine.hourly.swell_wave_direction[i];
      if (marine.hourly.wind_wave_height && marine.hourly.wind_wave_height[i] != null) windwaveFt = marine.hourly.wind_wave_height[i] * M2FT;
    }
    if (marine && marine.current && marine.current.wave_height != null) sizeFt = marine.current.wave_height * M2FT;
    if (sizeFt == null) sizeFt = swellFt;
    // Our server, when configured, replaces model swell with the measured
    // buoy reading and labels it. The card always says where its number
    // came from.
    const srv = serverSpots && serverSpots[spot.name];
    if (srv && srv.buoy && srv.buoy.swell_ft != null) {
      swellFt = srv.buoy.swell_ft;
      period = srv.buoy.swell_period;
      swellDir = null;
      sizeFt = srv.buoy.wvht_ft != null ? srv.buoy.wvht_ft : swellFt;
      windwaveFt = srv.buoy.windwave_ft;
      source = `Buoy ${srv.buoy.station} (NDBC)`;
      var swellDirLabel = srv.buoy.swell_dir || null;
    }
    let wind = null;
    if (wx && wx.current) { const c = windClass(wx.current.wind_direction_10m, wx.current.wind_speed_10m); wind = { ...c, mph: wx.current.wind_speed_10m, dir: wx.current.wind_direction_10m }; }
    const scored = scoreSpot(sizeFt, period, wind, windwaveFt, swellFt);
    // ---- day timeline: the same scoring run hour by hour over today's
    // forecast, 5 AM to 8 PM, plus the best 3-hour window. Hourly total
    // height is the energy sum of swell and wind waves.
    let timeline = null, bestWin = null;
    if (marine && marine.hourly && wx && wx.hourly) {
      timeline = [];
      for (let h = 5; h <= 20; h++) {
        const sw = marine.hourly.swell_wave_height[h] != null ? marine.hourly.swell_wave_height[h] * M2FT : null;
        const ww = marine.hourly.wind_wave_height && marine.hourly.wind_wave_height[h] != null ? marine.hourly.wind_wave_height[h] * M2FT : null;
        const tot = sw == null ? null : (ww == null ? sw : Math.sqrt(sw * sw + ww * ww));
        let w = null;
        if (wx.hourly.wind_speed_10m[h] != null) { const c = windClass(wx.hourly.wind_direction_10m[h], wx.hourly.wind_speed_10m[h]); w = { ...c, mph: wx.hourly.wind_speed_10m[h], dir: wx.hourly.wind_direction_10m[h] }; }
        const s = scoreSpot(tot, marine.hourly.swell_wave_period[h], w, ww, sw);
        timeline.push({ h, score: s.score, cls: s.cls });
      }
      let bi = 0, ba = -1;
      for (let i = 0; i + 2 < timeline.length; i++) { const a = (timeline[i].score + timeline[i + 1].score + timeline[i + 2].score) / 3; if (a > ba) { ba = a; bi = i; } }
      bestWin = { start: timeline[bi].h, end: timeline[bi + 2].h + 1, avg: ba };
    }
    return { spot, swellFt, period, swellDir, swellDirLabel: typeof swellDirLabel !== "undefined" ? swellDirLabel : null, wind, tide, gauge, source, timeline, bestWin, ...scored };
  }
  function tideAt(date) {
    // Cosine interpolation between the day's high/low predictions.
    if (!tideCache || tideCache.length < 2) return null;
    const pts = tideCache.map(p => ({ t: new Date(p.t.replace(" ", "T")).getTime(), v: parseFloat(p.v) }));
    const t = date.getTime();
    for (let i = 0; i + 1 < pts.length; i++) {
      if (t >= pts[i].t && t <= pts[i + 1].t) {
        const f = (t - pts[i].t) / (pts[i + 1].t - pts[i].t);
        return { ft: pts[i].v + (pts[i + 1].v - pts[i].v) * (0.5 - 0.5 * Math.cos(Math.PI * f)), rising: pts[i + 1].v > pts[i].v };
      }
    }
    return null;
  }
  // ---------------- custom spots ----------------
  // A user's own spot is often not a named break: a beach access, a street
  // end, an address. They add it by address, geocoded once through
  // OpenStreetMap Nominatim (keyless), stored on this device only, then
  // scored through the same pipeline as the built-in spots.
  let customSpots = [];
  try { customSpots = JSON.parse(localStorage.getItem("socal-custom-spots") || "[]"); } catch (e) { }
  const allSpots = () => [...SPOTS, ...customSpots];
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
    wrap.innerHTML = `<button class="as-open" type="button">+ Add your own spot</button>
      <div class="as-form" hidden>
        <input class="as-addr" type="text" placeholder="Beach, street address, or place" autocomplete="off">
        <input class="as-name" type="text" placeholder="Name for it (optional)" autocomplete="off">
        <div class="as-row"><button class="as-find" type="button">Find it</button><button class="as-cancel" type="button">Cancel</button></div>
        <div class="as-msg"></div>
        <div class="as-results"></div>
      </div>`;
    box.parentNode.insertBefore(wrap, box);
    const form = $(".as-form", wrap), addr = $(".as-addr", wrap), nameIn = $(".as-name", wrap),
      msg = $(".as-msg", wrap), results = $(".as-results", wrap);
    $(".as-open", wrap).onclick = () => { form.hidden = false; $(".as-open", wrap).hidden = true; addr.focus(); };
    $(".as-cancel", wrap).onclick = () => { form.hidden = true; $(".as-open", wrap).hidden = false; msg.textContent = ""; results.innerHTML = ""; };
    $(".as-find", wrap).onclick = async () => {
      const q = addr.value.trim();
      if (!q) { msg.textContent = "Type an address or beach name first."; return; }
      msg.textContent = "Looking…"; results.innerHTML = "";
      try {
        const rs = await getJSON(`https://nominatim.openstreetmap.org/search?format=jsonv2&limit=5&q=${encodeURIComponent(q)}`);
        if (!rs.length) { msg.textContent = "Could not find that. Try adding the city, like “Salt Creek Beach, Dana Point”."; return; }
        msg.textContent = "Tap the right one:";
        results.innerHTML = rs.map((r, i) => `<button type="button" data-ri="${i}">${esc(r.display_name)}</button>`).join("");
        $$("[data-ri]", results).forEach(b => b.onclick = () => {
          const r = rs[+b.dataset.ri];
          const name = nameIn.value.trim() || r.display_name.split(",")[0];
          customSpots = [...customSpots, { name, lat: parseFloat(r.lat), lon: parseFloat(r.lon), custom: true }];
          saveCustom();
          if (!favs.includes(name)) { favs = [...favs, name]; try { localStorage.setItem("socal-favs", JSON.stringify(favs)); } catch (e) { } }
          loadSurf();
        });
      } catch (e) { msg.textContent = "The address lookup did not answer. Try again in a moment."; }
    };
  }
  // favorites, stored on this device only
  let favs = [];
  try { favs = JSON.parse(localStorage.getItem("socal-favs") || "[]"); } catch (e) { }
  let lastAll = null;
  function toggleFav(name) {
    favs = favs.includes(name) ? favs.filter(f => f !== name) : [...favs, name];
    try { localStorage.setItem("socal-favs", JSON.stringify(favs)); } catch (e) { }
    if (lastAll) paintSpots(lastAll);
  }
  function renderSpot(d, isNearest) {
    const swell = d.swellFt == null ? "—" : d.swellFt.toFixed(1);
    const tideTxt = d.tide ? `${d.tide.kind} ${d.tide.ft.toFixed(1)} ft at ${d.tide.when.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}` : "—";
    const windTxt = d.wind ? `${Math.round(d.wind.mph)} mph ${compass(d.wind.dir)} (${d.wind.label.toLowerCase()})` : "—";
    const distTxt = userPos ? `<span>From you <b>${distMi(userPos.lat, userPos.lon, d.spot.lat, d.spot.lon).toFixed(1)} mi${isNearest ? " · nearest" : ""}</b></span>` : "";
    let runoff = "";
    if (d.gauge && d.gauge.in) {
      const rs = runoffStatus(d.gauge.in);
      const gname = esc(d.gauge.short || d.gauge.name);
      if (rs.state === "raining") runoff = `<div class="runoff show">Runoff: still raining near ${gname}, ${rs.g72.toFixed(2)} in this storm. The 72 hour clock starts when the rain stops. Check OC Health beach status before getting in.</div>`;
      else if (rs.state === "dirty") {
        const when = `${rs.clears.toLocaleDateString([], { weekday: "short" })} ${rs.clears.toLocaleTimeString([], { hour: "numeric" })}`;
        runoff = `<div class="runoff show">Runoff: dirty water, clears around ${when} (about ${rs.hoursLeft}h left). ${rs.g72.toFixed(2)} in of rain at ${gname}. Check OC Health beach status before getting in.</div>`;
      }
    }
    let dayline = "";
    if (d.timeline && d.bestWin) {
      const nowH = new Date().getHours();
      const cells = d.timeline.map(c => {
        const inWin = c.h >= d.bestWin.start && c.h < d.bestWin.end;
        return `<span class="dl-c ${c.cls}${inWin ? " win" : ""}${c.h === nowH ? " now" : ""}" style="--s:${Math.max(6, c.score)}" title="${hrLabel(c.h)} · score ${c.score}"></span>`;
      }).join("");
      const mid = new Date(); mid.setHours(d.bestWin.start + 1, 0, 0, 0);
      const tm = tideAt(mid);
      const tideTxt = tm ? ` · tide ${tm.rising ? "rising" : "falling"}` : "";
      const winWord = d.bestWin.avg >= 45 ? "Best window" : "Least bad window";
      dayline = `<div class="dayline"><div class="dl-head"><span>Today, hour by hour</span><span class="dl-best">${winWord} ${hrLabel(d.bestWin.start)} to ${hrLabel(d.bestWin.end)}${tideTxt}</span></div><div class="dl-strip">${cells}</div><div class="dl-hours"><span>5 AM</span><span>8 AM</span><span>11 AM</span><span>2 PM</span><span>5 PM</span><span>8 PM</span></div></div>`;
    }
    const fav = favs.includes(d.spot.name);
    const dirTxt = d.swellDirLabel ? ` ${esc(d.swellDirLabel)}` : (d.swellDir != null ? ` ${compass(d.swellDir)}` : "");
    return `<div class="spot${fav ? " fav" : ""}">
      <div class="top"><span class="name">${esc(d.spot.name)}</span><span class="top-r">${d.spot.custom ? `<button class="del" data-del="${esc(d.spot.name)}" aria-label="Remove ${esc(d.spot.name)}" title="Remove this spot">×</button>` : ""}<button class="star${fav ? " on" : ""}" data-fav="${esc(d.spot.name)}" aria-label="Save ${esc(d.spot.name)} as a favorite" title="Save as favorite">${fav ? "★" : "☆"}</button><span class="verdict ${d.cls}">${esc(d.verdict)}</span></span></div>
      <div class="big">${swell} ft <small>swell${d.period ? ` @ ${Math.round(d.period)}s` : ""}${dirTxt}</small></div>
      <div class="grid"><span>Wind <b>${windTxt}</b></span><span>Next tide (Newport) <b>${tideTxt}</b></span><span>Source <b>${esc(d.source || "Offshore model")}</b></span>${distTxt}</div>
      <div class="why">${d.why.map(w => esc(w.charAt(0).toUpperCase() + w.slice(1))).join(" ")}</div>
      ${dayline}
      ${runoff}
    </div>`;
  }
  function paintSpots(all) {
    const box = $("#spots"); if (!box) return;
    const sorted = [...all].sort((a, b) => (favs.includes(b.spot.name) - favs.includes(a.spot.name)) || (b.score - a.score));
    let nearest = null, nd = 1e9;
    if (userPos) for (const d of all) { const dd = distMi(userPos.lat, userPos.lon, d.spot.lat, d.spot.lon); if (dd < nd) { nd = dd; nearest = d.spot.name; } }
    box.innerHTML = sorted.map((d, i) => `<div style="animation-delay:${i * 45}ms" class="spot-wrap">${renderSpot(d, d.spot.name === nearest)}</div>`).join("");
    $$("[data-fav]", box).forEach(b => b.onclick = () => toggleFav(b.dataset.fav));
    $$("[data-del]", box).forEach(b => b.onclick = () => removeCustomSpot(b.dataset.del));
    const g = $("#glance");
    if (g && all.length) {
      const best = [...all].sort((a, b) => b.score - a.score)[0];
      const near = userPos ? [...all].sort((a, b) => distMi(userPos.lat, userPos.lon, a.spot.lat, a.spot.lon) - distMi(userPos.lat, userPos.lon, b.spot.lat, b.spot.lon))[0] : null;
      const bg = best.gauge && best.gauge.in ? ` Rain 24h near ${esc(best.spot.name)}: ${best.gauge.in["24h"].toFixed(2)} in.` : "";
      const bw = [...all].filter(d => d.bestWin).sort((a, b) => b.bestWin.avg - a.bestWin.avg)[0];
      const bwTxt = bw ? `<div class="g-s">Best window today: ${esc(bw.spot.name)}, ${hrLabel(bw.bestWin.start)} to ${hrLabel(bw.bestWin.end)}.</div>` : "";
      g.innerHTML = `<div class="glance-card"><div class="g-k">Quick check</div><div class="g-v">Best now: ${esc(best.spot.name)}, ${best.swellFt == null ? "—" : best.swellFt.toFixed(1)} ft${best.period ? ` @ ${Math.round(best.period)}s` : ""} · ${esc(best.verdict)}</div><div class="g-s">${near ? `Nearest: ${esc(near.spot.name)}, ${distMi(userPos.lat, userPos.lon, near.spot.lat, near.spot.lon).toFixed(1)} mi away.` : ""}${bg}</div>${bwTxt}</div>`;
    }
  }
  async function loadSurf() {
    const box = $("#spots"); if (!box) return;
    addSpotUI();
    loadNWS().then(paintNWS);
    if (!serverTried) { serverTried = true; serverSpots = await loadServerSpots(); }
    try {
      const all = await Promise.all(allSpots().map(loadSpot));
      lastAll = all;
      paintSpots(all);
    } catch (e) {
      box.innerHTML = `<p class="muted" style="font-size:12.5px">Surf data could not load. Check your connection and reopen the Surf tab.</p>`;
      surfLoaded = false;
    }
  }
  setInterval(() => { if ($("#tab-surf") && $("#tab-surf").classList.contains("active")) { gaugesCache = null; tideCache = null; nwsCache = null; serverTried = false; loadSurf(); } }, 30 * 60 * 1000);

  // restore last mode; on the first v1 visit, apply the Rain preset once so
  // the map opens decluttered instead of with every upstream layer on
  try {
    const m = localStorage.getItem("socal-mode");
    if (m && m !== "rain") setMode(m);
    else if (!localStorage.getItem("socal-preset-v1")) {
      applyPreset("rain");
      localStorage.setItem("socal-preset-v1", "1");
    }
  } catch (e) { }
  // deep link: ?view=surf (or rain / flood) opens that mode, for sharing
  try {
    const qv = new URLSearchParams(location.search).get("view");
    if (qv && PRESETS[qv]) setMode(qv);
  } catch (e) { }
})();
