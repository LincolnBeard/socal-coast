"""Vercel serverless function: /api/count.

Counts-only tally of logbook and tally opens, approved 2026-12-04 so
the check-in kill criteria stay measurable. The client sends only
{"k": "logbook"} or {"k": "tally"}; the server stamps the Los Angeles
date. No device id, no spot, no timestamp beyond the day. Lines append
to data/counts/counts.jsonl through the GitHub contents API, gated on
SOCAL_FEEDBACK_GITHUB_TOKEN like the other endpoints. Adding a third
key needs the same explicit approval this one got.
"""

import base64
import json
import os
import urllib.error
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler
from zoneinfo import ZoneInfo

REPO = "LincolnBeard/socal-coast"
PATH = "data/counts/counts.jsonl"
KEYS = {"logbook", "tally"}
PT = ZoneInfo("America/Los_Angeles")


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


def append_record(rec):
    token = os.environ.get("SOCAL_FEEDBACK_GITHUB_TOKEN")
    if not token:
        return False
    url = f"https://api.github.com/repos/{REPO}/contents/{PATH}"
    sha, existing = None, ""
    try:
        cur = _gh("GET", url + "?ref=main", token)
        sha = cur.get("sha")
        existing = base64.b64decode(cur["content"]).decode()
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    body = existing + json.dumps(rec, separators=(",", ":")) + "\n"
    payload = {"message": f"count: {rec.get('k')} {rec.get('d')}",
               "content": base64.b64encode(body.encode()).decode(),
               "branch": "main"}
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
                         "configured": bool(os.environ.get("SOCAL_FEEDBACK_GITHUB_TOKEN"))})

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > 1024:
                return self._send(400, {"stored": False, "error": "bad length"})
            body = json.loads(self.rfile.read(n).decode())
            if not isinstance(body, dict) or body.get("k") not in KEYS:
                return self._send(400, {"stored": False, "error": "bad key"})
            rec = {"d": datetime.now(PT).date().isoformat(), "k": body["k"]}
            self._send(200, {"stored": append_record(rec)})
        except Exception as e:
            self._send(502, {"stored": False, "error": str(e)})

    def log_message(self, *a):
        pass
