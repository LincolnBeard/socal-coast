// Dev only: loads the app cold on Slow 4G, runs the main flows, and records
// every layout shift with a video. Needs shots/break-ui/serve.js running.
//   MAPLIBRE=<maplibre-gl dist folder> node shots/layout-shift/run.js before [name filter]
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const label = process.argv[2] || "before", only = new RegExp(process.argv[3] || "."), jobs = +process.env.JOBS || 3;
const OUT = path.join(process.env.OUT || path.join(__dirname, "../../out/layout-shift"), label);
const ML = process.env.MAPLIBRE, BASE = process.env.BASE || "http://127.0.0.1:8475";
const wait = (p, ms) => p.waitForTimeout(ms);
const chip = (p, name) => p.locator("#homestrip .hs-chip", { hasText: name }).first().click();
const FLOWS = {
  "home-demo": { q: "data=demo" },
  "home-worst": { q: "data=worst" },
  "home-down": { q: "data=down" },
  "home-empty": { q: "data=empty" },
  "home-so-so": { q: "data=demo&ft=3.8", run: async p => { for (const v of [4, 40, 90]) { await p.locator("#sc-range").fill(String(v)); await wait(p, 900); } await p.locator("#sc-now").click(); await wait(p, 900); } },
  "home-many": { q: "data=many" },
  "terms": { page: "/terms.html" },
  "sheet-spot": { q: "data=demo", run: async p => { await chip(p, "Blackies"); await wait(p, 3500); } },
  "sheet-outlet": { q: "data=worst", run: async p => { await chip(p, "River Jetties"); await wait(p, 3500); } },
  "sheet-early": { q: "data=demo", early: async p => { await p.waitForFunction(() => document.querySelector(".lpin, .pin"), null, { timeout: 15000 }); await p.evaluate(() => document.querySelector(".pin, .lpin").click()); } },
  "sheet-preview": { q: "data=demo", run: async p => { await p.evaluate(() => document.querySelector(".lpin").click()); await wait(p, 6000); } },
  "sheet-star": { q: "data=demo", run: async p => { await chip(p, "Blackies"); await wait(p, 2500); await p.locator("#sheet-card .star").click(); await wait(p, 1500); await p.locator("#sheet-card .star").click(); await wait(p, 1500); } },
  "sheet-hours": { q: "data=demo", run: async p => { await chip(p, "Blackies"); await wait(p, 2500); for (const i of [3, 9, 14]) { await p.locator("#sheet-card .dl-c").nth(i).click(); await wait(p, 1200); } } },
  "lever": { q: "data=demo", run: async p => { for (const v of [20, 33, 57, 81, 105, 140]) { await p.locator("#sc-range").fill(String(v)); await wait(p, 900); } await p.locator("#sc-now").click(); await wait(p, 900); } },
  "play": { q: "data=worst", run: async p => { await p.locator("#sc-play").click(); await wait(p, 6000); await p.locator("#sc-play").click(); await wait(p, 800); } },
  "search": { q: "data=demo", run: async p => { await p.locator("#btn-search:visible, #searchfield:visible").first().click(); await wait(p, 900); await p.locator(".so-in").fill("1400"); await p.locator(".so-in").press("Enter"); await wait(p, 3000); } },
  "checkin": { q: "data=demo", run: async p => { await chip(p, "Huntington"); await wait(p, 2500); await p.locator("[data-ci]").first().click(); await wait(p, 1200); await p.locator("[data-ci-rate=right]").click(); await wait(p, 1200); await p.locator("[data-ci-size='2']").click(); await wait(p, 900); await p.locator("[data-ci-water]").first().click(); await wait(p, 900); await p.locator("#sheet-card .ci-save").last().click(); await wait(p, 1500); } },
  "drawer": { q: "data=demo", run: async p => { await p.locator("#btn-panel, .hdr-buttons button").last().click(); await wait(p, 1500); for (const t of await p.locator("#panel [role=tab], .tabs button, #tabs button").all()) { if (await t.isVisible()) { await t.click(); await wait(p, 900); } } } },
  "sheet-switch": { q: "data=demo", run: async p => { for (const s of ["Blackies", "Huntington", "Blackies"]) { if (p.viewportSize().width < 761 && await p.locator(".sheet-x").isVisible()) { await p.locator(".sheet-x").click(); await wait(p, 900); } await chip(p, s); await wait(p, 2500); } } },
  "sheet-all": { q: "data=demo", run: async p => { await chip(p, "Blackies"); await wait(p, 2500); await p.evaluate(() => { const e = document.querySelector("#sheet-body"); e.scrollTop = e.scrollHeight; }); await wait(p, 2500); } },
  "drawer-to-sheet": { q: "data=demo", run: async p => { if (p.viewportSize().width < 761) return; await p.locator("#btn-panel, .hdr-buttons button").last().click(); await wait(p, 1500); await chip(p, "Blackies"); await wait(p, 2500); await p.locator("#btn-panel, .hdr-buttons button").last().click(); await wait(p, 1500); } },
  "theme": { q: "data=demo", run: async p => { await p.locator("#btn-theme").click(); await wait(p, 1500); } },
};
const observe = () => {
  window.__shifts = []; window.__phase = "load";
  const name = n => { if (!n) return "(gone)"; if (n.nodeType === 3) n = n.parentElement; const one = e => e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + [...e.classList].slice(0, 3).map(c => "." + c).join(""); const o = []; for (let e = n, i = 0; e && e.tagName && i < 3; e = e.parentElement, i++) o.unshift(one(e)); return o.join(" > "); };
  const flash = r => { const d = document.createElement("div"); d.style.cssText = `position:fixed;z-index:2147483646;pointer-events:none;outline:3px solid red;left:${r.x}px;top:${r.y}px;width:${r.width}px;height:${r.height}px;transition:opacity .3s 1s`; document.documentElement.appendChild(d); requestAnimationFrame(() => requestAnimationFrame(() => d.style.opacity = 0)); setTimeout(() => d.remove(), 1500); };
  const box = r => [r.x, r.y, r.width, r.height].map(Math.round);
  new PerformanceObserver(l => { for (const e of l.getEntries()) {
    window.__shifts.push({ t: Math.round(e.startTime), v: e.value, input: e.hadRecentInput, phase: window.__phase, src: e.sources.map(s => ({ node: name(s.node), hit: !!(s.node && (s.node.nodeType === 3 ? s.node.parentElement : s.node).closest("a, button, input, [role=button], [role=tab]")), from: box(s.previousRect), to: box(s.currentRect) })) });
    e.sources.forEach(s => flash(s.currentRect));
  } }).observe({ type: "layout-shift", buffered: true });
};
const cls = L => { let best = 0, sum = 0, t0 = -1e9, last = -1e9; for (const s of L.filter(s => !s.input)) { if (s.t - last > 1000 || s.t - t0 > 5000) { sum = 0; t0 = s.t; } sum += s.v; last = s.t; best = Math.max(best, sum); } return best; };
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch({ args: ["--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const work = [], res = [];
  for (const [n, f] of Object.entries(FLOWS)) for (const w of [390, 1440]) if (only.test(`${n}-${w}`)) work.push([n, f, w]);
  await Promise.all(Array.from({ length: jobs }, async () => { for (let j; (j = work.shift());) {
    const [n, f, w] = j, mob = w === 390, id = `${n}-${w}`, size = mob ? { width: 390, height: 844 } : { width: 1440, height: 900 };
    const c = await b.newContext({ viewport: size, isMobile: mob, hasTouch: mob, timezoneId: "America/Los_Angeles", recordVideo: { dir: OUT, size } });
    const p = await c.newPage(); let err = ""; p.on("pageerror", e => err += e.message + "; ");
    await p.clock.setFixedTime(new Date("2026-12-18T08:05:00-08:00"));
    await p.addInitScript(observe);
    const cdp = await c.newCDPSession(p);
    await cdp.send("Network.enable"); await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
    await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 562.5, downloadThroughput: 1.6e6 * .9 / 8, uploadThroughput: 750e3 * .9 / 8 });
    if (mob) await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
    await p.route(u => u.hostname !== "127.0.0.1", async r => { const u = new URL(r.request().url()); await new Promise(x => setTimeout(x, 700));
      if (u.host === "unpkg.com" && ML) return r.fulfill({ path: path.join(ML, path.basename(u.pathname)) });
      if (u.pathname.includes("styles")) return r.fulfill({ json: { version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": "#16222b" } }] }, headers: { "access-control-allow-origin": "*" } });
      return r.fulfill({ status: 503, body: "", headers: { "access-control-allow-origin": "*" } }); });
    try {
      await p.goto(BASE + (f.page || "/?lag=1&" + f.q), { waitUntil: "load", timeout: 60000 });
      if (f.early) { await f.early(p); }
      if (!f.page) await p.waitForFunction(() => { const e = document.querySelector("#homestrip"); return e && e.innerText.trim() && !e.querySelector(".wait"); }, null, { timeout: 40000 });
      await p.evaluate(() => document.querySelector("#breakbar")?.remove());
      await wait(p, 3000);
      if (f.run) { await p.evaluate(() => { window.__phase = "flow"; }); await f.run(p); }
    } catch (e) { err += e.message.split("\n")[0]; }
    const S = await p.evaluate(() => window.__shifts).catch(() => []);
    const v = p.video(); await c.close(); if (v) fs.renameSync(await v.path(), path.join(OUT, id + ".webm"));
    res.push({ id, err, S });
    console.log(id, "load CLS", cls(S.filter(s => s.phase === "load")).toFixed(4), "shifts", S.length, err);
  } }));
  await b.close(); res.sort((a, b) => a.id < b.id ? -1 : 1);
  const f4 = r => `[${r.join(",")}]`;
  fs.writeFileSync(path.join(OUT, "report" + (process.argv[3] ? "-" + process.argv[3].replace(/\W+/g, "") : "") + ".md"), "| Page | CLS on load | Shifts | Moved a control | After input |\n|---|---|---|---|---|\n" + res.map(r => `| ${r.id} | ${cls(r.S.filter(s => s.phase === "load")).toFixed(4)} | ${r.S.length} | ${r.S.filter(s => s.src.some(x => x.hit)).length} | ${r.S.filter(s => s.input).length} |`).join("\n") + "\n\n" + res.map(r => `## ${r.id} ${r.err}\n` + r.S.map(s => `- ${s.phase} ${s.t} ms, ${s.v.toFixed(5)}${s.input ? " (after input)" : ""}\n` + s.src.map(x => `  - ${x.hit ? "CONTROL " : ""}\`${x.node}\` ${f4(x.from)} -> ${f4(x.to)}`).join("\n")).join("\n")).join("\n\n"));
})();
