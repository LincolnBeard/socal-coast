#!/usr/bin/env python3
"""An unreadable county page is never "nothing posted".

The county site answered HTTP 202 with an empty body on Dec 19, 25
and 28, 2026, and the archive recorded "ok". No network here.

Run: cd server && python3 -m unittest test_county_page -v
"""
import importlib.util
import io
import json
import os
import unittest
from unittest import mock

import archive_health as ah
import coast
import collect_archive as ca
import county_ledger as cl
import score_archive as sa

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BAD_DAYS = ("2026-12-19", "2026-12-25", "2026-12-28")

QUIET = ("<h2>CLOSURES</h2><p>Ocean and bay waters are closed when a hazard "
         "is identified. No ocean, harbor, or bay water closures are "
         "currently in effect.</p><h2>WARNINGS</h2><p>Ocean and bay waters "
         "are posted. No ocean, harbor, or bay water warnings are currently "
         "in effect.</p><h2>ADVISORIES</h2><p>%s</p><p>The Environmental "
         "Health staff advises</p>")
NONE_POSTED = QUIET % "No ocean advisories are currently in effect."
ALISO = QUIET % "Aliso Creek at Aliso Beach (posted on 12/23/2026)"


def archive_day(date_s):
    with open(os.path.join(ROOT, "data", "archive", date_s + ".json"),
              encoding="utf-8") as f:
        return json.load(f)


def load_county_api():
    spec = importlib.util.spec_from_file_location(
        "county_api", os.path.join(HERE, "api", "county.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class LiveStatusTests(unittest.TestCase):
    def status(self, page):
        class Resp(io.BytesIO):
            status = 202
        with mock.patch.object(coast.urllib.request, "urlopen",
                               lambda *a, **k: Resp(page.encode())):
            return coast.county_status()

    def test_empty_202_raises(self):
        with self.assertRaises(ValueError):
            self.status("")

    def test_one_missing_section_raises(self):
        with self.assertRaisesRegex(ValueError, "closures"):
            self.status(ALISO.replace("CLOSURES", "Notices"))

    def test_quiet_day_is_valid(self):
        got = self.status(NONE_POSTED)
        self.assertTrue(got["ok"])
        self.assertEqual(got["postings"], "")

    def test_posting_still_read(self):
        self.assertIn("Aliso", self.status(ALISO)["postings"])


class ApiCacheTests(unittest.TestCase):
    def setUp(self):
        self.api = load_county_api()
        self.now, self.calls, self.fail = 1_000_000.0, 0, False

        def fetch():
            self.calls += 1
            if self.fail:
                raise ValueError("county page unreadable")
            return {"ok": True, "n": self.calls}
        for p in (mock.patch.object(self.api.coast, "county_status", fetch),
                  mock.patch.object(self.api.time, "time",
                                    lambda: self.now)):
            p.start()
            self.addCleanup(p.stop)

    def test_last_good_copy_expires(self):
        good = self.api.county_body()
        self.fail = True
        self.now += 5.9 * 3600
        self.assertEqual(self.api.county_body(), good)
        self.now += 0.2 * 3600
        with self.assertRaises(RuntimeError):
            self.api.county_body()

    def test_failures_do_not_hammer_the_county_site(self):
        self.fail = True
        for _ in range(5):
            with self.assertRaisesRegex(RuntimeError, "unreadable"):
                self.api.county_body()
        self.assertEqual(self.calls, 1)
        self.now += 301
        self.fail = False
        self.assertIn(b'"n": 2', self.api.county_body())


class CollectorTests(unittest.TestCase):
    def run_ochca(self, pages, sleep_ok=True):
        waits, pages = [], list(pages)

        def sleep(w):
            waits.append(w)
            return sleep_ok
        with mock.patch.object(ca, "get", lambda url: pages.pop(0)), \
                mock.patch.object(ca, "_sleep_within_deadline", sleep):
            return ca.section(lambda: ca.ochca("2026-12-29")), waits

    def test_retries_then_reads(self):
        out, waits = self.run_ochca(["", "", ALISO])
        self.assertEqual(out["status"], "ok")
        self.assertEqual(len(waits), 2)
        self.assertIn(["Aliso Beach"],
                      [r["matched_breaks"] for r in out["ledger"]])

    def test_gives_up_as_error(self):
        out, waits = self.run_ochca([""] * 4)
        self.assertEqual(out["status"], "error")
        self.assertIn("unreadable", out["error"])
        self.assertEqual(len(waits), 3)

    def test_stops_at_the_deadline(self):
        out, waits = self.run_ochca([""], sleep_ok=False)
        self.assertEqual(out["status"], "error")
        self.assertEqual(len(waits), 1)

    def test_quiet_day_is_ok_first_try(self):
        out, waits = self.run_ochca([NONE_POSTED])
        self.assertEqual((out["status"], waits), ("ok", []))


class ArchiveTests(unittest.TestCase):
    def test_only_the_three_days_are_unreadable(self):
        days = [d for d in sa.load_days(ROOT)
                if d["meta"]["date"] <= "2026-12-29"]
        self.assertEqual(tuple(d["meta"]["date"] for d in days
                               if not cl.county_readable(d)), BAD_DAYS)

    def test_health_flags_them(self):
        for date_s in BAD_DAYS:
            self.assertIn("county_fresh", ah.provenance_assertions(
                archive_day(date_s))["failures"])
        self.assertNotIn("county_fresh", ah.provenance_assertions(
            archive_day("2026-12-29"))["failures"])

    def test_rule3_never_calls_them_not_posted(self):
        for date_s in BAD_DAYS:
            r3 = sa.rule3_water([archive_day(date_s)])
            filled = {k for k, v in r3["counts"].items() if v}
            self.assertEqual(filled, {"no_county_data"})
            self.assertEqual(r3["no_county_data_days"], [date_s])

    def test_rule3_next_day_uses_that_days_page(self):
        r3 = sa.rule3_water([archive_day("2026-12-24"),
                             archive_day("2026-12-25")])
        nxt = r3["next_day_posting_sensitivity"]
        self.assertEqual({k for k, v in nxt.items() if v},
                         {"no_county_data"})


if __name__ == "__main__":
    unittest.main()
