#!/usr/bin/env python3
"""A remembered storm keeps its warning whichever gauge reports today.
Parameters here are made up. No network.

Run: cd server && python3 -m unittest test_storm_memory -v
"""
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import coast

LAT, LON = 33.60, -117.90
T0 = datetime(2026, 12, 5, 14, tzinfo=timezone.utc)
# Risk falls from high to low over about two weeks. Bigger storms score
# lower on purpose, so that "largest" and "riskiest" differ.
CURVE = [0.6] * 4 + [0.35] * 4 + [0.2] * 6 + [0.01] * 9
ENTRY = {"pin": [LAT, LON], "status": "fitted", "dry_baseline": {"rate": 0.01},
         "p_exceed": {"rate": 0.6},
         "risk_curve": {"curve": CURVE, "buckets": [
             {"lo": 0.2, "hi": 2.0, "curve": CURVE},
             {"lo": 2.0, "hi": 99, "curve": [0.15] * 22}]}}


def g(gid, km, total, **more):
    return {"id": gid, "lat": LAT + km / 111, "lon": LON,
            "in": {"1h": 0, "24h": total, "48h": total, "72h": total, "season": 5.0, **more}}


class StormMemory(unittest.TestCase):
    def setUp(self):
        self.entry = dict(ENTRY)
        for p in (mock.patch.object(coast, "_outlook_entry", lambda *a: self.entry),
                  mock.patch.object(coast, "_ledger", {"gauges": {}}),
                  mock.patch.object(coast, "_ledger_load", lambda: coast._ledger),
                  mock.patch.object(coast, "_ledger_save", lambda *a, **k: None)):
            p.start()
            self.addCleanup(p.stop)

    def at(self, days, *gauges):
        return coast._outlook_compute("X", LAT, LON, list(gauges), {"postings": ""},
                                      T0 + timedelta(days=days))

    def remember(self, gid, km, size, days_ago_from_t0=0):
        coast._ledger["gauges"][gid] = {
            "size_in": size, "end_latest": (T0 - timedelta(days=days_ago_from_t0)).isoformat(),
            "last_obs": T0.isoformat(), "lat": LAT + km / 111, "lon": LON}

    def test_a_sprinkle_next_door_does_not_end_the_warning(self):
        # Doheny, Dec 9: 0.06 in at a gauge with no storm on record
        # outranked the gauge that had seen the storm.
        self.at(0, g("storm", 5, 1.5), g("b", 6, 0.3))
        got = self.at(5, g("storm", 5, 0.0), g("b", 6, 0.06))
        self.assertEqual(got["gauge_id"], "b")
        self.assertEqual(got["storm_gauge_id"], "storm")
        self.assertEqual(got["outlook"]["level"], "high")

    def test_every_near_gauge_is_remembered(self):
        self.at(0, g("wet", 5, 1.5), g("next", 6, 0.4), g("far", 40, 0.0), g("out", 45, 3.0))
        self.assertEqual(set(coast._ledger["gauges"]), {"wet", "next"})

    def test_gauge_missing_from_the_feed_keeps_its_storm(self):
        self.remember("gone", 4, 1.5)
        got = self.at(5, g("a", 6, 0.0), g("b", 7, 0.0), g("c", 8, 0.0))
        self.assertEqual((got["storm_gauge_id"], got["outlook"]["level"]), ("gone", "high"))

    def test_missing_gauge_beyond_the_near_three_does_not_count(self):
        self.remember("gone", 20, 1.5)
        got = self.at(5, g("a", 6, 0.0), g("b", 7, 0.0), g("c", 8, 0.0))
        self.assertEqual(got["storm_source"], "none")
        self.remember("too_far", 60, 1.5)
        self.assertIsNone(coast._outlook_compute(
            "X", LAT, LON, [], {"postings": ""}, T0 + timedelta(days=30)))

    def test_riskiest_storm_wins_not_the_largest(self):
        self.remember("big", 4, 3.0)
        self.remember("small", 5, 0.5)
        got = self.at(5, g("big", 4, 0.0), g("small", 5, 0.0))
        self.assertEqual((got["storm_gauge_id"], got["outlook"]["level"]), ("small", "high"))

    def test_a_new_small_storm_never_lowers_the_level(self):
        self.remember("old", 4, 0.5)
        before = self.at(2, g("old", 4, 0.0), g("b", 5, 0.0))
        after = self.at(2, g("old", 4, 0.0), g("b", 5, 2.5))
        self.assertEqual(before["outlook"]["level"], "high")
        self.assertEqual(after["outlook"]["level"], "high")

    def test_partial_breaks_still_ride_the_flat_rule(self):
        self.entry["status"] = "partial"
        self.remember("old", 4, 0.5)
        self.assertEqual(self.at(5, g("old", 4, 0.0))["outlook"]["level"], "low")

    def test_the_window_never_shortens_across_a_storm(self):
        ends = []
        self.at(0, g("a", 5, 1.5), g("b", 6, 0.0))
        for d in range(4, 12):
            wet = "b" if d % 2 else "a"
            got = self.at(d, g("a", 5, 0.05 * (wet == "a")), g("b", 6, 0.05 * (wet == "b")))
            ends.append(got["outlook"]["window"]["to"])
        self.assertEqual(len(set(ends)), 1, ends)

    def test_old_ledger_entries_learn_where_they_are(self):
        self.remember("a", 5, 0.5)
        del coast._ledger["gauges"]["a"]["lat"], coast._ledger["gauges"]["a"]["lon"]
        self.at(5, g("a", 5, 0.0))
        self.assertAlmostEqual(coast._ledger["gauges"]["a"]["lat"], LAT + 5 / 111)


if __name__ == "__main__":
    unittest.main()
