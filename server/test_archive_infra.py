#!/usr/bin/env python3
"""Batch A archive-infra tests (swarm review 1 items 5, 8-12).

Run: cd server && python3 -m unittest test_archive_infra -v
No network: HTTP is mocked; the one real-archive fixture is the
2026-12-13 day, which must fail provenance assertions.
"""
import json
import math
import os
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from unittest import mock

import archive_health as ah
import coast
import collect_archive as ca
import county_ledger as cl
import spectral_partitions as sp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def synthetic_day(date_s="2026-12-19", outlook_breaks=1,
                  arm="primary"):
    prov = {"storm_size_in": 0.5, "storm_age_days": 2,
            "gauge_id": "g1", "storm_source": "live_gauge",
            "county_posted": False,
            "model_version_hash": "a" * 64, "partial": False,
            "runoff_state": "dirty"}
    breaks = [{"name": f"Break {i}", "pin": [33.6, -117.9],
               "outlook": {"level": "elevated", "window": None,
                           "reason": "x"},
               "provenance": dict(prov)}
              for i in range(outlook_breaks)]
    point = {"forecast": [["2026-12-19T00:00Z", 1.0]],
             "ecmwf_fc": [["2026-12-19T00:00Z", 1.0]],
             "forecast_partitions": {"rows": [{"t": "x"}]},
             "ecmwf_fc_partitions": {"rows": [{"t": "x"}]},
             "nowcast_partitions": {"rows": [{"t": "x"}]}}
    day = {
        "meta": {"date": date_s, "arm": arm,
                 "captured_at": f"{date_s}T14:12:00+00:00",
                 "expected_sections": list(ah.EXPECTED_SECTIONS_V7)},
        "ours": {"status": "ok", "doc": {"spots": []},
                 "outlook_status": "ok" if breaks else
                 "empty_no_breaks_computed",
                 "provenance_diagnostics": {"gauge_feed_ok": True},
                 "library_outlooks": {"breaks": breaks}},
        "nws_srf": {"status": "ok"},
        "openmeteo": {"status": "ok", "spots": {"A": {}}},
        "ndbc": {"status": "ok"},
        "coops": {"status": "ok"},
        "usgs": {"status": "ok"},
        "ochca": {"status": "ok", "sections": {
            name: {"text": f"No ocean {name} are currently in effect.",
                   "heading_found": True, "truncated": False}
            for name in ("closures", "warnings", "advisories")}},
        "cdip_mop": {"status": "ok", "scale_gap_diagnostic": {},
                     "points": {"OC337": point}},
        "nwps": {"status": "ok", "complete": True, "stations": {
            "46224": {"rows": [{}], "cycle": "2026-12-19T00:00Z"},
            "46222": {"rows": [{}], "cycle": "2026-12-19T06:00Z"}}},
    }
    return day


