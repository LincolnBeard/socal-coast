#!/usr/bin/env python3
"""County posting history per break, counted from the daily archive.

Reads every data/archive/<date>.json and writes docs/county-history.json,
the small file the spot card shows: on how many of the mornings we could
read was the county page showing a posting at this break.

Matching is the live service's own (coast._county_breaks and
_county_posted), so a morning counts here exactly when the app would have
shown a posting. A morning whose page could not be read, or that has no
file, is unread: never "nothing posted". Breaks with no posting are left
out on purpose, because "0 of 26" would read as an all-clear.

It is a history of postings, not a rating of the water.

Run after the collector, before the day's commit:
    python3 server/county_history.py
"""
import json
import os
import re
import sys
from datetime import date, timedelta

import coast
import county_ledger

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = os.path.join(ROOT, "data", "archive")
OUT = os.path.join(ROOT, "docs", "county-history.json")


def posted_breaks(day_doc):
    """The breaks posted that morning, or None when the page was unread."""
    oc = day_doc.get("ochca") or {}
    if oc.get("status") != "ok" or not county_ledger.sections_readable(oc.get("sections")):
        return None
    live = [s["text"] for s in oc["sections"].values()
            if "currently in effect" not in s["text"]]
    county = {"postings": " ".join(live), "breaks": coast._county_breaks(live)}
    return {b for b in coast.COUNTY_BREAKS if coast._county_posted(b, county)}


def history(days):
    """days: {"YYYY-MM-DD": posted breaks, or None when unread}."""
    first, last = date.fromisoformat(min(days)), date.fromisoformat(max(days))
    total = (last - first).days + 1
    read = [d for d in sorted(days) if days[d] is not None]
    counts = {}
    for d in read:
        for b in days[d]:
            counts[b] = counts.get(b, 0) + 1
    return {"v": 1, "first": first.isoformat(), "last": last.isoformat(),
            "read": len(read), "unread": total - len(read),
            "breaks": dict(sorted(counts.items()))}


def load(folder=ARCHIVE):
    days = {}
    for name in sorted(os.listdir(folder)):
        if re.fullmatch(r"\d{4}-\d\d-\d\d\.json", name):
            try:
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    days[name[:10]] = posted_breaks(json.load(f))
            except ValueError:
                days[name[:10]] = None  # a broken file is an unread morning
    return days


def main():
    doc = history(load())
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    print(f"{OUT} {doc['first']} to {doc['last']}, {doc['read']} read, "
          f"{doc['unread']} unread, {doc['breaks']}")


if __name__ == "__main__":
    sys.exit(main())
