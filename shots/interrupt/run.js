// Interrupts every surface at 30% and 70% of its motion and looks for jumps.
//   node shots/break-ui/serve.js   then   MAPLIBRE=<maplibre-gl/dist> node shots/interrupt/run.js [filter]
// SLOW=4 stretches the CSS motion so a jump is easy to see; SLOW=1 is full speed. REDUCE=1 for reduced motion.
const { chromium } = require("playwright"), path = require("path");
const BASE = process.env.BASE || "http://127.0.0.1:8475", ML = process.env.MAPLIBRE, SLOW = +(process.env.SLOW || 4), only = new RegExp(process.argv[2] || ".");
const D2 = 240 * SLOW, D3 = 340 * SLOW, wait = (p, ms) => p.waitForTimeout(ms);
async function open(b, q) {
  const c = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, timezoneId: "America/Los_Angeles", reducedMotion: process.env.REDUCE ? "reduce" : "no-preference" });
  const p = await c.newPage(); p.errs = []; p.on("pageerror", e => p.errs.push(e.message));
  await p.addInitScript(() => {
    const D = Date, off = D.parse("2026-12-18T08:05:00-08:00") - D.now(); // fixed day, running clock
    window.Date = class extends D { constructor(...a) { a.length ? super(...a) : super(D.now() + off); } static now() { return D.now() + off; } };
    window.__rec = (sel, ms) => new Promise(r => { const e = document.querySelector(sel), t0 = performance.now(), o = []; const f = () => { const s = getComputedStyle(e), m = new DOMMatrix(s.transform), x = sel === ".tabs-pill" ? e.getBoundingClientRect().x : m.m41; o.push([Math.round(performance.now() - t0), +m.m42.toFixed(1), +x.toFixed(1), +(+s.opacity).toFixed(3), window.__mark || 0]); performance.now() - t0 < ms ? requestAnimationFrame(f) : r(o); }; f(); });
  });
  await p.route(u => u.hostname !== "127.0.0.1", r => { const u = new URL(r.request().url()); if (u.host === "unpkg.com" && ML) return r.fulfill({ path: path.join(ML, path.basename(u.pathname)) }); if (u.pathname.includes("styles")) return r.fulfill({ json: { version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": "#16222b" } }] }, headers: { "access-control-allow-origin": "*" } }); return r.fulfill({ status: 503, body: "", headers: { "access-control-allow-origin": "*" } }); });
  await p.goto(`${BASE}/?${q}`, { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => { const e = document.querySelector("#homestrip"); return e && e.innerText.trim() && !e.querySelector(".wait") && !document.querySelector("#intro"); }, null, { timeout: 20000 });
  await p.addStyleTag({ content: `:root,html[data-theme]{--dur-2:${D2}ms!important;--dur-3:${D3}ms!important}#breakbar{display:none!important}` }); await wait(p, 500); return p;
}
const click = (p, s) => p.evaluate(s => { window.__mark = (window.__mark || 0) + 1; const e = document.querySelector(s); e.click(); }, s);
const esc = p => p.keyboard.press("Escape");
// biggest one-frame move in the two frames after each interruption, next to the biggest anywhere else
function jump(rec, k) {
  let at = 0, other = 0; const v = r => k === "y" ? r[1] : k === "x" ? r[2] : r[3];
  for (let i = 1; i < rec.length; i++) { const dt = Math.max(16, rec[i][0] - rec[i - 1][0]), d = Math.abs(v(rec[i]) - v(rec[i - 1])) / dt * 16; const near = rec[i][4] > 1 && (rec[i][4] !== rec[i - 1][4] || (i > 1 && rec[i][4] !== rec[i - 2][4])); if (near) at = Math.max(at, d); else other = Math.max(other, d); }
  return `${k}: ${at.toFixed(k === "o" ? 3 : 1)} at the interruption, ${other.toFixed(k === "o" ? 3 : 1)} elsewhere`;
}
async function reverse(p, sel, a, b, dur, keys, log, name) {
  for (const f of [.3, .7]) { await p.evaluate(() => { window.__mark = 0; }); const r = p.evaluate(([s, ms]) => window.__rec(s, ms), [sel, dur * 2.2]); await a(); await wait(p, dur * f); await b(); const rec = await r; log(`${name} at ${f * 100}%`, keys.map(k => jump(rec, k)).join(" | ")); await wait(p, 200); }
}
const T = {
  async sheet(p, log) {
    const chip = () => click(p, "#homestrip .hs-chip"), x = () => click(p, ".sheet-x");
    await chip(); await wait(p, D3 + 200); await x(); await wait(p, D2 + 200);
    await reverse(p, "#sheet", chip, x, D3, ["y"], log, "close while opening");
    await chip(); await wait(p, D3 + 300);
    await reverse(p, "#sheet", x, chip, D2, ["y"], log, "open while closing");
    for (let i = 0; i < 5; i++) { await click(p, i % 2 ? "#homestrip .hs-chip" : ".sheet-x"); await wait(p, 60); }
    await wait(p, D3 + 200); log("5 quick toggles, last = close", await p.evaluate(() => [document.querySelector("#sheet").classList.contains("open"), document.body.className].join(" ")));
    await p.locator("#homestrip .hs-chip").first().focus(); await p.keyboard.press("Enter"); await wait(p, D3 * .4); await esc(p); await wait(p, 80);
    log("Escape halfway: open?, focus", await p.evaluate(() => [document.querySelector("#sheet").classList.contains("open"), (document.activeElement.className || document.activeElement.tagName)].join(", ")));
    await wait(p, D3); await chip(); await wait(p, D3 + 200); await x(); await wait(p, D2 * .15);
    log("tap behind while closing lands on", await p.evaluate(() => { const r = document.querySelector("#homestrip .hs-chip").getBoundingClientRect(), e = document.elementFromPoint(r.x + 40, r.y + 20); return (e.closest("#homestrip,#sheet,#sheet-scrim,#map") || e).id; }));
  },
  async drag(p, log) {
    await click(p, "#homestrip .hs-chip"); await wait(p, D3 * .5);
    const y0 = await p.evaluate(() => new DOMMatrix(getComputedStyle(document.querySelector("#sheet")).transform).m42), h = await p.locator(".sheet-handle").boundingBox();
    await p.mouse.move(h.x + 20, h.y - 4); await p.mouse.down(); await wait(p, 60); const y1 = await p.evaluate(() => new DOMMatrix(getComputedStyle(document.querySelector("#sheet")).transform).m42);
    await wait(p, 200); const y2 = await p.evaluate(() => new DOMMatrix(getComputedStyle(document.querySelector("#sheet")).transform).m42);
    await p.mouse.move(h.x + 20, h.y - 64, { steps: 3 }); const y3 = await p.evaluate(() => new DOMMatrix(getComputedStyle(document.querySelector("#sheet")).transform).m42);
    await p.mouse.up(); await wait(p, D3 + 200);
    log("grab while opening", `y ${y0.toFixed(0)} -> held ${y1.toFixed(0)}, ${y2.toFixed(0)} -> finger up 60 ${y3.toFixed(0)} -> ` + await p.evaluate(() => [document.querySelector("#sheet").classList.contains("open"), getComputedStyle(document.querySelector("#sheet")).transform].join(" ")));
  },
  async drawer(p, log) {
    const t = () => click(p, "#btn-panel");
    await reverse(p, "#panel", t, t, D3, ["x", "y", "o"], log, "close while opening");
    await t(); await wait(p, D3 + 200); await reverse(p, "#panel", t, t, D2, ["x", "y", "o"], log, "open while closing"); await t(); await wait(p, D2 + 100);
    for (let i = 0; i < 5; i++) { await t(); await wait(p, 60); } await wait(p, D3 + 200); log("5 quick toggles, last = open", "hidden: " + await p.evaluate(() => document.body.classList.contains("panel-hidden")));
    await p.evaluate(() => { window.__mark = 0; }); const r = p.evaluate(ms => window.__rec(".tabs-pill", ms), D2 * 2); const tab = i => p.evaluate(i => { window.__mark++; document.querySelectorAll("[data-tab=layers],[data-tab=sources]")[i].click(); }, i); await tab(1); await wait(p, D2 * .4); await tab(0); log("tab pill turned back", jump(await r, "x") + ", moved " + (await r).some((q, i, a) => i && q[2] !== a[0][2])); log("active", await p.evaluate(() => document.querySelector(".tab.active").id));
  },
  async search(p, log) {
    for (let i = 0; i < 5; i++) { await p.evaluate(i => { i % 2 ? document.querySelector(".so-cancel").click() : document.querySelector("#btn-search").click(); }, i); await wait(p, 50); }
    await wait(p, D2); log("5 quick toggles, last = open", await p.evaluate(() => [document.querySelector("#so-inwrap").hidden, document.activeElement.className].join(" ")));
    await esc(p); await wait(p, 100); log("Escape", await p.evaluate(() => ["closed " + document.querySelector("#so-inwrap").hidden, "focus " + (document.activeElement.id || document.activeElement.tagName)].join(", ")));
  },
  async cicard(p, log) {
    for (const [n, act, f] of [["dismiss while it enters", "[data-cic='nosurf']", .3], ["dismiss while it enters", "[data-cic='nosurf']", .7], ["open a sheet while it enters", "#homestrip .hs-chip", .5]]) {
      const q = await open(p.context().browser(), "data=worst&lag=1"); await q.evaluate(() => { window.__mark = 1; });
      const seen = await q.waitForFunction(() => { const e = document.querySelector("#cicard"); return e && e.style.display !== "none" && e.innerText.trim(); }, null, { timeout: 12000, polling: 16 }).catch(() => 0);
      if (!seen) { log(n, "card never came"); continue; }
      const r = q.evaluate(ms => window.__rec("#cicard", ms), D2 * 2); await wait(q, D2 * f); await click(q, act); const rec = await r; log(`${n} at ${f * 100}%`, ["y", "o"].map(k => jump(rec.filter(q => q[0] < D2 * f + 250), k)).join(" | ") + ` | gone after: ${await q.evaluate(() => { const e = document.querySelector("#cicard"); return e.style.display === "none" || getComputedStyle(e).opacity === "0"; })}`); await q.context().close();
    }
  },
  async map(p, log) {
    const cam = () => p.evaluate(() => { const m = window.__socalMap, c = m.getCenter(); return [c.lng.toFixed(4), c.lat.toFixed(4), m.getZoom().toFixed(2), m.getPitch().toFixed(0), m.getBearing().toFixed(0)].join(" "); });
    const home = await cam();
    const tilt = () => click(p, "#tiltbtn"); await tilt(); await wait(p, 100); await tilt(); await wait(p, 700); log("2D then 3D 100 ms later", `${home} -> ${await cam()} label ${await p.locator("#tiltbtn").innerText()}`);
    for (let i = 0; i < 5; i++) { await tilt(); await wait(p, 60); } await wait(p, 700); log("5 quick taps from 3D (should end flat)", await cam()); if (await p.locator("#tiltbtn").innerText() === "3D") await tilt(); await wait(p, 700);
    await click(p, "#homestrip .hs-chip"); await wait(p, 900); const settled = await cam(); await click(p, "[data-spotview]"); await wait(p, 700); await click(p, ".sv-exit"); await wait(p, 700); log("spot view, exit after it settled", `${settled} -> ${await cam()}`);
    const far = () => p.evaluate(() => window.__socalMap.jumpTo({ center: [-117.6, 33.4], zoom: 11 }));
    await click(p, ".sheet-x"); await wait(p, D2 + 100); await far(); await click(p, "#homestrip .hs-chip"); await wait(p, 900); const want = await cam();
    await click(p, ".sheet-x"); await wait(p, D2 + 100); await far(); await click(p, "#homestrip .hs-chip"); await wait(p, 120); await click(p, "[data-spotview]"); await wait(p, 700); await click(p, ".sv-exit"); await wait(p, 700); log("spot view opened while the map still moves, then exit (should match)", `${want} -> ${await cam()}`);
    await click(p, "[data-spotview]"); await wait(p, 700); await click(p, ".sv-exit"); await wait(p, 100); await click(p, "[data-spotview]"); await wait(p, 100); await click(p, ".sv-exit"); await wait(p, 700); log("exit, enter, exit 100 ms apart (should match)", await cam());
  },
};
(async () => {
  const b = await chromium.launch({ args: ["--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"] }), names = Object.keys(T).filter(n => only.test(n));
  await Promise.all([0, 1].map(async () => { for (let n; (n = names.shift());) { const out = []; let p; try { p = await open(b, n === "cicard" ? "data=empty" : "data=demo"); await T[n](p, (k, v) => out.push(`  ${k}: ${v}`)); } catch (e) { out.push("  FAILED " + e.message.split("\n")[0]); } console.log(`${n}\n${out.join("\n")}\n  page errors: ${p ? p.errs.length : "-"}`); if (p) await p.context().close(); } }));
  await b.close();
})();