class SpectralPartitionTests(unittest.TestCase):
    def test_cdip_partition_quadrature_and_coverage(self):
        freq = [0.05, 0.06, 0.07, 0.08, 0.10, 0.12, 0.15, 0.20]
        bw = [0.01] * len(freq)
        energy = [1.0, 4.0, 1.0, 0.01, 0.5, 2.0, 0.5, 0.01]
        a1 = [-0.8] * len(freq)
        b1 = [-0.6] * len(freq)
        cov = [1.0] * len(freq)
        wave_hs = 4 * math.sqrt(sum(e * b for e, b in zip(energy, bw)))
        out = sp.partition_cdip_spectrum(freq, bw, energy, a1, b1,
                                         cov, wave_hs)
        self.assertLess(out["rel_err_vs_wave_hs"], 0.02)
        quad = math.sqrt(sum(r[1] ** 2 for r in out["partitions"]))
        self.assertAlmostEqual(quad, wave_hs, places=3)
        roles = {r[0] for r in out["partitions"]}
        self.assertIn("primary_swell", roles)
        # every band covered exactly once across partitions
        covered = []
        for r in out["partitions"]:
            covered.extend(range(r[5], r[6] + 1))
        self.assertEqual(sorted(covered), list(range(len(freq))))
        for r in out["partitions"]:
            self.assertEqual(r[7], 1.0)  # coverage_mean

    def test_nwps_swan_parse_and_partition(self):
        text = "\n".join([
            "SWAN   1",
            "TIME",
            "     1",
            "LONLAT",
            "     1",
            "  242.529   33.179",
            "AFREQ",
            "     3",
            "    0.05", "    0.10", "    0.20",
            "NDIR",
            "     4",
            "  270.0", "  180.0", "   90.0", "    0.0",
            "QUANT",
            "     1",
            "VaDens",
            "m2/Hz/degr",
            "   -0.99E+02",
            "20261218.000000",
            "FACTOR",
            "    0.001",
            "   100     0     0     0",
            "    50     0     0     0",
            "    10     0     0     0",
        ])
        spec = sp.parse_swan_spectra(text)
        self.assertAlmostEqual(spec["lon"], -117.471, places=3)
        self.assertEqual(len(spec["times"]), 1)
        out = sp.partition_nwps_spectrum(
            spec["freq"], spec["dirs"], spec["times"][0][1])
        self.assertLess(
            out["rel_err_quadrature_vs_integral"], 0.02)
        self.assertGreater(out["hs_integral_m"], 0)
        # energy all at 270 deg coming-from
        self.assertAlmostEqual(out["partitions"][0][3], 270.0,
                               places=0)

    def test_nwps_cycle_eligibility_and_fallback(self):
        now = datetime(2026, 12, 18, 14, 12, tzinfo=timezone.utc)
        cands = sp.nwps_cycle_candidates("46222", now)
        # 06Z LOX cycle is 8.2 h old at 14:12Z: eligible, newest.
        self.assertEqual(cands[0][0].hour, 6)
        cands_sgx = sp.nwps_cycle_candidates("46224", now)
        self.assertEqual(cands_sgx[0][0].hour, 0)  # 12Z not posted yet
        # fallback: newest 404s, older cycle archives, labeled
        swan = self._tiny_swan()
        calls = []

        def fake_get(url):
            calls.append(url)
            if len(calls) == 1:
                raise RuntimeError("HTTP 404")
            return swan.encode()

        out = sp.fetch_nwps_station("46222", now=now, get=fake_get)
        self.assertEqual(len(calls), 2)
        self.assertTrue(out["fallback_errors"])
        self.assertEqual(len(out["raw_sha256"]), 64)
        self.assertNotIn("vadens", json.dumps(out))

    def _tiny_swan(self):
        return "\n".join([
            "SWAN   1", "TIME", " 1", "LONLAT", " 1",
            " 241.683 33.618", "AFREQ", " 2", " 0.05", " 0.10",
            "NDIR", " 2", " 270.0", " 180.0", "QUANT", " 1",
            "VaDens", "m2/Hz/degr", " -99",
            "20261218.060000", "FACTOR", " 0.001",
            " 100 0", " 50 0"])


