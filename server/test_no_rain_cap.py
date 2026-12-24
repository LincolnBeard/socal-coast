"""The no-rain-data cap: unknown runoff may not read "Good to go"."""

import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coast  # noqa: E402

NOW = datetime(2026, 12, 24, 20, tzinfo=timezone.utc)
GOOD = {"wvht_ft": 2.0, "swell_ft": 1.6, "swell_period": 11, "windwave_ft": 1.0}
BIG = {"wvht_ft": 6.0, "swell_ft": 5.0, "swell_period": 11, "windwave_ft": 1.0}


def call(buoy, gauge_in):
    runoff = coast.runoff_status(gauge_in, NOW)
    return coast.apply_no_rain_cap(
        coast.apply_water_cap(coast.score_spot(buoy, None), runoff), runoff)


class NoRainCapTests(unittest.TestCase):
    def test_missing_gauge_and_empty_gauge_lose_the_green(self):
        for gin in (None, {}, {"24h": None}):
            got = call(GOOD, gin)
            self.assertEqual((got["verdict"], got["score"]), ("Pick your window", 74))
            self.assertEqual(got["why"][0], "Water: no rain data.")

    def test_dry_gauge_keeps_the_green(self):
        self.assertEqual(call(GOOD, {"24h": 0, "72h": 0})["verdict"], "Good to go")

    def test_never_lifts_a_lower_verdict(self):
        self.assertEqual(call(BIG, None), coast.score_spot(BIG, None))
        self.assertEqual(call({}, None)["verdict"], "No data")

    def test_dirty_water_still_skips(self):
        self.assertEqual(call(GOOD, {"24h": 0.6, "72h": 0.6})["verdict"], "Skip it")


if __name__ == "__main__":
    unittest.main()
