#!/usr/bin/env python3
"""Every county posting reaches its break, and only its break.

Test entries are word for word from data/archive (Dec 2026) unless a
test says it is made up. No network here.

Run: cd server && python3 -m unittest test_county_match -v
"""
import glob
import io
import json
import os
import unittest
from collections import Counter
from datetime import datetime, timezone
from unittest import mock

import coast
import county_ledger as cl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = datetime(2026, 12, 29, 14, tzinfo=timezone.utc)
ON = " (posted on 12/23/2026)"
S14 = "Seal Beach – 150 feet upcoast and 150 feet downcoast of 14 th Street"
N15 = "Newport Beach: 300 feet between 15 th and 16 th Streets"
TWINS = {"Blackies": "Blackies / Newport Pier", "Newport Pier": "Blackies / Newport Pier",
         "Huntington Beach Pier": "Huntington Pier"}


def section(*entries):
    return ("Ocean and bay waters are posted with warning signs when bacterial "
            "levels in ocean or bay waters exceed health standards. Click a "
            "posting when displayed to see the location. "
            + " ".join(e + ON for e in entries))


def breaks(*entries):
    return {TWINS.get(b, b) for b in coast._county_breaks([section(*entries)])}


def county_of(day):
    """The live service's county record, rebuilt from an archive day."""
    live = [s["text"] for s in day["ochca"]["sections"].values()
            if "currently in effect" not in s["text"]]
    return {"postings": " ".join(live), "breaks": coast._county_breaks(live)}


def page(*warnings):
    quiet = "No ocean, harbor, or bay water %s are currently in effect."
    return ("CLOSURES " + quiet % "closures" + " WARNINGS " + section(*warnings)
            + " ADVISORIES " + quiet % "advisory warnings"
            + " The Environmental Health staff advises")


def fetched(body):
    class Resp(io.BytesIO):
        status = 200
    return mock.patch.object(coast.urllib.request, "urlopen",
                             lambda *a, **k: Resp(body.encode()))


class Matching(unittest.TestCase):
    def test_archived_wording(self):
        for entries, want in (
                ((N15,), {"15th Street"}),
                ((N15, "300 feet at the Wedge"), {"15th Street", "The Wedge"}),
                ((S14,), {"Seal Beach Pier"}),
                ((S14, "Huntington Harbour: Huntington Harbour Channel", "Coral Cay Beach"),
                 {"Seal Beach Pier"}),
                (("Newport Bay: Alvarado Street Beach",
                  "Ruby Avenue Beach on the north side of Balboa Island"), set()),
                (("Newport Bay – Newport Blvd Bridge at Tower Harbor Marina",), set()),
                (("Huntington Harbour – Mother’s Beach",
                  "Dana Point – From the San Juan Creek to 300 feet upcoast of the "
                  "San Juan Creek at Doheny State Beach"), {"Doheny State Beach"}),
                (("Dana Point: From Puerto Place to 500 feet downcoast of Puerto Place "
                  "at Doheny State Beach",
                  "From 500 feet upcoast of the San Juan Creek to 500 feet downcoast of "
                  "the last campground at Doheny State Beach"), {"Doheny State Beach"}),
                (("Laguna Beach – From 75 feet upcoast to 75 feet downcoast of the Aliso "
                  "Creek at Aliso Beach",), {"Aliso Beach"}),
                (("Laguna Beach – 75 feet upcoast and 75 feet downcoast of the Broadway "
                  "Creek at Laguna Main Beach",), set())):
            with self.subTest(entries=entries):
                self.assertEqual(breaks(*entries), want)

    def test_made_up_wording(self):
        for entries, want in (
                (("Seal Beach – 150 feet upcoast of 15 th Street",), {"Seal Beach Pier"}),
                (("Huntington Beach: 300 feet at 15 th Street",), set()),
                (("Newport Bay: Alvarado Street Beach", "15 th Street Beach"), set()),
                (("Newport Beach: 300 feet between 35 th and 37 th Streets",), {"36th Street"}),
                (("Newport Beach: 36 th Street",), {"36th Street"}),
                (("Newport Beach: 36th Street",), {"36th Street"}),
                (("Newport Beach: from 54 th Street to 56 th Street",), {"54th Street", "56th Street"}),
                (("Newport Beach: 15 th and 36 th Streets",), {"15th Street", "36th Street"}),
                (("Newport Beach: 115 th Street",), set()),
                (("15 th Street",), set()),  # no place, so no break
                (("San Clemente: 300 feet at T-Street",), {"T-Street"}),
                (("San Mateo Creek",), {"Cottons", "Upper Trestles", "Middles",
                                        "Lower Trestles", "Church"})):
            with self.subTest(entries=entries):
                self.assertEqual(breaks(*entries), want)

    def test_the_countys_own_words_come_through(self):
        got = coast._county_breaks([section(N15, "300 feet at the Wedge")])
        self.assertEqual(got["The Wedge"], ["300 feet at the Wedge" + ON])
        self.assertEqual(got["15th Street"],
                         ["Newport Beach: 300 feet between 15th and 16th Streets" + ON])

    def test_long_page_is_not_cut(self):
        filler = ["Newport Bay: Alvarado Street Beach, 300 feet upcoast and downcoast"] * 25
        with fetched(page(*filler, "Newport Beach: 300 feet at the Wedge")):
            got = coast.county_status()
        self.assertGreater(len(got["postings"]), 1500)
        self.assertIn("The Wedge", got["breaks"])
        self.assertTrue(coast._county_posted("The Wedge", got))

    def test_old_whole_page_match_still_counts(self):
        self.assertTrue(coast._county_posted(
            "Aliso Beach", {"postings": "Aliso Creek", "breaks": {}}))


