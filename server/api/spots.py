"""Vercel serverless function: GET /api/spots.

Serves the measured buoy reading per spot: the only part of the
engine's document the app renders. The engine's internals (runoff
detail, scoring inputs, gauge picks, NWS parse) stay server-side;
the archive collector uses coast.build() in-process and is
unaffected. Warm invocations reuse a 10 minute in-memory cache, and
the Cache-Control header lets the Vercel edge cache responses.

CORS is an allowlist: the app's own origin, local development, and
the "null" origin of a locally opened file. Other websites do not
get to run on this API from a browser.
"""

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import coast  # noqa: E402

_cache = {"body": None, "at": 0}
CACHE_TTL = 600

ALLOWED_ORIGINS = ("https://lincolnbeard.github.io", "null")
BUOY_FIELDS = ("station", "swell_ft", "swell_period", "swell_dir",
               "wvht_ft", "windwave_ft", "lat", "lon", "wtmp_f", "time_utc")


def cors_origin(headers):
    o = headers.get("Origin") or ""
    if o in ALLOWED_ORIGINS or o.startswith("http://localhost") or o.startswith("http://127.0.0.1"):
        return o
    return None


def public_doc(doc):
    spots = []
    for s in doc.get("spots") or []:
        b = s.get("buoy") or {}
        spots.append({"name": s.get("name"),
                      "buoy": {k: b.get(k) for k in BUOY_FIELDS} if b else None,
                      "outlook": s.get("outlook"),
                      "mop": s.get("mop")})
    return {"updated": doc.get("updated"), "spots": spots}


def spots_body():
    if _cache["body"] and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["body"]
    try:
        body = json.dumps(public_doc(coast.build())).encode()
        _cache.update(body=body, at=time.time())
        return body
    except Exception:
        if _cache["body"]:
            return _cache["body"]
        raise


class handler(BaseHTTPRequestHandler):
    def _cors(self):
        # Vary goes out unconditionally: a response cached without it
        # would be served to other origins by the edge cache.
        self.send_header("Vary", "Origin")
        o = cors_origin(self.headers)
        if o:
            self.send_header("Access-Control-Allow-Origin", o)

    def do_GET(self):
        try:
            body = spots_body()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._cors()
            self.send_header("Cache-Control", "public, s-maxage=600, stale-while-revalidate=3600")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            body = json.dumps({"error": str(e)}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self._cors()
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *a):
        pass
