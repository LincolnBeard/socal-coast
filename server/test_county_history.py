#!/usr/bin/env python3
"""The county posting history matches a second, separate count.

Run: cd server && python3 -m unittest test_county_history -v
"""
import glob
import json
import os
import re
import unittest
from datetime import date

import county_history as ch

FULL = {"closures": {"text": "No ocean closures are currently in effect."},
        "warnings": {"text": "No ocean warnings are currently in effect."},
        "advisories": {"text": "No ocean advisories are currently in effect."}}


def day(warning=None, **ochca):
    s = {k: dict(v) for k, v in FULL.items()}
    if warning:
        s["warnings"]["text"] = warning + " (posted on 12/23/2026)"
    return {"ochca": {"status": "ok", "sections": s, **ochca}}


class History(unittest.TestCase):
    def test_second_count_from_the_raw_text(self):
        # No shared matching code: plain patterns over the whole page text,
        # for the five breaks the county posted from Dec 3 to 31, 2026.
        want = {"Aliso Beach": r"aliso", "Doheny State Beach": r"doheny",
                "Seal Beach Pier": r"seal beach", "The Wedge": r"wedge",
                "15th Street": r"between 15 ?th and 16 ?th streets"}
        got, read, unread = dict.fromkeys(want, 0), 0, 0
        for p in glob.glob(os.path.join(ch.ARCHIVE, "2026-12-??.json")):
            with open(p, encoding="utf-8") as f:
                secs = json.load(f)["ochca"].get("sections") or {}
            texts = [(secs.get(k) or {}).get("text") or "" for k in FULL]
            if not all(texts):
                unread += 1
                continue
            read += 1
            for b, pat in want.items():
                got[b] += bool(re.search(pat, " ".join(texts).lower()))
        days = {d: v for d, v in ch.load().items() if d < "2027"}
        doc = ch.history(days)
        self.assertEqual(doc["breaks"], got)
        self.assertEqual((doc["read"], doc["unread"]), (read, unread))

    def test_december_through_the_29th(self):
        # The research count: 31 posted break-days over 24 readable mornings.
        doc = ch.history({d: v for d, v in ch.load().items() if d <= "2026-12-29"})
        self.assertEqual((sum(doc["breaks"].values()), doc["read"], doc["unread"]), (31, 24, 3))

    def test_unread_is_never_nothing_posted(self):
        empty = day()
        empty["ochca"]["sections"]["advisories"]["text"] = ""
        for doc in (empty, day(status="error"), {}, {"ochca": None}):
            self.assertIsNone(ch.posted_breaks(doc))
        self.assertEqual(ch.posted_breaks(day()), set())

    def test_missing_morning_counts_as_unread(self):
        doc = ch.history({"2027-01-01": {"The Wedge"}, "2027-01-04": set(), "2027-01-02": None})
        self.assertEqual((doc["read"], doc["unread"]), (2, 2))

    def test_breaks_never_posted_are_left_out(self):
        doc = ch.history({"2027-01-01": ch.posted_breaks(day("Dana Point: Doheny State Beach"))})
        self.assertEqual(doc["breaks"], {"Doheny State Beach": 1})

    def test_the_published_file_is_current(self):
        with open(ch.OUT, encoding="utf-8") as f:
            pub = json.load(f)
        days = {d: v for d, v in ch.load().items() if d <= pub["last"]}
        self.assertEqual(pub, ch.history(days))
        self.assertLessEqual(date.fromisoformat(pub["first"]), date.fromisoformat(pub["last"]))


if __name__ == "__main__":
    unittest.main()