class CountyLedgerTests(unittest.TestCase):
    def _day_with_text(self, text, date_s="2026-12-19"):
        return {"meta": {"date": date_s},
                "ochca": {"status": "ok", "sections": {
                    "warnings": {"text": text,
                                 "heading_found": True,
                                 "text_len": len(text),
                                 "truncated": False}}}}

    def test_seal_beach_and_broadway(self):
        day = self._day_with_text(
            "Ocean and bay waters are posted with warning signs "
            "when bacterial levels exceed health standards. "
            "Seal Beach - 150 feet upcoast of 14 th Street "
            "(posted on 12/9/2026) Laguna Beach - Broadway Creek "
            "at Laguna Main Beach (posted on 12/15/2026)")
        rows = cl.ledger_rows_for_day(day)
        self.assertEqual(rows[0]["matched_breaks"], ["Seal Beach Pier"])
        self.assertEqual(rows[1]["disposition"], "no_break")
        self.assertIn("Broadway Creek", rows[1]["no_break_reason"])
        audit = cl.silent_miss_audit([day])
        self.assertEqual(audit["silent_misses"], 0)
        self.assertTrue(audit["pass_archived_days"])

    def test_san_mateo_multi_break_not_silent(self):
        matched, keys, reason = cl.match_posting_all(
            "San Mateo Creek at Trestles")
        self.assertEqual(len(matched), 5)
        self.assertIsNone(reason)

    def test_unmatched_logged_never_dropped(self):
        day = self._day_with_text(
            "Mystery Cove - bacteria (posted on 12/18/2026)")
        rows = cl.ledger_rows_for_day(day)
        self.assertEqual(rows[0]["disposition"], "unmatched")
        audit = cl.silent_miss_audit([day])
        self.assertEqual(audit["unmatched_rows_logged"], 1)
        self.assertEqual(audit["silent_misses"], 0)

    def test_30_day_count_skips_unread_days(self):
        def day(n, text="No ocean warnings are currently in effect."):
            one = {"heading_found": True, "text": text}
            d = datetime(2026, 12, 30) + timedelta(days=n)
            return {"meta": {"date": d.date().isoformat()}, "ochca": {
                "status": "ok", "sections": {
                    k: dict(one) for k in cl.COUNTY_SECTIONS}}}
        before, unread = day(-1), day(3, "")
        days = [before] + [day(i) for i in range(30) if i != 3]
        audit = cl.silent_miss_audit(sorted(
            days + [unread], key=lambda d: d["meta"]["date"]))
        self.assertEqual(audit["future_days_since_adoption"], 29)
        self.assertEqual(audit["no_county_data_days"], ["2027-01-02"])
        self.assertFalse(audit["pass_30_future_days"])
        self.assertTrue(cl.silent_miss_audit(
            days + [unread, day(30)])["pass_30_future_days"])

    def test_matcher_version_present(self):
        self.assertTrue(cl.MATCHER_VERSION.startswith("county-matcher-"))


class ProvenanceTests(unittest.TestCase):
    def test_dec13_replay_fails(self):
        path = os.path.join(ROOT, "data", "archive", "2026-12-13.json")
        with open(path, encoding="utf-8") as f:
            day = json.load(f)
        health = ah.provenance_assertions(day)
        self.assertFalse(health["passed"])
        self.assertIn("library_outlooks_nonempty", health["failures"])

    def test_synthetic_complete_day_passes(self):
        health = ah.provenance_assertions(synthetic_day())
        self.assertTrue(health["passed"], health["failures"])

    def test_two_consecutive_failures_alarm(self):
        bad1 = synthetic_day("2026-12-19", outlook_breaks=0)
        bad2 = synthetic_day("2026-12-20", outlook_breaks=0)
        seq = ah.health_sequence([bad1, bad2])
        self.assertTrue(seq["alarm_two_consecutive_failures"])
        seq1 = ah.health_sequence([bad1])
        self.assertFalse(seq1["alarm_two_consecutive_failures"])

    def test_gap_detection(self):
        seq = ah.health_sequence([synthetic_day("2026-12-19"),
                                  synthetic_day("2026-12-21")])
        self.assertEqual(seq["missing_archive_dates"], ["2026-12-20"])


class CompletenessTests(unittest.TestCase):
    def test_late_arm_never_numerator(self):
        day = synthetic_day()
        day["openmeteo"] = {"status": "error", "error": "HTTP 429"}
        day["late_arm"] = {"openmeteo": {"status": "ok",
                                         "spots": {"A": {}}}}
        comp = ah.day_completeness(day)
        self.assertFalse(comp["fully_primary_complete"])
        self.assertEqual(comp["late_arm_sections"], ["openmeteo"])
        self.assertIn("openmeteo", comp["missing_or_failed"])

    def test_calendar_bound_then_pass(self):
        days = [synthetic_day(f"2026-12-{d:02d}")
                for d in range(19, 29)]
        out = ah.primary_completeness(days)
        self.assertEqual(out["status"],
                         "calendar_bound_insufficient_days")
        days30 = []
        base = datetime(2026, 12, 19)
        for i in range(30):
            days30.append(synthetic_day(
                (base + timedelta(days=i)).strftime("%Y-%m-%d")))
        out30 = ah.primary_completeness(days30)
        self.assertEqual(out30["status"], "pass")
        self.assertEqual(out30["primary_completeness"], 1.0)


