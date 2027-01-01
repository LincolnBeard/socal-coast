// The county posting history line: shown only at breaks the county has posted,
// and never moves the card. Needs shots/break-ui/serve.js running.
//   MAPLIBRE=<maplibre-gl dist> node shots/county-history/run.js
const { chromium } = require("playwright"), path = require("path"), fs = require("fs");
const ML = process.env.MAPLIBRE, BASE = process.env.BASE || "http://127.0.0.1:8475", OUT = path.join(__dirname, "../../out/county-history");
const CASES = [ // name, break, width, query, history (undefined: the real file, null: 404)
  ["doheny", "Doheny State Beach", 390, "data=demo"], ["doheny-wet", "Doheny State Beach", 390, "data=worst"], ["doheny-desktop", "Doheny State Beach", 1440, "data=demo"], ["doheny-320", "Doheny State Beach", 320, "data=demo"],
  ["wedge", "The Wedge", 390, "data=demo"], ["seal", "Seal Beach Pier", 390, "data=demo"],
  ["salt-none", "Salt Creek", 390, "data=demo"], ["low30s-none", "Newport, low 30s", 390, "data=demo", { v: 1, first: "2026-12-03", last: "2026-12-31", read: 26, unread: 3, breaks: { "36th Street": 4, "40th Street": 4 } }],
  ["one", "The Wedge", 390, "data=demo", { v: 1, first: "2026-12-31", last: "2027-01-01", read: 1, unread: 1, breaks: { "The Wedge": 1 } }],
  ["year", "The Wedge", 390, "data=demo", { v: 1, first: "2026-12-03", last: "2027-11-30", read: 350, unread: 0, breaks: { "The Wedge": 12 } }],
  ["missing", "The Wedge", 390, "data=demo", null], ["early", "Doheny State Beach", 390, "data=demo&lag=1", undefined, true],
];
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch({ args: ["--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const one = async ([n, spot, w, q, hist, early]) => {
    const c = await b.newContext({ viewport: { width: w, height: w > 700 ? 900 : 844 }, deviceScaleFactor: 2, isMobile: w < 700, hasTouch: w < 700, timezoneId: "America/Los_Angeles", reducedMotion: "reduce" }), p = await c.newPage(), errs = [];
    p.on("pageerror", e => errs.push(e.message));
    await p.route(u => u.hostname !== "127.0.0.1", r => { const u = new URL(r.request().url()); return u.host === "unpkg.com" ? r.fulfill({ path: path.join(ML, path.basename(u.pathname)) }) : u.pathname.includes("styles") ? r.fulfill({ json: { version: 8, sources: {}, layers: [] }, headers: { "access-control-allow-origin": "*" } }) : r.fulfill({ status: 503, body: "" }); });
    if (hist !== undefined) await p.route("**/county-history.json", r => hist ? r.fulfill({ json: hist }) : r.fulfill({ status: 404, body: "" }));
    await p.goto(`${BASE}/?${q}`); await p.waitForSelector(".lpin");
    if (!early) await p.waitForFunction(() => document.querySelector("#homestrip .hs-chip:not(.wait)"), null, { timeout: 20000 });
    await p.evaluate(s => { const e = [...document.querySelectorAll(".lpin, .pin, [data-hs]")].find(x => (x.getAttribute("aria-label") || x.title || x.textContent).includes(s)); window.__hit = !!e; if (e) e.click(); }, spot);
    if (!await p.evaluate(() => window.__hit)) { // main spots: through search
      await p.locator("#btn-search:visible, #searchfield:visible").first().click(); await p.locator(".so-in").fill(spot); await p.waitForTimeout(700); await p.locator(".so-results button").first().click();
    }
    await p.waitForSelector("#sheet-card .water", { timeout: 15000 });
    const h0 = await p.evaluate(() => document.querySelector("#sheet-card .water").offsetHeight); await p.waitForTimeout(3000);
    const r = await p.evaluate(() => { const e = document.querySelector("#sheet-card .w-hist"), x = document.querySelector("#sheet-card .water"); const s = e && getComputedStyle(e); return { title: document.querySelector("#sheet-card h2, #sheet-card h3")?.textContent, hist: e && e.textContent, font: s && s.fontSize + " " + s.color, over: e && e.scrollWidth > e.clientWidth, h: x.offsetHeight, water: x.innerText }; });
    await p.locator("#sheet-card .water").scrollIntoViewIfNeeded(); await p.screenshot({ path: path.join(OUT, n + ".png") });
    console.log(n, JSON.stringify(r.title), "|", r.hist, "|", r.font, "overflow", r.over, "height", h0, "->", r.h, "errors", errs.length, errs[0] || ""); if (/wet|^doheny$/.test(n)) console.log(r.water);
    await c.close();
  };
  for (let i = 0; i < CASES.length; i += 4) await Promise.all(CASES.slice(i, i + 4).map(x => one(x).catch(e => console.log(x[0], "FAILED", e.message.split("\n")[0]))));
  await b.close();
})();