class Replay(unittest.TestCase):
    def test_archive_gives_31_posted_break_days(self):
        n, unread = Counter(), []
        for f in sorted(glob.glob(os.path.join(ROOT, "data/archive/2026-12-*.json"))):
            with open(f, encoding="utf-8") as fh:
                day = json.load(fh)
            if day["meta"]["date"] > "2026-12-29":
                continue
            if not cl.county_readable(day):
                unread.append(day["meta"]["date"])
                continue
            county = county_of(day)
            n.update({TWINS.get(b, b) for b in coast.COUNTY_BREAKS
                      if coast._county_posted(b, county)})
        self.assertEqual(n, {"Aliso Beach": 11, "Doheny State Beach": 11,
                             "Seal Beach Pier": 7, "The Wedge": 1, "15th Street": 1})
        self.assertEqual(unread, ["2026-12-19", "2026-12-25", "2026-12-28"])


ENTRY = {"pin": [33.6, -117.9], "status": "fitted", "dry_baseline": {"rate": 0.01},
         "p_exceed": {"rate": 0.5}, "clearance": {"km_optimistic": [[0, 1.0], [7, 0.1]]}}


class UnreadPage(unittest.TestCase):
    def setUp(self):
        for p in (mock.patch.object(coast, "_outlook_entry", lambda *a: ENTRY),
                  mock.patch.object(coast, "_ledger", {"gauges": {}}),
                  mock.patch.object(coast, "_ledger_load", lambda: coast._ledger),
                  mock.patch.object(coast, "_ledger_save", lambda *a, **k: None),
                  mock.patch.dict(coast._county_good, doc=None, at=0.0)):
            p.start()
            self.addCleanup(p.stop)

    def outlook(self, rain, county):
        g = {"id": "g", "lat": 33.6, "lon": -117.9,
             "in": {"24h": rain, "48h": rain, "72h": rain, "season": 5.0}}
        return coast._outlook_compute("The Wedge", 33.6, -117.9, [g], county, NOW)

    def test_unknown_is_said_and_never_typical(self):
        got = self.outlook(0.0, None)
        self.assertFalse(got["county_known"])
        self.assertIn("County status unavailable", got["outlook"]["reason"])

    def test_unknown_leaves_the_rain_call_alone(self):
        known, unknown = self.outlook(0.6, {"postings": ""}), self.outlook(0.6, None)
        self.assertEqual(known["outlook"], unknown["outlook"])
        self.assertEqual(unknown["outlook"]["level"], "high")

    def test_posting_stands_without_rain_data(self):
        got = coast._outlook_compute("The Wedge", 33.6, -117.9, [],
                                     {"postings": "the wedge"}, NOW)
        self.assertEqual(got["outlook"]["level"], "high")

    def test_last_good_page_serves_six_hours(self):
        clock = [1_000_000.0]
        with mock.patch.object(coast.time, "time", lambda: clock[0]):
            with fetched(page("300 feet at the Wedge")):
                good = coast.county_latest()
            with fetched(""):
                clock[0] += 5.9 * 3600
                self.assertIs(coast.county_latest(), good)
                clock[0] += 0.2 * 3600
                self.assertIsNone(coast.county_latest())


class ServerCap(unittest.TestCase):
    def test_posting_caps_like_the_phone(self):
        fine = {"score": 90, "verdict": "Good to go", "why": ["Clean."]}
        got = coast.apply_water_cap(fine, {"state": "clean"}, True)
        self.assertEqual((got["score"], got["verdict"], got["why"][0]),
                         (20, "Skip it", "Water: county posting in effect."))
        self.assertIs(coast.apply_water_cap(fine, {"state": "clean"}), fine)


if __name__ == "__main__":
    unittest.main()
