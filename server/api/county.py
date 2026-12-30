"""Vercel serverless function: GET /api/county.

Live OC Health beach postings (closures, warnings, advisories) from
ocbeachinfo.com, parsed by coast.county_status. "breaks" maps each
posted break to the county's own words; the frontend also checks its
creek and river-mouth spots against the postings text. Cached 30
minutes in memory and at the edge; county postings change slowly.
When the county page fails, the last good copy stands in for up to
MAX_STALE seconds, then the answer is a 502 and the app says the
status is unavailable.
CORS is the shared allowlist (see api/spots.py).
"""

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import coast  # noqa: E402

_cache = {"body": None, "at": 0, "failed_at": 0, "error": ""}
CACHE_TTL = 1800
MAX_STALE = 6 * 3600
# After a failure, leave the county site alone this long.
RETRY_AFTER = 300

ALLOWED_ORIGINS = ("https://lincolnbeard.github.io", "null")


def cors_origin(headers):
    o = headers.get("Origin") or ""
    if o in ALLOWED_ORIGINS or o.startswith("http://localhost") or o.startswith("http://127.0.0.1"):
        return o
    return None


def county_body():
    age = time.time() - _cache["at"]
    if _cache["body"] and age < CACHE_TTL:
        return _cache["body"]
    if time.time() - _cache["failed_at"] >= RETRY_AFTER:
        try:
            body = json.dumps(coast.county_status()).encode()
            _cache.update(body=body, at=time.time(), failed_at=0, error="")
            return body
        except Exception as e:
            _cache.update(failed_at=time.time(), error=str(e))
    if _cache["body"] and age < MAX_STALE:
        return _cache["body"]
    raise RuntimeError(_cache["error"] or "county status unavailable")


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
            body = county_body()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._cors()
            self.send_header("Cache-Control", "public, s-maxage=1800, stale-while-revalidate=3600")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            body = json.dumps({"ok": False, "error": str(e)}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self._cors()
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *a):
        pass