class CollectorSalvageTests(unittest.TestCase):
    def test_retry_after_honored_with_jitter(self):
        calls = {"n": 0}
        sleeps = []

        class Resp:
            status = 200
            headers = {}

            def read(self):
                return b"ok"

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake_open(req, timeout=None):
            calls["n"] += 1
            if calls["n"] == 1:
                raise urllib.error.HTTPError(
                    req.full_url, 429, "rate", {"Retry-After": "7"},
                    None)
            return Resp()

        with mock.patch.object(ca.urllib.request, "urlopen",
                               fake_open), \
                mock.patch.object(ca.time, "sleep",
                                  lambda s: sleeps.append(s)), \
                mock.patch.object(ca.random, "uniform",
                                  lambda a, b: 1.0):
            body = ca.get_bytes("https://example.test/x")
        self.assertEqual(body, b"ok")
        self.assertEqual(len(sleeps), 1)
        self.assertGreaterEqual(sleeps[0], 7)

    def test_deadline_refuses_long_wait(self):
        ctx = {"deadline": datetime.now(timezone.utc)
               + timedelta(seconds=1), "http_attempts": []}
        token = ca._capture_ctx.set(ctx)
        try:
            self.assertFalse(ca._sleep_within_deadline(60))
        finally:
            ca._capture_ctx.reset(token)

    def test_assemble_late_moves_payload_to_late_arm(self):
        fns = {name: (lambda: {"spots": {"A": {}}})
               for name in ca.EXPECTED_SECTIONS + ca.OPTIONAL_SECTIONS}
        started = datetime(2026, 12, 19, 20, 0, tzinfo=timezone.utc)
        window = ca._primary_window("2026-12-19", started)
        self.assertFalse(window["primary_eligible"])
        with mock.patch.object(ca, "_section_fns", lambda day: fns):
            doc = ca._assemble("2026-12-19", started, window)
        self.assertEqual(doc["meta"]["arm"], "late")
        self.assertIn("openmeteo", doc["late_arm"])
        self.assertEqual(doc["openmeteo"]["status"], "error")
        comp = ah.day_completeness(doc)
        self.assertEqual(comp["primary_ok"], [])

    def test_assemble_primary_keeps_payload(self):
        fns = {name: (lambda: {"spots": {"A": {}}})
               for name in ca.EXPECTED_SECTIONS + ca.OPTIONAL_SECTIONS}
        started = datetime(2026, 12, 19, 14, 12, tzinfo=timezone.utc)
        window = ca._primary_window("2026-12-19", started)
        self.assertTrue(window["primary_eligible"])
        # The deadline is checked against the real clock.
        window["deadline"] = (datetime.now(timezone.utc)
                              + timedelta(minutes=5)).isoformat()
        with mock.patch.object(ca, "_section_fns", lambda day: fns):
            doc = ca._assemble("2026-12-19", started, window)
        self.assertNotIn("late_arm", doc)
        self.assertEqual(doc["openmeteo"]["capture"]["arm"], "primary")
        self.assertIn("started_at", doc["openmeteo"]["capture"])


    def test_quiet_pier_station_never_counts(self):
        def dead():
            raise ValueError("no wind readings from the pier station")
        fns = {name: (lambda: {"spots": {"A": {}}})
               for name in ca.EXPECTED_SECTIONS}
        started = datetime(2026, 12, 19, 14, 12, tzinfo=timezone.utc)
        window = ca._primary_window("2026-12-19", started)
        # The deadline is checked against the real clock.
        window["deadline"] = (datetime.now(timezone.utc)
                              + timedelta(minutes=5)).isoformat()
        results = []
        for pier in (lambda: {"rows": []}, dead):
            with mock.patch.object(ca, "_section_fns",
                                   lambda day: {**fns, "pier_wind": pier}):
                doc = ca._assemble("2026-12-19", started, window)
            results.append((doc["pier_wind"]["status"],
                            ah.day_completeness(doc),
                            ah.provenance_assertions(doc)["failures"]))
        self.assertEqual([r[0] for r in results], ["ok", "error"])
        self.assertEqual(results[0][1:], results[1][1:])
        self.assertNotIn("pier_wind", results[1][1]["missing_or_failed"])


