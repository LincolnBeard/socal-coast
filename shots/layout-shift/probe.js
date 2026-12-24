// Dev only: where the controls sit before and after each tap. Catches moves
// the browser's own measure misses, because the app redraws those elements.
//   MAPLIBRE=<dist folder> node shots/layout-shift/probe.js
const { chromium } = require("playwright"), path = require("path"), ML = process.env.MAPLIBRE;
const KEYS = { close: ".sheet-x", star: "#sheet-card .star", hours: "#sheet-card .dl-strip", spotview: "#sheet-card .sv-open", checkin: "#sheet-card .ci-open", save: "#sheet-save .save-btn", rows: "#sheet-all .arow", chip1: "#homestrip .hs-chip:nth-child(1)", chip2: "#homestrip .hs-chip:nth-child(2)", size: ".ci-col", ciSave: "[data-ci-save]", scale: "#scrub .lv-scale", github: ".maplibregl-ctrl-bottom-right" };
const pos = p => p.evaluate(K => { const o = {}, sh = document.querySelector("#sheet"); for (const k in K) { const e = document.querySelector(K[k]); if (!e || !e.getClientRects().length) continue; const r = e.getBoundingClientRect(); o[k] = [r.x, r.y, r.width].map(Math.round); } return o; }, KEYS);
const diff = (a, b) => Object.keys(b).filter(k => a[k] && a[k].some((v, i) => Math.abs(v - b[k][i]) > 1)).map(k => `${k} ${a[k]} -> ${b[k]}`).join("; ") || "still";
const CASES = {
  "tap hours": ["data=demo", async (p, step) => { await p.locator("#homestrip .hs-chip").first().click(); await p.waitForTimeout(900); for (const i of [3, 9, 14]) await step("hour " + i, () => p.locator("#sheet-card .dl-c").nth(i).click()); }],
  "tap hours, rain feed down": ["data=demo&fail=gauges", async (p, step) => { await p.locator("#homestrip .hs-chip").first().click(); await p.waitForTimeout(900); for (const i of [3, 9]) await step("hour " + i, () => p.locator("#sheet-card .dl-c").nth(i).click()); }],
  "tap hours, dirty water": ["data=worst", async (p, step) => { await p.locator("#homestrip .hs-chip", { hasText: "San Clemente Pier" }).click(); await p.waitForTimeout(900); for (const i of [3, 9]) await step("hour " + i, () => p.locator("#sheet-card .dl-c").nth(i).click()); }],
  "lever": ["data=demo", async (p, step) => { for (const v of [10, 33, 57, 81, 105, 140]) await step("hour " + v, () => p.locator("#sc-range").fill(String(v))); }],
  "star": ["data=demo", async (p, step) => { await p.locator("#homestrip .hs-chip").first().click(); await p.waitForTimeout(900); await step("unstar", () => p.locator("#sheet-card .star").click()); await step("star", () => p.locator("#sheet-card .star").click()); }],
  "check-in": ["data=demo", async (p, step) => { await p.locator("#homestrip .hs-chip").nth(1).click(); await p.waitForTimeout(900); await p.locator("[data-ci]").first().click(); await p.waitForTimeout(500); await step("rate", () => p.locator("[data-ci-rate=right]").click()); await step("size", () => p.locator("[data-ci-size='2']").click()); }],
  "open while loading": ["data=demo&lag=1", async (p, step) => { await step("data lands", () => p.waitForFunction(() => document.querySelector("#sheet-card .dl-strip"), null, { timeout: 20000 })); }, async p => { await p.waitForSelector(".pin"); await p.evaluate(() => document.querySelector(".pin").click()); await p.waitForTimeout(900); }],
  "other spot": ["data=demo&lag=1", async (p, step) => { await p.evaluate(() => document.querySelector(".lpin").click()); await p.waitForTimeout(900); await step("data lands", () => p.waitForFunction(() => document.querySelector("#sheet-card .dl-strip"), null, { timeout: 20000 })); }],
  "other spot before the coast loads": ["data=demo&lag=1", async (p, step) => { await step("spot lands", () => p.waitForFunction(() => document.querySelector("#sheet-card .dl-strip"), null, { timeout: 20000 })); await step("coast lands", () => p.waitForFunction(() => document.querySelector("#homestrip .hs-chip:not(.wait)"), null, { timeout: 20000 })); }, async p => { await p.waitForSelector(".lpin"); await p.evaluate(() => document.querySelector(".lpin").click()); await p.waitForTimeout(900); }],
  "other spot, creek": ["data=worst&lag=1", async (p, step) => { await p.locator("#homestrip .hs-chip", { hasText: "River" }).click(); await p.waitForTimeout(900); await step("data lands", () => p.waitForFunction(() => !/LOADING/i.test(document.querySelector("#sheet-card").innerText), null, { timeout: 20000 })); }],
};
(async () => {
  const b = await chromium.launch({ args: ["--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"] }), work = Object.entries(CASES), out = {};
  await Promise.all([1, 2, 3].map(async () => { for (let j; (j = work.shift());) {
    const [n, [q, run, early]] = j, L = out[n] = [];
    const c = await b.newContext({ viewport: { width: 390, height: +process.env.H || 844 }, isMobile: true, hasTouch: true, timezoneId: "America/Los_Angeles", reducedMotion: "reduce" }), p = await c.newPage();
    await p.clock.setFixedTime(new Date("2026-12-18T08:05:00-08:00"));
    await p.route(u => u.hostname !== "127.0.0.1", r => { const u = new URL(r.request().url()); return u.host === "unpkg.com" && ML ? r.fulfill({ path: path.join(ML, path.basename(u.pathname)) }) : u.pathname.includes("styles") ? r.fulfill({ json: { version: 8, sources: {}, layers: [] }, headers: { "access-control-allow-origin": "*" } }) : r.fulfill({ status: 503, body: "" }); });
    try {
      await p.goto((process.env.BASE || "http://127.0.0.1:8475") + "/?" + q); await p.addStyleTag({ content: "#breakbar{display:none!important}" });
      if (early) await early(p); else { await p.waitForFunction(() => document.querySelector("#homestrip .hs-chip:not(.wait)"), null, { timeout: 20000 }); await p.waitForTimeout(600); }
      await run(p, async (name, act) => { const a = await pos(p); await act(); await p.waitForTimeout(500); L.push(`  ${name}: ${diff(a, await pos(p))}`); });
    } catch (e) { L.push("  FAILED " + e.message.split("\n")[0]); }
    await c.close();
  } }));
  for (const n in CASES) console.log(n + "\n" + out[n].join("\n")); await b.close();
})();
