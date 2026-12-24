// Dev only: serves docs/ with fixture.js injected ahead of the app's scripts.
//   node shots/break-ui/serve.js [port]   then open http://127.0.0.1:8475/?data=worst
const http = require("http"), fs = require("fs"), path = require("path");
const DOCS = path.join(__dirname, "../../docs"), port = +process.argv[2] || 8475;
const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".png": "image/png", ".json": "application/json", ".webmanifest": "application/manifest+json" };
http.createServer((q, r) => {
  const p = decodeURIComponent(new URL(q.url, "http://x").pathname);
  if (p === "/__fixture.js") { r.writeHead(200, { "Content-Type": "text/javascript", "Cache-Control": "no-store" }); return r.end(fs.readFileSync(path.join(__dirname, "fixture.js"))); }
  const f = path.join(DOCS, p === "/" ? "index.html" : p);
  if (!f.startsWith(DOCS + path.sep) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  let b = fs.readFileSync(f);
  if (f.endsWith("index.html")) b = b.toString().replace("<head>", '<head><script src="/__fixture.js"></script>');
  r.writeHead(200, { "Content-Type": MIME[path.extname(f)] || "application/octet-stream", "Cache-Control": "no-store" }); r.end(b);
}).listen(port, "127.0.0.1", () => console.log(`http://127.0.0.1:${port}/?data=worst`));
