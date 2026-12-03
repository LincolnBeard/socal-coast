"""Vercel serverless function: GET /api/county.

Live OC Health beach postings (closures, warnings, advisories) from
ocbeachinfo.com, parsed by coast.county_status. The frontend matches
its creek and river-mouth spots against the postings text. Cached 30
minutes in memory and at the edge; county postings change slowly.
"""

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import coast  # noqa: E402

_cache = {"body": None, "at": 0}
CACHE_TTL = 1800


def county_body():
    if _cache["body"] and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["body"]
    try:
        body = json.dumps(coast.county_status()).encode()
        _cache.update(body=body, at=time.time())
        return body
    except Exception:
        if _cache["body"]:
            return _cache["body"]
        raise


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            body = county_body()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "public, s-maxage=1800, stale-while-revalidate=3600")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            body = json.dumps({"ok": False, "error": str(e)}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *a):
        pass
