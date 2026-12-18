"""Vercel serverless function: GET /api/partitions.

Per-break wave components partitioned from the CDIP MOP nowcast
spectrum (brief: research/PARTITION_TILE_BRIEF.md). Values in meters,
model time per break in "t"; displays credit CDIP per its terms.
Same CORS allowlist and caching pattern as /api/mop: in-process
cache plus CDN s-maxage with stale-while-revalidate, so a cold
spectra fetch (measured about 5 s for all 36 points) is paid once
per cache window, never per client.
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


def cors_origin(headers):
    o = headers.get("Origin") or ""
    if o in ALLOWED_ORIGINS or o.startswith("http://localhost") or o.startswith("http://127.0.0.1"):
        return o
    return None


def partitions_body():
    if _cache["body"] and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["body"]
    try:
        body = json.dumps(coast.all_partitions()).encode()
        _cache.update(body=body, at=time.time())
        return body
    except Exception:
        if _cache["body"]:
            return _cache["body"]
        raise


class handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Vary", "Origin")
        o = cors_origin(self.headers)
        if o:
            self.send_header("Access-Control-Allow-Origin", o)

    def do_GET(self):
        try:
            body = partitions_body()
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
