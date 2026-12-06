"""HTTP fetch with an on-disk cache outside the repo, plus an OPeNDAP
ASCII parser. Stdlib only."""
import csv
import hashlib
import io
import json
import os
import re
import time
import urllib.request

CACHE_DIR = os.environ.get("SOCAL_ENGINE_CACHE") or os.path.expanduser(
    "~/.cache/socal-coast-engine")
UA = {"User-Agent": "socal-coast-engine/0.1 (offline research prototype)"}
FOREVER = float("inf")


def _cache_path(url):
    return os.path.join(CACHE_DIR, hashlib.sha256(url.encode()).hexdigest()[:32])


def fetch(url, ttl=0, timeout=90, headers=None):
    """GET url as text. ttl: seconds a cached copy stays fresh (0 = always
    refetch but still write the cache, FOREVER = static data)."""
    path = _cache_path(url)
    if ttl and os.path.exists(path) and time.time() - os.path.getmtime(path) < ttl:
        with open(path, encoding="utf-8") as f:
            return f.read()
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        text = r.read().decode("utf-8", "replace")
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)
    return text


def fetch_json(url, ttl=0, timeout=90, headers=None):
    return json.loads(fetch(url, ttl, timeout, headers))


# ---------------- OPeNDAP ASCII ----------------

_HEADER = re.compile(r"^([A-Za-z_][\w.]*)((?:\[\d+\])+)$")
_INDEX = re.compile(r"^(?:\[\d+\])+,\s*")


def _value(tok):
    tok = tok.strip()
    if tok.startswith('"'):
        return tok.strip('"').rstrip("_")
    try:
        return float(tok)
    except ValueError:
        return tok.rstrip("_")


def _reshape(flat, dims):
    if len(dims) <= 1:
        return flat
    step = len(flat) // dims[0]
    return [_reshape(flat[i * step:(i + 1) * step], dims[1:]) for i in range(dims[0])]


def parse_ascii(text):
    """Parse a THREDDS OPeNDAP .ascii response into {name: nested list}.

    Handles plain arrays (aggregate files) and Grid arrays (per-site
    files, named "grid.array"; the array is also stored under the short
    name). Strings lose their quote marks and CDIP's trailing "_"
    padding. Fill values are left as returned; callers decide."""
    body = text.split("-" * 45, 1)[-1]
    out = {}
    for block in re.split(r"\n\s*\n", body):
        lines = [ln for ln in block.strip().splitlines() if ln.strip()]
        if not lines:
            continue
        first = lines[0].strip()
        sm = re.match(r"^([A-Za-z_][\w.]*),\s*(.+)$", first)
        if sm and not first.startswith("["):  # scalar: "name, value"
            for ln in lines:
                sm = re.match(r"^([A-Za-z_][\w.]*),\s*(.+)$", ln.strip())
                if sm:
                    out[sm.group(1)] = _value(sm.group(2))
            continue
        m = _HEADER.match(first)
        if not m:
            continue
        name = m.group(1)
        dims = [int(d) for d in re.findall(r"\d+", m.group(2))]
        flat = []
        for ln in lines[1:]:
            ln = _INDEX.sub("", ln.strip())
            for row in csv.reader(io.StringIO(ln), skipinitialspace=True):
                flat.extend(_value(t) for t in row if t != "")
        arr = _reshape(flat, dims)
        out[name] = arr
        parts = name.split(".")
        if len(parts) == 2 and parts[0] == parts[1]:
            out[parts[0]] = arr
    return out