class PierWindTests(unittest.TestCase):
    @staticmethod
    def _obs(t, speed, unit="wmoUnit:km_h-1"):
        return {"properties": {
            "timestamp": t,
            "windSpeed": {"value": speed, "unitCode": unit,
                          "qualityControl": "V"},
            "windDirection": {"value": 280},
            "windGust": {"value": None, "unitCode": unit}}}

    def _run(self, *obs):
        with mock.patch.object(ca, "get_json",
                               return_value={"features": list(obs)}) as g:
            out = ca.section(lambda: ca.pier_wind("2026-12-31"))
        self.url = g.call_args[0][0]
        return out

    def test_three_local_days_sorted_and_counted(self):
        out = self._run(
            self._obs("2026-12-31T07:45:00+00:00", 10.0),  # Dec 30, 11:45 PM PT
            self._obs("2026-12-28T08:00:00+00:00", 5.0),   # Dec 28, midnight PT
            self._obs("2026-12-28T07:45:00+00:00", 5.0),   # Dec 27: outside
            self._obs("2026-12-31T08:00:00+00:00", 5.0),   # Dec 31: outside
            self._obs("2026-12-29T20:00:00+00:00", None))  # kept, not counted
        self.assertEqual(out["status"], "ok")
        self.assertIn("start=2026-12-28T08:00:00Z&end=2026-12-31T08:00:00Z",
                      self.url)
        self.assertEqual(len(out["rows"]), 3)
        self.assertEqual(out["rows"][0][1], 5.0)
        self.assertEqual(out["readings_by_local_day"], {
            "2026-12-28": 1, "2026-12-29": 0, "2026-12-30": 1})

    def test_silence_and_changed_unit_are_errors(self):
        self.assertEqual(self._run()["status"], "error")
        self.assertEqual(self._run(self._obs(
            "2026-12-29T20:00:00+00:00", None))["status"], "error")
        out = self._run(self._obs("2026-12-29T20:00:00+00:00", 3.0,
                                  "wmoUnit:m_s-1"))
        self.assertIn("unexpected wind unit", out["error"])


