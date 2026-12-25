"""Old buoy readings: past 3 hours the offshore model makes the call."""

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coast  # noqa: E402

NOW = datetime(2026, 12, 24, 20, tzinfo=timezone.utc)  # noon Pacific
DRY = {"in": {"24h": 0, "72h": 0}, "name": "g"}


def build(age_h, marine):
    """coast.build() with every feed stubbed: small, clean surf on the
    buoy, and whatever the model says in `marine`."""
    buoy = {"wvht_ft": 2.0, "swell_ft": 1.6, "swell_period": 11, "windwave_ft": 1.0,
            "time_utc": (NOW - timedelta(hours=age_h)).isoformat()}
    asked = []

    def fetch_json(url, timeout=20):
        if "marine-api" in url:
            asked.append(url)
            if marine is None:
                raise OSError("down")
            return marine
        if "open-meteo" in url:
            return {"current": {}}
        return {"gauges": [DRY]}
    with mock.patch.multiple(
            coast, parse_buoy=lambda st: dict(buoy), fetch_json=fetch_json,
            pick_gauge=lambda *a: DRY, next_tide=lambda: None, parse_srf=lambda: None,
            county_status=lambda: None, outlook_for=lambda *a: None, mop_for=lambda n: None,
            _ledger_save=lambda *a, **k: None):
        return coast.build(NOW)["spots"][0], asked


def marine(total_m):
    hours = [9.0] * 24
    hours[12] = 1.5  # only the noon hour may be read
    return {"current": {"wave_height": total_m},
            "hourly": {"swell_wave_height": hours, "swell_wave_period": [12] * 24,
                       "wind_wave_height": [0.5] * 24}}


class OldBuoyTests(unittest.TestCase):
    def test_fresh_reading_makes_the_call_and_asks_no_model(self):
        spot, asked = build(2.9, marine(2.0))
        self.assertEqual((spot["verdict"], spot["model_sea"], asked), ("Good to go", None, []))

    def test_old_reading_hands_over_to_the_model(self):
        spot, _ = build(3.1, marine(2.0))
        self.assertEqual(spot["verdict"], "Skip it")
        self.assertAlmostEqual(spot["model_sea"]["wvht_ft"], 2.0 * 3.28084)
        self.assertAlmostEqual(spot["model_sea"]["swell_ft"], 1.5 * 3.28084)
        self.assertEqual(spot["buoy"]["wvht_ft"], 2.0)  # the raw reading is still archived

    def test_total_falls_back_to_swell(self):
        self.assertAlmostEqual(build(30, marine(None))[0]["model_sea"]["wvht_ft"], 1.5 * 3.28084)

    def test_no_model_keeps_the_old_reading(self):
        for m in (None, {}):
            spot, _ = build(30, m)
            self.assertEqual((spot["verdict"], spot["model_sea"]), ("Good to go", None))

    def test_not_served_publicly(self):
        from api import spots as api
        self.assertNotIn("model_sea", api.public_doc({"spots": [build(30, marine(2.0))[0]]})["spots"][0])


if __name__ == "__main__":
    unittest.main()
