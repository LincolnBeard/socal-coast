"""Vercel serverless function: /api/feedback.

POST a verdict feedback record (shape defined by fbRate in
docs/surf.js). Records append as lines to data/feedback/feedback.jsonl
in the private repo, exactly as api/checkin.py does (SOCAL_PRIVATE_REPO
and SOCAL_PRIVATE_GITHUB_TOKEN). Without both, GET reports
configured: false and POST stores nothing; the client keeps its
on-device copy either way, so no tap is ever lost on the device.
"""

import base64
import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

PUBLIC_REPO = "LincolnBeard/socal-coast"
PATH = "data/feedback/feedback.jsonl"
RATINGS = {"better", "right", "worse"}
KEEP = ("v", "ts", "device", "spot", "bucket", "rating",
        "verdict", "swell_ft", "period_s", "runoff")


def _gh(method, url, token, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "User-Agent": "socal-coast-server",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def store():
    """(repo, token) of the private store, or None. The public repo is
    refused even if it is named: records never go there."""
    repo = (os.environ.get("SOCAL_PRIVATE_REPO") or "").strip()
    token = os.environ.get("SOCAL_PRIVATE_GITHUB_TOKEN")
    if not repo or not token or repo.lower() == PUBLIC_REPO.lower():
        return None
    return repo, token


def append_record(rec):
    where = store()
    if not where:
        return False
    repo, token = where
    url = f"https://api.github.com/repos/{repo}/contents/{PATH}"
    sha, existing = None, ""
    try:
        cur = _gh("GET", url, token)
        sha = cur.get("sha")
        existing = base64.b64decode(cur["content"]).decode()
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    body = existing + json.dumps(rec, separators=(",", ":")) + "\n"
    payload = {"message": f"feedback: {rec.get('spot')} {rec.get('rating')}",
               "content": base64.b64encode(body.encode()).decode()}
    if sha:
        payload["sha"] = sha
    _gh("PUT", url, token, payload)
    return True


ALLOWED_ORIGINS = ("https://lincolnbeard.github.io", "null")


def cors_origin(headers):
    o = headers.get("Origin") or ""
    if o in ALLOWED_ORIGINS or o.startswith("http://localhost") or o.startswith("http://127.0.0.1"):
        return o
    return None


class handler(BaseHTTPRequestHandler):
    def _cors(self):
        # Vary goes out unconditionally: a response cached without it
        # would be served to other origins by the edge cache.
        self.send_header("Vary", "Origin")
        o = cors_origin(self.headers)
        if o:
            self.send_header("Access-Control-Allow-Origin", o)

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self._cors()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        # The app's POST carries a JSON content type, so browsers
        # preflight it. Answer only allowlisted origins.
        o = cors_origin(self.headers)
        self.send_response(204)
        if o:
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        self._send(200, {"ok": True,
                         "configured": bool(store())})

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > 4096:
                return self._send(400, {"stored": False, "error": "bad length"})
            rec = json.loads(self.rfile.read(n).decode())
            if (not isinstance(rec, dict) or rec.get("rating") not in RATINGS
                    or not isinstance(rec.get("spot"), str)
                    or not isinstance(rec.get("bucket"), str)):
                return self._send(400, {"stored": False, "error": "bad record"})
            keep = {k: rec.get(k) for k in KEEP}
            self._send(200, {"stored": append_record(keep)})
        except Exception as e:
            self._send(502, {"stored": False, "error": str(e)})

    def log_message(self, *a):
        pass
