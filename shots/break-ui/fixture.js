// Dev only. Injected by serve.js, never by docs/index.html.
// Swaps the data the app receives (fetch + localStorage); touches no app code.
// ?data=demo | worst | down | empty | one | many    (add &theme=light, &tz is the browser's)
(() => {
  const Q = new URLSearchParams(location.search), D = Q.get("data") || "demo";
  const now = Date.now(), iso = h => new Date(now + h * 3600000).toISOString();
  const pad = n => String(n).padStart(2, "0");
  // Dates and hours the way the real feeds give them: Pacific local time.
  const PT = t => { const p = {}; new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }).formatToParts(new Date(t)).forEach(x => p[x.type] = x.value); return p; };
  const day = t => { const p = PT(t); return `${p.year}-${p.month}-${p.day}`; };
  const hours = []; { const d0 = day(now); for (let d = 0; d < 6; d++) { const x = new Date(d0 + "T12:00:00Z").getTime() + d * 86400000; for (let h = 0; h < 24; h++) hours.push(new Date(x).toISOString().slice(0, 10) + "T" + pad(h) + ":00"); } }
  const worst = D === "worst";

  // ---- people's own data (localStorage) ----
  // Names are what the app itself stores: the first comma part of a real
  // OpenStreetMap result, so a street address becomes a bare house number.
  const posted = Q.has("posted"); // calm dry day, but the county has River Jetties posted
  const NAMES = {
    worst: ["San Clemente State Beach Campground Day Use Parking Lot", "1400", "Huntington Beach Bluff Top Park & Multi-Use Trail", "Tide"],
    demo: [], down: [], empty: [], one: ["1400"],
    many: Array.from({ length: 40 }, (_, i) => ["Lifeguard Tower ", "Beach Access ", "Street End "][i % 3] + (i + 1)),
  }[D];
  const custom = (posted ? [{ name: "River Jetties", lat: 33.6295, lon: -117.9565, custom: true }] : []).concat(NAMES.map((name, i) => ({ name, lat: 33.62 - i * 0.004, lon: -117.94 + i * 0.006, custom: true })));
  const session = (i, extra) => Object.assign({
    v: 1, ts: iso(-24 * (i + 1)), device: "breakui", spot: "Blackies / Newport Pier", date: day(now - 86400000 * (i + 1)), hour: 7,
    call: { verdict: "Pick your window", swell_ft: 2.1, total_ft: 3.6 }, rating: "right", size_band: 2, water: ["normal"],
    instruments: { buoy_ft: 3.6, buoy_period_s: 14, mop_ft: 2.2 },
  }, extra);
  const log = {
    demo: [session(0), session(2)], down: [], empty: [], one: [session(0)],
    many: Array.from({ length: 500 }, (_, i) => session(i % 120)),
    worst: [
      session(0, { spot: "San Clemente State Beach Campground Day Use Parking Lot", rating: "worse", size_band: 4, water: ["murky", "smell", "trash"], call: { verdict: "Good to go", swell_ft: 1.2, total_ft: 5.4 } }),
      session(1, { size_band: undefined, water: undefined, instruments: undefined, call: { verdict: "No data", swell_ft: null, total_ft: null } }),
      session(400, { spot: "1400" }),
    ],
  }[D];
  const favs = { demo: posted ? ["River Jetties"] : ["Blackies / Newport Pier", "Huntington Pier"], worst: ["River Jetties", NAMES[0], "1400", "San Clemente Pier"], down: ["Blackies / Newport Pier"], empty: [], one: ["1400"], many: NAMES }[D];
  try {
    localStorage.clear();
    localStorage.setItem("socal-custom-spots", JSON.stringify(custom));
    localStorage.setItem("socal-favs", JSON.stringify(favs));
    localStorage.setItem("socal-logbook", JSON.stringify(log));
    sessionStorage.setItem("socal-intro", "1"); sessionStorage.setItem("socal-geo-asked", "1");
    if (worst) localStorage.setItem("socal-geo", JSON.stringify({ lat: 33.4039, lon: -117.6017, t: now }));
  } catch (e) { }

  // ---- feeds ----
  // worst: the biggest storm on record at 46222 is over 20 ft; 17 ft at 22 s with a 47 mph southerly is a bad El Nino day.
  const wave = worst ? { t: 5.2, s: 4.6, p: 22.2, d: 283, w: 2.9 } : { t: 0.95, s: 0.8, p: 13.4, d: 265, w: 0.4 };
  const wind = worst ? { v: 47.3, d: 199 } : { v: 5.2, d: 45 };
  const marine = u => {
    const n = hours.length, a = f => hours.map((_, i) => f(i));
    const swing = i => 1 + 0.25 * Math.sin(i / 9);
    const h = { time: hours, wave_height: a(i => +(wave.t * swing(i)).toFixed(2)), swell_wave_height: a(i => +(wave.s * swing(i)).toFixed(2)), swell_wave_period: a(() => wave.p), swell_wave_direction: a(() => wave.d), wind_wave_height: a(() => wave.w) };
    // One spot whose model feed has a hole, as happened in the Dec 19 archive.
    if (worst && /33\.655/.test(u.search)) for (const k of Object.keys(h)) if (k !== "time") h[k] = h[k].map((v, i) => i > 30 && i < 60 ? null : v);
    const at = hours.indexOf(day(now) + "T" + PT(now).hour + ":00"); // current agrees with the hourly series
    return { current: { wave_height: h.wave_height[at], wave_direction: wave.d, wave_period: wave.p }, hourly: h };
  };
  const met = () => ({ current: { wind_speed_10m: wind.v, wind_direction_10m: wind.d }, hourly: { time: hours, wind_speed_10m: hours.map((_, i) => +(wind.v * (0.7 + 0.3 * Math.sin(i / 5))).toFixed(1)), wind_direction_10m: hours.map(() => wind.d) } });
  const gauges = { gauges: [["Newport Yacht Basin", 33.61, -117.92], ["San Juan Creek at Stonehill Drive, Dana Point", 33.47, -117.68], ["Huntington Beach Fire Station 46", 33.66, -118.0], ["San Clemente Pier Pedestrian Bridge", 33.42, -117.62]].map(([name, lat, lon]) => ({ name, lat, lon, in: worst ? { "15m": 0, "1h": 0, "3h": 0.01, "6h": 0.31, "12h": 1.2, "24h": 3.42, "48h": 6.18, "72h": 11.05 } : { "15m": 0, "1h": 0, "24h": 0, "48h": 0, "72h": 0 } })) };
  const buoy = (station, lat, lon) => worst
    ? { station, lat, lon, wtmp_f: station === "46224" ? null : 56.7, time_utc: iso(station === "46224" ? -26 : -0.6), wvht_ft: 17.1, swell_ft: 14.8, swell_period: 22.2, swell_dir: "WNW", windwave_ft: 9.5 }
    : Q.has("buoyage") // &buoyage=H: a big reading H hours old over today's small surf
    ? { station, lat, lon, wtmp_f: 63.1, time_utc: iso(-Q.get("buoyage")), wvht_ft: 9.2, swell_ft: 8.8, swell_period: 17, swell_dir: "W", windwave_ft: 1.3 }
    : { station, lat, lon, wtmp_f: 63.1, time_utc: iso(-0.6), wvht_ft: 3.0, swell_ft: 2.6, swell_period: 14, swell_dir: "W", windwave_ft: 1.3 };
  const ol = worst ? { level: "high", window: { from: day(now + 86400000 * 9), to: day(now + 86400000 * 16) }, reason: "Storm runoff." } : { level: "low", window: null, reason: "Typical for this break." };
  const mop = (point, dp) => worst ? { point, t: iso(-31), hs_m: 4.4, tp_s: 22.2, dp_deg: dp, proxy: true } : { point, t: iso(-2), hs_m: 0.6, tp_s: 13.4, dp_deg: dp, proxy: false };
  const N = { lat: 33.614, lon: -118.314 }, S = { lat: 33.178, lon: -117.472 };
  const core = [["Blackies / Newport Pier", 33.607, -117.929, "OC427"], ["Newport, low 30s", 33.618, -117.945, "OC447"], ["Huntington Pier", 33.655, -118.003, "OC515"], ["Crystal Cove", 33.575, -117.842, "OC337"], ["San Clemente Pier", 33.418, -117.622, "OC043"]];
  const spots = { updated: iso(-0.1), spots: core.map(([name, lat, lon, pt]) => ({ name, lat, lon, buoy: name === "San Clemente Pier" ? buoy("46224", S.lat, S.lon) : buoy("46222", N.lat, N.lon), outlook: ol, mop: mop(pt, 250) })) };
  const tides = () => { const out = []; for (let i = 0; i < 28; i++) { const t = now - 86400000 + i * 6.2 * 3600000, p = PT(t); out.push({ t: `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}`, v: String(i % 2 ? (worst ? 7.214 : 4.8) : (worst ? -1.836 : 0.6)), type: i % 2 ? "H" : "L" }); } return { predictions: out }; };
  const srf = worst
    ? "Orange County Coastal Areas-\n...COASTAL FLOOD WARNING AND HIGH SURF ADVISORY FROM 4 AM MONDAY THROUGH 10 PM WEDNESDAY...\n...HIGH SURF ADVISORY REMAINS IN EFFECT FROM 4 AM EARLY MONDAY MORNING THROUGH 10 PM PST WEDNESDAY EVENING...\nRip Current Risk*.............High.\nSurf Height...................12 to 18 feet.\n$$"
    : "Orange County Coastal Areas-\n" + (Q.has("warning") ? "...HIGH SURF WARNING IN EFFECT UNTIL 9 PM PST THIS EVENING...\n" : "") + "Rip Current Risk*.............Low.\nSurf Height...................2 to 4 feet.\n$$";
  const geo = q => /zzz/.test(q) ? [] : [
    { display_name: "San Clemente State Beach Campground Day Use Parking Lot, Avenida Calafia, San Clemente, Orange County, California, 92672, United States", lat: "33.4050", lon: "-117.6035" },
    { display_name: "1400, East Oceanfront, Balboa Peninsula Point, Newport Beach, Orange County, California, 92661, United States", lat: "33.5975", lon: "-117.8975" },
  ];
  const posting = "Ocean and bay waters are posted with warning signs. Santa Ana River mouth, 300 feet upcoast to 300 feet downcoast. Doheny State Beach at San Juan Creek.";
  // &rain=0.198: that much in 72 h at every gauge (&window=96h for another window). &outlook=elevated: a flagged outlook on a dry day.
  if (Q.has("rain")) for (const g of gauges.gauges) g.in = { "1h": 0, "24h": 0, [Q.get("window") || "72h"]: +Q.get("rain") };
  // &olhigh=1: listed breaks get a high outlook on a day the rain rule says nothing.
  // &ft=3.8: the buoys read that much.
  if (Q.has("ft")) for (const x of spots.spots) x.buoy.wvht_ft = +Q.get("ft");
  if (Q.has("outlook")) Object.assign(ol, { level: Q.get("outlook"), window: { from: day(now + 86400000), to: day(now + 86400000 * 3) } });
  const J = (o, s) => new Response(JSON.stringify(o), { status: s || 200, headers: { "Content-Type": "application/json" } });
  const real = window.fetch.bind(window);
  // &lag=1: feeds answer one after another, the way they do on a phone on Slow 4G.
  const LAG = [["/api/spots", 1400], ["/api/county", 2300], ["/api/outlooks", 1100], ["/api/mop", 1300], ["/api/gauges", 900], ["api.weather.gov", 1900], ["tidesandcurrents", 1200], ["marine-api", 1600], ["api.open-meteo", 1000], ["nominatim", 1500]];
  window.__sent = [];
  window.fetch = async (input, init) => {
    const u = new URL(typeof input === "string" ? input : input.url, location.href), p = u.pathname, h = u.hostname;
    if (Q.has("lag")) { const l = LAG.find(x => u.href.includes(x[0])); if (l) await new Promise(r => setTimeout(r, l[1])); }
    // Writes never leave the page: check-ins and counts here must not reach production.
    if (init && init.method === "POST") { window.__sent.push(p); return J({ ok: true }); }
    const ours = h.includes("socal-coast-api") || p.startsWith("/api/"), feed = ours || /open-meteo|weather\.gov|noaa\.gov|nominatim|larain/.test(h);
    if (!feed) return real(input, init);
    if (D === "down" || (Q.get("fail") && new RegExp(Q.get("fail")).test(u.href))) return J({}, 503);
    if (h.startsWith("marine-api") || h === "api.open-meteo.com") return (u.searchParams.get("latitude") || "").includes(",") ? J({}, 503) : J(h.startsWith("marine") ? marine(u) : met());
    if (h.includes("tidesandcurrents")) return J(tides());
    if (h === "api.weather.gov") return p.includes("/types/") ? J({ "@graph": [{ id: "x" }] }) : J({ productText: srf });
    if (h.includes("nominatim")) return J(geo(u.searchParams.get("q") || ""));
    if (p === "/api/gauges") return J(gauges);
    if (p === "/api/spots") return J(spots);
    // &wind=1: a full wind and swell field, so the arrows on the map run.
    if (p === "/api/grid" && Q.has("wind")) { const n = 200, H = 144, f = v => Array(H).fill(v); return J({ mar: Array.from({ length: n }, () => ({ hourly: { wave_height: f(1.1), swell_wave_height: f(0.9), swell_wave_period: f(13), swell_wave_direction: f(260) } })), wx: Array.from({ length: n }, () => ({ hourly: { wind_speed_10m: f(9), wind_direction_10m: f(290) } })) }); }
    if (p === "/api/county") return J({ ok: true, postings: worst || posted ? posting : "" });
    if (p === "/api/outlooks") return J({ breaks: worst || Q.has("olhigh") ? [["River Jetties", 33.629, -117.957], ["Lower Trestles", 33.3853, -117.5937]].map(([name, a, b]) => ({ name, pin: [a, b], outlook: Q.has("olhigh") ? { level: "high", window: { from: day(now + 86400000 * 2), to: day(now + 86400000 * 6) }, reason: "Storm runoff." } : ol })) : [] });
    if (p === "/api/mop") return J({ breaks: [{ name: "River Jetties", mop: mop("OC463", 268) }].concat(Q.has("nomop") ? [] : [{ name: "Seal Beach Pier", mop: mop("OC660", 250) }]) });
    return J({}, 404);
  };
  if (navigator.serviceWorker) navigator.serviceWorker.register = () => new Promise(() => { });

  addEventListener("DOMContentLoaded", () => {
    const bar = document.createElement("div");
    bar.id = "breakbar";
    bar.style.cssText = "position:fixed;z-index:2147483647;left:50%;bottom:4px;transform:translateX(-50%);display:flex;gap:2px;padding:2px;border-radius:9px;background:#d9d9dd;font:500 11px system-ui;box-shadow:0 1px 4px #0005";
    for (const [k, l] of [["demo", "Demo data"], ["worst", "Worst case"], ["down", "Feeds down"], ["empty", "Empty"], ["one", "One"], ["many", "Many"]]) {
      const b = document.createElement("button");
      b.textContent = l; b.style.cssText = `all:unset;cursor:pointer;padding:5px 7px;border-radius:7px;color:#111;white-space:nowrap;${k === D ? "background:#fff" : ""}`;
      b.onclick = () => { Q.set("data", k); location.search = Q; };
      bar.appendChild(b);
    }
    document.body.appendChild(bar);
  });
})();
