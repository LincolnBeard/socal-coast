/* SoCal Coast service worker: offline shell, modern PWA basics.
   Navigations are network-first so a new deploy always lands when
   online; same-origin statics are cache-first (they carry ?v=
   versions, so a new version is a new URL). Cross-origin requests
   (map tiles, weather APIs) are never intercepted. When app.js or
   style.css change without a version bump, bump CACHE here too. */
const CACHE = "socal-shell-v122";
const SHELL = ["./", "./index.html", "./glass.css", "./tokens-dark.css", "./tokens-light.css", "./surf.js", "./style.css", "./app.js", "./config.js", "./icon.svg", "./manifest.webmanifest"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  // Delete every older cache: a global caches.match searches all caches,
  // oldest first, so a stale shell would shadow the new one forever.
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.endsWith("/county-history.json")) return; // changes daily under one name: never cached here
  if (e.request.mode === "navigate") {
    e.respondWith(fetch(e.request).then(r => {
      const cp = r.clone();
      caches.open(CACHE).then(c => c.put("./index.html", cp));
      return r;
    }).catch(() => caches.open(CACHE).then(c => c.match("./index.html"))));
    return;
  }
  e.respondWith(caches.open(CACHE).then(c => c.match(e.request)).then(hit => hit || fetch(e.request).then(r => {
    const cp = r.clone();
    caches.open(CACHE).then(c => c.put(e.request, cp));
    return r;
  })));
});
