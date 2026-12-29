"""Gauge picking: stations with no usable total, and dead ones, never
stand in for a working gauge."""

import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coast  # noqa: E402

LAT, LON = 33.60, -117.90
NOW = datetime(2026, 12, 29, 20, tzinfo=timezone.utc)


def g(name, km, **windows):
    return {"id": name, "name": name, "lat": LAT + km / 111, "lon": LON, "in": windows}


def total(t, season=5.0):
    return {"24h": t, "48h": t, "96h": t, "season": season}


def pick(*gauges):
    got = coast.pick_gauge(list(gauges), LAT, LON)
    return got and got["name"]


class PickGauge(unittest.TestCase):
    def test_wettest_of_the_three_nearest(self):
        self.assertEqual(pick(g("a", 5, **total(0.1)), g("b", 9, **total(0.3)),
                              g("c", 12, **total(0.2)), g("far", 20, **total(2.0))), "b")

    def test_today_only_stations_do_not_take_a_place(self):
        crowd = [g(f"dcp{i}", 1 + i, today=0.31) for i in range(3)]
        self.assertEqual(pick(*crowd, g("real", 30, **total(0.28))), "real")

    def test_dead_gauge_is_skipped(self):
        self.assertEqual(pick(g("dead", 1, **total(0.0, season=0.0)),
                              g("real", 15, **total(0.0))), "real")

    def test_zero_season_counts_before_the_first_rain(self):
        self.assertEqual(pick(g("a", 1, **total(0.0, season=0.0)),
                              g("b", 15, **total(0.0, season=0.0))), "a")

    def test_zero_season_with_rain_in_the_window_counts(self):
        self.assertEqual(pick(g("new", 1, **total(0.4, season=0.0)),
                              g("b", 15, **total(0.1))), "new")

    def test_nothing_in_reach_is_unknown_not_clean(self):
        for gauges in ([g("dcp", 2, today=0.0), g("far", 80, **total(0.0))],
                       [g("far", 80, **total(0.0))], []):
            got = coast.pick_gauge(gauges, LAT, LON)
            self.assertEqual(coast.runoff_status(got and got["in"], NOW)["state"], "unknown")


if __name__ == "__main__":
    unittest.main()
