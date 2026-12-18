#!/usr/bin/env python3
"""Collector v6 source-repair tests (swarm review 1 item 2).

Run: cd server && python3 -m unittest test_collect_archive -v
No network: Open-Meteo calls are mocked at _multi_meta.
"""
import unittest
from unittest import mock

import collect_archive as ca


def loc(height, partitions=True):
    return {"latitude": 33.6, "longitude": -117.9,
            "hourly": {"time": ["2026-12-19T00:00"] * 4,
                       "wave_height": [height] * 4,
                       "swell_wave_height": [height] * 4 if partitions
                       else [None] * 4,
                       "secondary_swell_wave_height": [0.1] * 4,
                       "secondary_swell_wave_period": [12.0] * 4,
                       "secondary_swell_wave_direction": [200.0] * 4}}


class V6Tests(unittest.TestCase):
    def test_model_ids_and_vars(self):
        self.assertIn("ecmwf_wam025", ca.OM_MODELS)
        self.assertIn("ncep_gfswave025", ca.OM_MODELS)
        self.assertNotIn("ecmwf_wam01", ca.OM_MODELS)
        self.assertIn("height only", ca.OM_MODELS["ecmwf_wam025"])
        self.assertIn("secondary_swell_wave_period", ca.MARINE_VARS)
        self.assertIn("secondary_swell_wave_direction", ca.MARINE_VARS)

    def test_openmeteo_shape_identity_and_http(self):
        meta = {"status": 200, "headers": {"content-type": "application/json"},
                "attempts": [{"status": 200, "headers": {}}]}
        calls = []

        def fake_multi(url):
            calls.append(url)
            if "models=ecmwf_wam025" in url:
                return [loc(0.9, partitions=False)] * 5, meta
            if "models=ncep_gfswave025" in url:
                return [loc(1.1)] * 5, meta
            if "models=meteofrance_wave" in url:
                return [loc(1.0)] * 5, meta
            if "wind_speed_10m" in url:
                return [{"hourly": {"time": [], }}] * 5, meta
            return [loc(1.0)] * 5, meta  # best match == MFWAM series

        with mock.patch.object(ca, "_multi_meta", fake_multi), \
                mock.patch.object(ca.time, "sleep", lambda s: None):
            out = ca.openmeteo()
        self.assertEqual(len(calls), 5)  # marine, wind, 3 models
        self.assertEqual(out["best_match_identity"]["status"], "resolved")
        self.assertEqual(out["best_match_identity"]["resolved_to"],
                         "meteofrance_wave")
        self.assertEqual(out["http_calls"]["marine"]["status"], 200)
        self.assertEqual(
            out["http_calls"]["models"]["ncep_gfswave025"]["status"], 200)
        spot = next(iter(out["spots"].values()))
        self.assertIn("secondary_swell_wave_period",
                      spot["marine_hourly"])
        ecmwf = next(iter(out["models"]["ecmwf_wam025"].values()))
        self.assertEqual(ecmwf["hourly"]["swell_wave_height"],
                         [None] * 4)

    def test_identity_undetermined_not_guessed(self):
        spots = {f"s{i}": {"marine_hourly": {"wave_height": [1.0, 2.0]}}
                 for i in range(5)}
        models = {"meteofrance_wave": {
            f"s{i}": {"hourly": {"wave_height": [1.0, 3.0]}}
            for i in range(5)}}
        ident = ca._best_match_identity(spots, models)
        self.assertEqual(ident["status"], "undetermined")
        self.assertIsNone(ident["resolved_to"])

    def test_http_error_meta_recorded(self):
        err = ca.HttpCallError("HTTP 429: rate limited",
                               {"status": 429,
                                "headers": {"retry-after": "60"},
                                "attempts": [{"status": 429,
                                              "headers": {}}]})
        out = ca.section(lambda: (_ for _ in ()).throw(err))
        self.assertEqual(out["status"], "error")
        self.assertEqual(out["http"]["status"], 429)
        self.assertEqual(out["http"]["headers"]["retry-after"], "60")


if __name__ == "__main__":
    unittest.main()
