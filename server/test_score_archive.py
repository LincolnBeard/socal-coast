#!/usr/bin/env python3
"""Pass tests for scoring rules v3 (research/RULES_V3_DRAFT.md s3).

Run: cd server && python3 -m unittest test_score_archive -v
Row 12 (Rule 5 packet) has no test here: the packet is not frozen,
so the scorer correctly emits no Rule 5 output; its pass tests live
in research/RULE5_PACKET_BRIEF.md and run when the packet is built.
"""
import hashlib
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

import face_archive as fa
import score_archive as sa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rows_for_days(n_days, fc=2.0, obs=1.0, start="2026-01-01"):
    base = datetime.fromisoformat(start).date()
    out = {}
    for i in range(n_days):
        d = (base + timedelta(days=i)).isoformat()
        target = (base + timedelta(days=i + 2)).isoformat() + "T12:00Z"
        out[d] = [(fc, obs, obs, obs, target, "s1")] * 4
    return out


class V3Tests(unittest.TestCase):
    def test_1_suppression_29_vs_30(self):
        c29 = sa.cell(rows_for_days(29))
        self.assertFalse(c29["published"])
        self.assertEqual(c29["n_days"], 29)
        for k in ("mae", "bias", "rmse", "correlation",
                  "scatter_index", "ci95", "ci95_sensitivity"):
            self.assertIsNone(c29[k], k)
        cells, _ = sa.score_rows(rows_for_days(29))
        self.assertIsNone(cells["skill_vs_persistence"]["value"])
        self.assertIsNone(cells["skill_vs_persistence"]["ci95"])
        c30 = sa.cell(rows_for_days(30))
        self.assertTrue(c30["published"])
        self.assertEqual(c30["mae"], 1.0)
        self.assertIsNotNone(c30["ci95"])
        self.assertEqual(sorted(c30["ci95_sensitivity"]), ["3", "5"])

    def test_2_issue_day_unit(self):
        rows = rows_for_days(3, start="2026-01-29")
        c = sa.cell(rows)
        self.assertEqual(c["n_days"], 3)          # issue days
        self.assertEqual(c["n_target_days"], 3)   # targets in February
        self.assertTrue(all(d.startswith("2026-01") for d in rows))

    def test_3_complete_bins(self):
        rows = rows_for_days(3)
        days = sorted(rows)
        meta = {"expected": {d: {"s1": 24} for d in days},
                "bin_end": {d: datetime(2026, 1, 10, tzinfo=timezone.utc)
                            for d in days},
                "truth_end": datetime(2026, 1, 11, tzinfo=timezone.utc)}
        # 4 scored of 24 expected: below one half, all excluded
        kept, excl = sa._complete_filter(rows, meta)
        self.assertEqual(kept, {})
        self.assertEqual(len(excl), 3)
        meta["expected"] = {d: {"s1": 8} for d in days}  # exactly half
        kept, excl = sa._complete_filter(rows, meta)
        self.assertEqual(sorted(kept), days)
        self.assertEqual(excl, [])
        meta["truth_end"] = datetime(2026, 1, 9, tzinfo=timezone.utc)
        kept, excl = sa._complete_filter(rows, meta)
        self.assertEqual(kept, {})
        self.assertIn("truth", excl[0]["reason"])

    def test_4_moving_block_bootstrap(self):
        # strongly autocorrelated day errors: block intervals wider
        day_lists = [[(float(i // 5), 0.0)] * 4 for i in range(30)]
        block = sa._boot_ci(day_lists, ["mae"], block_len=4)["mae"]
        indep = sa._boot_ci(day_lists, ["mae"], block_len=1)["mae"]
        self.assertGreater(block[1] - block[0], indep[1] - indep[0])
        again = sa._boot_ci(day_lists, ["mae"], block_len=4)["mae"]
        self.assertEqual(block, again)  # seeded reproducibility

    def test_5_paired_ranking(self):
        base = datetime(2026, 1, 1).date()
        def src(err):
            return {"0-24": {
                (base + timedelta(days=i)).isoformat():
                    [(f"2026-02-{(i % 28) + 1:02d}T{h:02d}:00Z",
                      1.0 + err, 1.0) for h in range(4)]
                for i in range(30)}}
        same = sa.paired_rankings({"A": src(0.1), "B": src(0.1)})
        e = same["0-24"][0]
        self.assertEqual(e["mae_difference_a_minus_b"], 0.0)
        self.assertNotIn("ranks above", e["statement"])
        small = sa.paired_rankings({"A": src(0.10), "B": src(0.11)})
        self.assertIn("below the important-difference floor",
                      small["0-24"][0]["statement"])
        big = sa.paired_rankings({"A": src(0.0), "B": src(0.2)})
        self.assertIn("A ranks above B", big["0-24"][0]["statement"])
        self.assertIsNotNone(big["0-24"][0]["p_value_holm"])
        short = sa.paired_rankings({"A": {"0-24": dict(
            list(src(0.0)["0-24"].items())[:10])},
            "B": {"0-24": dict(list(src(0.2)["0-24"].items())[:10])}})
        e = short["0-24"][0]
        self.assertIsNone(e["mae_difference_a_minus_b"])
        self.assertIsNone(e["p_value"])
        self.assertEqual(sa.holm_adjust([0.01, 0.04, 0.03]),
                         [0.03, 0.06, 0.06])

    def test_6_spec_period_index(self):
        days = [{"ndbc": {"status": "ok", "stations": {"46222": {
            "spec_rows": [["2026-12-10T12:00Z", 9.9, 0.5, 13.5, 0.2,
                           "WNW"]]}}}}]
        idx = sa.spec_index(days)
        (_times, m), = idx.values()
        direction, period = next(iter(m.values()))
        self.assertEqual(period, 13.5)       # SwP, index 3
        self.assertEqual(direction, 292.5)   # SwD, index 5

    def test_7_frozen_terciles(self):
        self.assertEqual(sa.TERCILES_M,
                         {"46222": (0.76, 1.00), "46224": (0.77, 0.98)})
        with open(os.path.join(ROOT, "research", "scoring-rules.md"),
                  encoding="utf-8") as f:
            rules = f.read()
        for token in ("0.76", "1.00", "0.77", "0.98", "188,820",
                      "187,334"):
            self.assertIn(token, rules)

    def test_8_rule3_frozen_matcher(self):
        name, _ = sa.match_posting(
            "Seal Beach – 150 feet upcoast and 150 feet downcoast of "
            "14 th Street")
        self.assertEqual(name, "Seal Beach Pier")
        name, reason = sa.match_posting(
            "Laguna Beach – 75 feet upcoast and 75 feet downcoast of "
            "the Broadway Creek at Laguna Main Beach")
        self.assertIsNone(name)
        self.assertIn("not a scored break", reason)
        days = sa.load_days(ROOT)
        r3 = sa.rule3_water(days)
        total = sum(r3["counts"].values())
        per_break_total = sum(sum(c.values())
                              for c in r3["per_break"].values())
        self.assertEqual(total, per_break_total)  # no double counting
        self.assertGreater(
            r3["per_break"]["Seal Beach Pier"]["flagged_posted"]
            + r3["per_break"]["Seal Beach Pier"]["not_posted"], 0)
        for u in r3["unmatched_postings"]:
            self.assertEqual(u["disposition"], "no-break")
            self.assertTrue(u["reason"])

    def test_9_srf_period_cells(self):
        self.assertEqual(
            sa.parse_srf_claim("Surf Height...3 to 5 feet, sets to 6 feet"),
            (3.0, 5.0, 6.0))
        self.assertEqual(
            sa.parse_srf_claim("Surf Height...2 to 4 feet with sets to 5 feet"),
            (2.0, 4.0, 5.0))
        text = ("\n.TODAY...\nSurf Height...................3 to 5 feet, "
                "sets to 6 feet.\n\n.FRIDAY...\n"
                "Surf Height...................3 to 6 feet, sets to 7 feet.\n")
        days = [{"meta": {"date": "2026-12-17"},
                 "nws_srf": {"status": "ok",
                             "issued": "2026-12-17T08:11:00+00:00",
                             "section_text": text},
                 "cdip_mop": {"status": "pending"}}]
        future = datetime(2026, 12, 20, tzinfo=timezone.utc)
        idx = {stn: ([future], {future: 1.0}) for stn in ("46222", "46224")}
        out = sa.rule6_srf(days, idx)
        self.assertEqual(out["cells"]["period_1"]["n_claims"], 1)
        self.assertEqual(out["cells"]["period_2"]["n_claims"], 1)
        self.assertEqual(out["cells"]["period_1"]["per_day"], [])
        self.assertIsNone(out["cells"]["period_1"]["ratio_vs_T1"])

    def test_10_11_12_integration_real_archive(self):
        with open(os.path.join(ROOT, "data", "archive", "scores.json"),
                  encoding="utf-8") as f:
            s = json.load(f)
        # The committed file keeps the version it was computed under
        # until the next run.
        self.assertIn(s["rules_version"],
                      ("v3 (2026-12-17)", sa.RULES_VERSION))
        # climatology retired vs T1, kept at MOP-point truth
        for bins in s["rule1_openmeteo_vs_buoy_ft"]["pooled"].values():
            self.assertNotIn("climatology", bins)
        for bins in s["rule2_cdip_model_truth_m"].values():
            self.assertIn("climatology", bins)
        cdip = s["rule6_hs_claim_sources_m"][
            "CDIP MOP forecast (model output)"]
        for bins in cdip["T1"].values():
            self.assertNotIn("climatology", bins)
        for bins in cdip["T2"].values():
            self.assertIn("climatology", bins)
        # named-model identity / null integrity
        status = {x["source_id"]: x["status"]
                  for x in s["rule6_source_status"]}
        labels = {x["source_id"]: x["label"]
                  for x in s["rule6_source_status"]}
        self.assertEqual(status["ecmwf_wam01"], "all_null")
        # collector v6 ids: not_archived until the first v6 day is
        # archived, then eligible/returning/all_null by the gate
        for sid in ("ecmwf_wam025", "ncep_gfswave025"):
            self.assertIn(status[sid], ("not_archived", "eligible",
                                        "returning_all_null_gate",
                                        "all_null"))
        self.assertIn("height only", labels["ecmwf_wam025"])
        self.assertIn("GFS Wave", labels["ncep_gfswave025"])
        self.assertNotIn("gfs_wave", status)
        self.assertEqual(status["nwps_46224"], "not_archived")
        self.assertEqual(status["meteofrance_wave_alias"],
                         "identical_series_merged_into_best_match")
        sources = list(s["rule6_hs_claim_sources_m"])
        self.assertTrue(any("resolved to MFWAM" in x for x in sources))
        self.assertFalse(any("ECMWF WAM 9 km" in x for x in sources))
        # driver cells exclude pre-driver days
        prov = s["rule2_driver_provenance"]
        self.assertEqual(prov["pre_driver_days_excluded_from_driver_cells"],
                         ["2026-12-04", "2026-12-05"])
        # Rule 5 absent until packet freezes (row 12 deferred)
        self.assertNotIn("rule5", json.dumps(s).lower()
                         .replace("rule5_brier_skill", ""))
        # headline suppression scan
        metric_keys = {"mae", "bias", "rmse", "correlation",
                       "scatter_index", "value", "ci95",
                       "ci95_sensitivity", "ratio_vs_T1", "ratio_vs_T3",
                       "spearman_vs_T1", "spearman_vs_T3",
                       "change_skill_T3", "mae_difference_a_minus_b",
                       "p_value", "p_value_holm", "band_hit_rate"}
        bad = []
        def walk(o, path=""):
            if isinstance(o, dict):
                if o.get("published") is False:
                    hit = [k for k in metric_keys if o.get(k) is not None]
                    if hit:
                        bad.append((path, hit))
                for k, v in o.items():
                    walk(v, path + "/" + k)
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, f"{path}[{i}]")
        walk(s)
        self.assertEqual(bad, [])
        self.assertNotIn("-1.257", json.dumps(s))

    def test_11b_collector_v6_source_labels(self):
        # Synthetic collector-v6 day: wam025 height-only (partitions
        # null), GFS Wave present, best-match labeled MFWAM.
        spots = ["Blackies / Newport Pier", "Newport, low 30s",
                 "Huntington Pier", "Crystal Cove",
                 "San Clemente Pier"]
        times = [f"2026-12-19T{h:02d}:00" for h in range(24)]
        def hourly(h, partitions=True):
            return {"time": times, "wave_height": [h] * 24,
                    "swell_wave_height": [h] * 24 if partitions
                    else [None] * 24,
                    "secondary_swell_wave_height": [0.1] * 24,
                    "secondary_swell_wave_period": [12.0] * 24,
                    "secondary_swell_wave_direction": [200.0] * 24}
        day = {
            "meta": {"date": "2026-12-19",
                     "captured_at": "2026-12-19T14:12:00+00:00",
                     "collector": "server/collect_archive.py v6"},
            "ours": {"doc": {"spots": [
                {"name": n, "buoy": {"station": "46222"}}
                for n in spots]}},
            "openmeteo": {
                "status": "ok",
                "spots": {n: {"marine_hourly": hourly(1.0)}
                          for n in spots},
                "models": {
                    "ecmwf_wam025": {n: {"hourly": hourly(0.9, False)}
                                     for n in spots},
                    "meteofrance_wave": {n: {"hourly": hourly(1.0)}
                                         for n in spots},
                    "ncep_gfswave025": {n: {"hourly": hourly(1.1)}
                                        for n in spots}},
                "model_labels": {
                    "ecmwf_wam025": "ECMWF WAM 0.25 deg (height only)",
                    "meteofrance_wave": "MFWAM (Meteo-France)",
                    "ncep_gfswave025": "GFS Wave 0.25 deg"},
                "best_match_identity": {
                    "status": "resolved",
                    "resolved_to": "meteofrance_wave"}},
            "cdip_mop": {"status": "pending"}}
        _result, _rank, status_rows, _excl = sa.rule6_hs([day], {}, {})
        status = {x["source_id"]: x["status"] for x in status_rows}
        labels = {x["source_id"]: x["label"] for x in status_rows}
        self.assertEqual(status["ecmwf_wam025"], "eligible")
        self.assertEqual(status["ncep_gfswave025"], "eligible")
        # historical id absent from a v6-only archive: not_archived
        # here, all_null once pre-v6 days are in the archive
        self.assertEqual(status["ecmwf_wam01"], "not_archived")
        self.assertIn("height only", labels["ecmwf_wam025"])
        self.assertIn("GFS Wave", labels["ncep_gfswave025"])
        self.assertNotIn("gfs_wave", status)

    def test_13_rule7_subfloor_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            priv = os.path.join(tmp, "private")
            os.makedirs(priv)
            os.makedirs(os.path.join(tmp, "data", "face-archive"))
            os.makedirs(os.path.join(tmp, "data", "checkins"))
            header = {"date": "2026-12-17",
                      "issue_time_utc": "2026-12-17T14:12:00Z",
                      "engine_version": fa.ENGINE_VERSION, "status": "ok"}
            rows = [{"break": "Blackies / Newport Pier",
                     "mop_point": "OC427", "proxy": False,
                     "cluster": "Newport",
                     "target_time_utc": "2026-12-17T18:00:00Z",
                     "target_date_local": "2026-12-17",
                     "target_hour_local": 10, "lead_h": 4.0,
                     "status": "ok", "interpolated": False,
                     "F_lo": 2.0, "F_hi": 2.54, "face_set_ft": 3.34}]
            path = fa._write_private(priv, "2026-12-17", header, rows)
            comm = os.path.join(tmp, "data", "face-archive",
                                "commitments.jsonl")
            fa._commit(comm, "2026-12-17", path, "ok")
            with open(os.path.join(tmp, "data", "checkins",
                                   "checkins.jsonl"), "w") as f:
                f.write(json.dumps({
                    "v": 1, "ts": "2026-12-17T19:00:00Z",
                    "device": "dev1", "spot": "Blackies / Newport Pier",
                    "date": "2026-12-17", "hour": 10, "rating": "right",
                    "size_band": 1}) + "\n")
            old = os.environ.get("SOCAL_FACE_ARCHIVE_DIR")
            os.environ["SOCAL_FACE_ARCHIVE_DIR"] = priv
            try:
                out = sa.rule7_face(tmp)
                self.assertTrue(out["archive_verified"])
                self.assertEqual(out["status"], "not enough reports yet")
                blob = json.dumps(out)
                self.assertNotIn("n_records", blob)
                self.assertNotIn("band_hit_rate", blob)
                with open(path, "a") as f:
                    f.write('{"break": "forged"}\n')
                out = sa.rule7_face(tmp)
                self.assertFalse(out["archive_verified"])
            finally:
                if old is None:
                    os.environ.pop("SOCAL_FACE_ARCHIVE_DIR", None)
                else:
                    os.environ["SOCAL_FACE_ARCHIVE_DIR"] = old
        # reconstruction from private archive alone (face archive suite
        # covers this in depth; smoke-check the entry point exists)
        self.assertTrue(callable(fa.reconstruct_cell))

    def test_14_alpha_spending(self):
        ab = sa.alpha_boundaries()
        self.assertEqual(ab["look_issue_days"], [30, 60, 90, 180])
        for got, want in zip(ab["cumulative_alpha_spent"],
                             [0.0000, 0.0007, 0.0056, 0.0500]):
            self.assertAlmostEqual(got, want, delta=0.0002)
        bounds = ab["critical_z"]
        self.assertTrue(bounds[0] > bounds[1] > bounds[2] > bounds[3])
        self.assertAlmostEqual(bounds[3], 1.98, delta=0.05)
        gate = sa.promotion_gate({"version": "x"}, 0, 5.0, 0.05, 0.02)
        self.assertTrue(gate["promote"])
        off = sa.promotion_gate({"version": "x"}, 0, 5.0, 0.05, 0.02,
                                scheduled=False)
        self.assertEqual(off["look_index_spent"], 1)  # spends next look
        weak = sa.promotion_gate({"version": "x"}, 0, 0.1, 0.021, 0.02)
        self.assertFalse(weak["promote"])

    def test_d14_rule4_cap_definition(self):
        # elevated at a non-outlet core spot is not capped; elevated
        # at an outlet is. Core spots here are non-outlets, so an
        # elevated core day lands uncapped under D14.
        idx = {"46222": ([datetime(2026, 12, 10, 18,
                                    tzinfo=timezone.utc)],
                         {datetime(2026, 12, 10, 18,
                                   tzinfo=timezone.utc): 1.0})}
        days = [{"meta": {"date": "2026-12-10"},
                 "ours": {"doc": {"spots": [{
                     "name": "Blackies / Newport Pier",
                     "verdict": "Pick your window",
                     "buoy": {"station": "46222"},
                     "runoff": {"state": "clean"},
                     "outlook": {"level": "elevated"}}]}}}]
        out = sa.rule4_verdicts(days, idx)
        self.assertIn("Pick your window", out["uncapped"])
        self.assertEqual(out["capped"], {})


if __name__ == "__main__":
    unittest.main()
