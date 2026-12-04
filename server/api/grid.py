"""Vercel serverless function: GET /api/grid.

Serves the 9x6 offshore model grid the map's flow field and swell wash
are drawn from (Open-Meteo Marine swell + Forecast wind, hourly, six
days). Fetching it here, once per cache window for every visitor
combined, replaces two multi-location calls from every phone at every
load, which is what used to trip Open-Meteo rate limits and leave the
map with no field at all. The response shape is exactly what the
client used to build for itself: {"mar": [...], "wx": [...]}.
"""

import json
import time
import urllib.request
from http.server import BaseHTTPRequestHandler

# Must match FLOW_BOX / FLOW_NX / FLOW_NY in docs/surf.js.
LAT0, DLAT, NY = 33.12, 0.14, 6
LON0, DLON, NX = -118.62, 0.16, 9

_cache = {"body": None, "at": 0}
CACHE_TTL = 1800

ALLOWED_ORIGINS = ("https://lincolnbeard.github.io", "null")


def cors_origin(headers):
    o = headers.get("Origin") or ""
    if o in ALLOWED_ORIGINS or o.startswith("http://localhost") or o.startswith("http://127.0.0.1"):
        return o
    return None


def _fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "socal-coast-api"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def grid_body():
    if _cache["body"] and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["body"]
    lats = ",".join(f"{LAT0 + y * DLAT:.4f}" for y in range(NY) for x in range(NX))
    lons = ",".join(f"{LON0 + x * DLON:.4f}" for y in range(NY) for x in range(NX))
    qs = f"latitude={lats}&longitude={lons}"
    try:
        mar = _fetch(f"https://marine-api.open-meteo.com/v1/marine?{qs}&hourly=wave_height,swell_wave_height,swell_wave_period,swell_wave_direction&forecast_days=6&timezone=America%2FLos_Angeles")
        wx = _fetch(f"https://api.open-meteo.com/v1/forecast?{qs}&hourly=wind_speed_10m,wind_direction_10m&forecast_days=6&timezone=America%2FLos_Angeles&wind_speed_unit=mph")
        body = json.dumps({"mar": mar, "wx": wx}).encode()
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
            body = grid_body()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._cors()
            self.send_header("Cache-Control", "public, s-maxage=1800, stale-while-revalidate=3600")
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
