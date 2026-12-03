#!/usr/bin/env python3
"""Standalone HTTP wrapper around coast.py, for any host that runs
Python (a small VPS, Render, Fly.io, a home machine).

Run:  PORT=8791 python3 coast_server.py
GET /api/spots   -> the coast.build() document
GET /api/health  -> {"ok": true}

Responses are cached 10 minutes; on upstream failure the last good
response is served stale rather than an error. On Vercel, api/*.py
serves the same engine instead (see vercel.json).
"""

import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import coast

_cache = {"body": None, "at": 0}
_lock = threading.Lock()
CACHE_TTL = 600


def spots_body():
    with _lock:
        if _cache["body"] and time.time() - _cache["at"] < CACHE_TTL:
            return _cache["body"]
        try:
            body = json.dumps(coast.build()).encode()
            _cache.update(body=body, at=time.time())
            return body
        except Exception:
            if _cache["body"]:
                return _cache["body"]
            raise


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path.startswith("/api/spots"):
                body, ctype = spots_body(), "application/json"
            elif self.path.startswith("/api/health"):
                body, ctype = b'{"ok": true}', "application/json"
            else:
                body, ctype = b"SoCal Coast data server. See /api/spots", "text/plain"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:  # last resort: JSON error, never a hang
            body = json.dumps({"error": str(e)}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8791"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
