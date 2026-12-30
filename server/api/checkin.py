"""Vercel serverless function: /api/checkin.

POST a post-session check-in record (shape defined by the check-in
module in docs/surf.js; spec in research/checkin-build-spec.md).
Records append as lines to data/checkins/checkins.jsonl in a PRIVATE
GitHub repo (Kevin's call, Dec 30, 2026; they carry a device id and
used to go to the public one). SOCAL_PRIVATE_REPO names it as
owner/name and SOCAL_PRIVATE_GITHUB_TOKEN is a fine-grained token with
contents: write on that repo only. Without both, GET reports
configured: false and POST stores nothing; the client keeps its
on-device logbook either way.
"""

import base64
import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

PUBLIC_REPO = "LincolnBeard/socal-coast"
PATH = "data/checkins/checkins.jsonl"
RATINGS = {"better", "right", "worse"}
WATER = {"normal", "clear", "murky", "smell", "trash"}
KEEP = ("v", "ts", "device", "spot", "date", "hour", "call", "rating",
        "size_band", "water", "instruments")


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
    payload = {"message": f"checkin: {rec.get('spot')} {rec.get('rating')}",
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


def valid(rec):
    if not isinstance(rec, dict) or rec.get("rating") not in RATINGS:
        return False
    if not isinstance(rec.get("spot"), str) or not rec.get("spot"):
        return False
    if not isinstance(rec.get("date"), str) or len(rec.get("date")) != 10:
        return False
    call = rec.get("call")
    if not isinstance(call, dict) or not isinstance(call.get("verdict"), str):
        return False
    sb = rec.get("size_band")
    if sb is not None and (not isinstance(sb, int) or isinstance(sb, bool)
                           or sb < 0 or sb > 4):
        return False
    w = rec.get("water")
    if w is not None and (not isinstance(w, list)
                          or any(x not in WATER for x in w)):
        return False
    return True


class handler(BaseHTTPRequestHandler):
    def _cors(self):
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
            if n <= 0 or n > 8192:
                return self._send(400, {"stored": False, "error": "bad length"})
            rec = json.loads(self.rfile.read(n).decode())
            if not valid(rec):
                return self._send(400, {"stored": False, "error": "bad record"})
            keep = {k: rec.get(k) for k in KEEP if rec.get(k) is not None}
            self._send(200, {"stored": append_record(keep)})
        except Exception as e:
            self._send(502, {"stored": False, "error": str(e)})

    def log_message(self, *a):
        pass
