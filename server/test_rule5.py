#!/usr/bin/env python3
"""Rule 5 packet pass tests (research/RULE5_PACKET_BRIEF.md)."""
import glob
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rule5

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestFallback(unittest.TestCase):
    def test_reproduces_from_named_oof_aggregates(self):
        fb = rule5.derive_fallback()
        self.assertAlmostEqual(fb["level_probability"]["low"], 0.0471,
                               places=3)
        self.assertAlmostEqual(fb["level_probability"]["high"], 0.1960,
                               places=3)
        self.assertEqual(fb["level_probability"]["elevated"],
                         fb["level_probability"]["high"])
        self.assertAlmostEqual(
            fb["calibrated_rule_probability"]["dirty"], 0.2202, places=3)
        self.assertAlmostEqual(
            fb["calibrated_rule_probability"]["clean"], 0.0596, places=3)

    def test_committed_fallback_matches_derivation(self):
        self.assertEqual(rule5.load_fallback(), rule5.derive_fallback())


class TestStormDefinition(unittest.TestCase):
    def test_two_implementations_agree_on_archive(self):
        days = {}
        for path in sorted(glob.glob(os.path.join(
                REPO, "data", "archive", "2026-*.json"))):
            with open(path) as f:
                days[os.path.basename(path)[:-5]] = json.load(f)
        self.assertGreater(len(days), 10)
        self.assertEqual(rule5.storm_days_from_archive(days),
                         rule5.storm_days_from_archive_b(days))

    def test_window_edges(self):
        def doc(rain):
            return {"ours": {"doc": {"spots": [
                {"runoff": {"rain_72h_in": rain}}]}}}
        days = {"2027-01-01": doc(0.0), "2027-01-02": doc(0.5),
                "2027-01-03": doc(0.5), "2027-01-04": doc(0.0)}
        out = rule5.storm_days_from_archive(days)
        self.assertEqual(out["2027-01-02"], "2027-01-02")
        self.assertEqual(out["2027-01-16"], "2027-01-02")   # day 14 in
        self.assertNotIn("2027-01-17", out)                  # day 15 out
        self.assertNotIn("2027-01-01", out)


class TestJoin(unittest.TestCase):
    def test_refuses_undated_or_postdated_packet(self):
        with self.assertRaises(ValueError):
            rule5.join_labels([], [], packet_date=None)
        with self.assertRaises(ValueError):
            rule5.join_labels([], [], packet_date="2027-06-01",
                              first_join_date="2027-03-01")

    def test_join_worst_of_day_and_unmatched_logged(self):
        preds = [{"break": "Crystal Cove", "date": "2027-01-05",
                  "r": 0.2, "level": "elevated", "county_posted": False,
                  "storm_id": "2027-01-02"},
                 {"break": "Church", "date": "2027-01-05", "r": 0.2,
                  "level": "elevated", "county_posted": False,
                  "storm_id": "2027-01-02"}]
        samples = [{"station": "39S", "date": "2027-01-05",
                    "result": 50, "qualifier": ""},
                   {"station": "ONB39", "date": "2027-01-05",
                    "result": 200, "qualifier": ""},
                   {"station": "ZZZ9", "date": "2027-01-05",
                    "result": 10, "qualifier": "<"}]
        out = rule5.join_labels(preds, samples,
                                first_join_date="2027-03-01")
        self.assertEqual(len(out["joined"]), 1)
        self.assertTrue(out["joined"][0]["fail"])
        self.assertEqual(out["unmatched_stations"], ["ZZZ9"])
        self.assertEqual(len(out["excluded"]), 1)


class TestScorerSynthetic(unittest.TestCase):
    def test_end_to_end_synthetic(self):
        out = rule5.score(rule5.synthetic_rows(), winter_index=1)
        self.assertIsNotNone(out["brier_skill_vs_rule"])
        self.assertIsNotNone(out["miss_rate_model"])
        self.assertIsNotNone(out["brier_skill_vs_persistence"])
        self.assertEqual(out["n_storms"], 12)
        self.assertFalse(out["verdict_allowed"])
        self.assertFalse(out["beats_rule"])
        self.assertEqual(
            out["routine_stratum_candidate"]["status"],
            "candidate reporting only, not a Rule 5 gate")

    def test_alpha_spending_monotone(self):
        a = rule5.alpha_boundaries()
        spent = a["cumulative_alpha_spent"]
        self.assertEqual(spent, sorted(spent))
        self.assertAlmostEqual(spent[-1], 0.05, places=3)


class TestMirror(unittest.TestCase):
    def test_hash_chain_hole_and_append_only(self):
        with tempfile.TemporaryDirectory() as td:
            old_priv, old_commit = rule5.PRIVATE_DIR, rule5.COMMITMENTS
            rule5.PRIVATE_DIR = os.path.join(td, "priv")
            rule5.COMMITMENTS = os.path.join(td, "commitments.jsonl")
            try:
                c1 = rule5.capture("2026-12-18", risks={
                    "updated": "t", "breaks": [
                        {"name": "Crystal Cove", "r": 0.05}]})
                c2 = rule5.capture("2026-12-19", risks={
                    "updated": "t", "breaks": []})
                self.assertEqual(c1["status"], "ok")
                self.assertEqual(c2["status"], "hole")
                res = rule5.verify()
                self.assertTrue(all(r["chain_ok"] and r["file_ok"]
                                    for r in res))
                with self.assertRaises(ValueError):
                    rule5.capture("2026-12-18", risks={"breaks": []})
            finally:
                rule5.PRIVATE_DIR, rule5.COMMITMENTS = old_priv, old_commit


if __name__ == "__main__":
    unittest.main()