class ScaleGapTests(unittest.TestCase):
    def _days(self, fc_ratio, ec_ratio, n_days=3, per_day=40):
        days = []
        for di in range(n_days):
            date_s = f"2026-12-{19 + di:02d}"
            rows_fc, rows_ec, rows_nc = [], [], []
            for h in range(per_day):
                t = f"2026-12-{19 + di:02d}T{h % 24:02d}:00Z"
                # unique-ish times within the day are enough here;
                # duplicate hours collapse in the nowcast index, so
                # use distinct minutes via hour spread instead
                t = (datetime(2026, 12, 19 + di, tzinfo=timezone.utc)
                     + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%MZ")
                rows_nc.append([t, 1.0, 12.0, 220.0, 220.0, 1, 0, "x"])
                rows_fc.append([t, fc_ratio, 12.0, 220.0, 220.0, 1])
                rows_ec.append([t, ec_ratio, 12.0, 220.0, 220.0, 1])
            days.append({
                "meta": {"date": date_s},
                "cdip_mop": {"status": "ok",
                             "forecast_issued": f"{date_s}T00:00:00Z",
                             "points": {"OC337": {
                                 "nowcast": rows_nc,
                                 "forecast": rows_fc,
                                 "ecmwf_fc": rows_ec}}}})
        return days

    def test_outcome_ww3_driver(self):
        out = ah.mop_scale_gap_diagnostic(self._days(0.68, 0.98))
        self.assertEqual(out["outcome"], "ww3_driver_scaling")

    def test_outcome_common_input(self):
        out = ah.mop_scale_gap_diagnostic(self._days(0.68, 0.70))
        self.assertEqual(out["outcome"],
                         "common_offshore_input_construction")

    def test_outcome_insufficient(self):
        out = ah.mop_scale_gap_diagnostic(self._days(0.68, 0.98,
                                                     n_days=1,
                                                     per_day=5))
        self.assertEqual(out["outcome"], "inconclusive_insufficient")
        self.assertIn("no correction", out["label"].lower())


class NwpsLedgerTests(unittest.TestCase):
    def test_calendar_bound(self):
        out = ah.nwps_cycle_ledger([synthetic_day()])
        self.assertFalse(out["pass_14_cycles"])
        self.assertEqual(out["status"], "verification_only")
        self.assertEqual(out["cycles_needed_for_14"], 13)


class CoastProvenanceTests(unittest.TestCase):
    def setUp(self):
        self._saved = (coast._outlook_breaks, coast._outlook_tried,
                       coast._outlook_params_sha256)
        coast._outlook_breaks = None
        coast._outlook_tried = False
        coast._outlook_params_sha256 = None

    def tearDown(self):
        (coast._outlook_breaks, coast._outlook_tried,
         coast._outlook_params_sha256) = self._saved

    def test_provenance_no_r_and_hash(self):
        params = {"breaks": {"Test Break": {
            "pin": [33.6, -117.9], "status": "fitted",
            "dry_baseline": {"rate": 0.01},
            "p_exceed": {"rate": 0.5},
            "clearance": {"km_optimistic": [[0, 1.0], [7, 0.2]]}}}}
        gauges = [{"id": "g1", "lat": 33.6, "lon": -117.9,
                   "in": {"1h": 0.1, "24h": 0.6, "48h": 0.6,
                          "72h": 0.6}}]
        with mock.patch.dict(os.environ,
                             {"SOCAL_OUTLOOK_PARAMS":
                              json.dumps(params)}), \
                mock.patch.object(coast, "fetch_json",
                                  lambda url: {"gauges": gauges}), \
                mock.patch.object(coast, "county_status",
                                  lambda: {"postings": ""}), \
                mock.patch.object(coast, "_ledger_save",
                                  lambda now, force=False: None), \
                mock.patch.object(coast, "_ledger_observe",
                                  lambda *a: None):
            doc = coast.all_outlooks_with_provenance(
                datetime(2026, 12, 19, 14, 12, tzinfo=timezone.utc))
            wire = coast.all_outlooks(
                datetime(2026, 12, 19, 14, 12, tzinfo=timezone.utc))
        self.assertEqual(doc["outlook_status"], "ok")
        prov = doc["breaks"][0]["provenance"]
        self.assertEqual(prov["storm_source"], "live_gauge")
        self.assertEqual(prov["gauge_id"], "g1")
        self.assertEqual(len(prov["model_version_hash"]), 64)
        self.assertNotIn("r", doc["breaks"][0])
        self.assertNotIn("r", doc["breaks"][0]["provenance"])
        # wire shape unchanged: no provenance, no r
        self.assertEqual(set(wire["breaks"][0]),
                         {"name", "pin", "outlook"})

    def test_empty_no_params_labeled(self):
        with mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch.object(coast.os.path, "exists",
                                  lambda p: False):
            doc = coast.all_outlooks_with_provenance()
        self.assertEqual(doc["outlook_status"], "empty_no_params")
        self.assertEqual(doc["breaks"], [])


if __name__ == "__main__":
    unittest.main()
