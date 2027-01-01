// Checks that the cold-open intro plays in full before the app shows:
//   MAPLIBRE=<maplibre-gl dist> node shots/intro/run.js [case,case]
// Serves docs/ itself (gzip, demo fixture). Videos land in out/intro/.
const { chromium } = require("playwright"), http = require("http"), fs = require("fs"), path = require("path"), zlib = require("zlib");
const DOCS = path.join(__dirname, "../../docs"), FX = path.join(__dirname, "../break-ui/fixture.js"), ML = process.env.MAPLIBRE, OUT = path.join(__dirname, "../../out/intro");
const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".png": "image/png" };
let deploy = "A";
const G4 = [165, 9e6], SLOW = [562.5, 1.6e6];
const CASES = { // width, height, cpu, network, extras
  desktop: [1440, 900, 1], phone: [390, 844, 4], fast4g: [390, 844, 4, G4], slow4g: [390, 844, 4, SLOW], small: [320, 568, 1],
  still: [390, 844, 1, null, { reduced: true }], tap: [390, 844, 1, null, { tap: true }], nomap: [390, 844, 1, null, { hang: true }],
  noscript: [390, 844, 1, null, { noscript: true }], again: [390, 844, 1, null, { again: true }], deploy: [390, 844, 1, null, { deploy: true }], deployslow: [390, 844, 4, G4, { deploy: true }],
};
const srv = http.createServer((q, r) => {
  const p = new URL(q.url, "http://x").pathname;
  const f = p === "/__fixture.js" ? FX : p.startsWith("/ml/") ? path.join(ML, path.basename(p)) : path.join(DOCS, p === "/" ? "index.html" : p);
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  let b = fs.readFileSync(f);
  if (f.endsWith("index.html")) {
    b = b.toString().replace(/https:\/\/unpkg.com\/maplibre-gl@[\d.]+\/dist\//g, "/ml/");
    if (!/sw=1/.test(q.url)) b = b.replace("<head>", '<head><script src="/__fixture.js"></script>');
  }
  if (p === "/sw.js") b += "\n//" + deploy;
  r.writeHead(200, { "Content-Type": MIME[path.extname(f)] || "application/octet-stream", "Content-Encoding": "gzip", "Cache-Control": "no-store" }); r.end(zlib.gzipSync(b));
});
const probe = () => {
  const n = +(sessionStorage.getItem("__n") || 0); sessionStorage.setItem("__n", n + 1);
  const get = Storage.prototype.getItem; let once = !n; // the fixture marks the intro as seen; undo that on the first load
  Storage.prototype.getItem = function (k) { if (k === "socal-intro" && once) { once = false; return null; } return get.call(this, k); };
  const t0 = performance.timeOrigin, say = (k, v) => console.log("I:" + JSON.stringify([k, Math.round(t0 + performance.now()), v]));
  let was = "", last = 0;
  const look = () => {
    const e = document.getElementById("intro");
    const now = !e || !document.documentElement.classList.contains("intro") ? "gone" : e.classList.contains("in-out") ? "fade" : "up";
    if (e && now === "gone" && document.readyState === "loading") return;
    if (now !== was) {
      was = now; const a = {};
      if (e) for (const x of e.getAnimations({ subtree: true })) if (x.animationName) (a[x.animationName] ??= []).push(Math.round(100 * (x.effect.getComputedTiming().progress ?? 0)));
      const m = window.__socalMap; say(now, { a, map: !!(m && m.loaded()), at: document.documentElement.style.getPropertyValue("--in-at") });
    }
  };
  new MutationObserver(look).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ["class"] });
};
async function run(b, name) {
  const [w, h, cpu, net, o = {}] = CASES[name];
  const c = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 700, hasTouch: w < 700, timezoneId: "America/Los_Angeles", reducedMotion: o.reduced ? "reduce" : "no-preference", serviceWorkers: o.deploy ? "allow" : "block", recordVideo: { dir: OUT, size: { width: w, height: h } } });
  await c.route(u => u.hostname !== "127.0.0.1", r => { const u = new URL(r.request().url()); return u.pathname.includes("styles") ? o.hang ? null : r.fulfill({ json: { version: 8, sources: {}, layers: [] }, headers: { "access-control-allow-origin": "*" } }) : r.fulfill({ status: 503, body: "" }); });
  if (o.noscript) await c.route(/(app|surf)\.js/, () => { });
  const url = `http://127.0.0.1:${srv.address().port}/?data=demo${o.deploy ? "&sw=1" : ""}`;
  const open = async ms => {
    const p = await c.newPage(), ev = [], errs = []; let t0;
    p.on("console", m => { if (m.text().startsWith("I:")) { const [k, t, v] = JSON.parse(m.text().slice(2)); t0 ??= t; ev.push([k, t - t0, v]); } }); p.on("pageerror", e => errs.push(e.message));
    await p.addInitScript(probe);
    const d = await c.newCDPSession(p); await d.send("Network.enable");
    if (net) await d.send("Network.emulateNetworkConditions", { offline: false, latency: net[0], downloadThroughput: net[1] * .9 / 8, uploadThroughput: net[1] * .45 / 8 });
    if (cpu > 1) await d.send("Emulation.setCPUThrottlingRate", { rate: cpu });
    await p.goto(url, { waitUntil: "commit" });
    if (o.tap) { await p.waitForFunction(() => window.__socalMap); await p.waitForTimeout(250); await p.mouse.click(w / 2, h / 2); }
    await p.waitForTimeout(ms);
    if (o.again) { await p.reload(); await p.waitForTimeout(1500); }
    const end = await p.evaluate(() => ({ intro: !!document.querySelector("html.intro #intro"), hit: (e => e && (e.id || e.className || e.tagName))(document.elementFromPoint(innerWidth / 2, innerHeight / 2)) }));
    const v = p.video(); await p.close(); return { ev, errs, end, v };
  };
  if (o.deploy) { const f = await open(3500); f.v && await f.v.delete(); deploy += "B"; }
  const r = await open(name === "slow4g" || o.hang || o.noscript ? 9000 : 5500);
  const vp = await r.v.path(); await c.close(); fs.renameSync(vp, path.join(OUT, name + ".webm"));
  console.log(`${name}: ` + r.ev.map(([k, t, v]) => `${k}@${t}${k === "fade" ? " " + JSON.stringify(v.a) + " map " + v.map : ""}${k === "up" && v.at && v.at !== "0ms" ? " resumed " + v.at : ""}`).join("  ") + `  | end ${JSON.stringify(r.end)} errors ${r.errs.length}${r.errs[0] ? " " + r.errs[0] : ""}`);
}
fs.mkdirSync(OUT, { recursive: true });
srv.listen(0, "127.0.0.1", async () => {
  const b = await chromium.launch({ args: ["--use-gl-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  for (const n of process.argv[2] ? process.argv[2].split(",") : Object.keys(CASES)) await run(b, n).catch(e => console.log(n, "FAILED", e.message.split("\n")[0]));
  await b.close(); srv.close(); process.exit();
});
