#!/usr/bin/env python3
"""Pass tests for the face archive (research/FACE_ARCHIVE_BRIEF.md).

Run: cd server && python3 -m unittest test_face_archive -v
All tests run in temp dirs; none touches the real private archive,
the real commitments file, or the network (the one real-capture
evidence run is recorded in research/face-archive-results.md).
"""
import hashlib
import json
import os
import tempfile
import unittest

import face_archive as fa


def synthetic_day(private_dir, date_s, issue="2026-12-17T14:12:00Z"):
    """A minimal exact archive: two Newport breaks, hourly rows."""
    header = {"date": date_s, "issue_time_utc": issue,
              "engine_version": fa.ENGINE_VERSION, "status": "ok"}
    rows = []
    for name, point, lo in (("Blackies / Newport Pier", "OC427", 2.0),
                            ("Newport, low 30s", "OC447", 3.0)):
        for hour in range(7, 18):
            rows.append({
                "break": name, "mop_point": point, "proxy": False,
                "cluster": "Newport",
                "target_time_utc": f"{date_s}T{hour + 8:02d}:00:00Z",
                "target_date_local": date_s, "target_hour_local": hour,
                "lead_h": float(hour), "status": "ok",
                "interpolated": False, "F_lo": lo, "F_hi": lo * 1.27,
                "face_set_ft": lo * 1.67, "partitions_kept": 1,
                "mop_hs_m": 0.5, "eta_m": 1.0, "depth_capped": False})
    return fa._write_private(private_dir, date_s, header, rows)


class FaceArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.priv = os.path.join(self.tmp.name, "private")
        self.comm = os.path.join(self.tmp.name, "commitments.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def test_1_rule7_cell_reconstruction(self):
        synthetic_day(self.priv, "2026-12-17")
        checkins = [
            {"break": "Blackies / Newport Pier", "date": "2026-12-17",
             "hour": 9, "size_band": 1},    # 1-3 ft vs [2.0, 2.54]: hit
            {"break": "Newport, low 30s", "date": "2026-12-17",
             "hour": 10, "size_band": 1},   # 1-3 ft vs [3.0, 3.81]: miss
            {"break": "Blackies / Newport Pier", "date": "2026-12-17",
             "hour": 9, "size_band": 4},    # same row, far band
        ]
        cell = fa.reconstruct_cell(self.priv, "Newport", "0-24", checkins)
        self.assertEqual(cell["matched"], 3)
        self.assertAlmostEqual(cell["band_hit_rate"], 1 / 3)
        self.assertGreater(cell["mean_width_ft"], 0)

    def test_2_chain_verifies_and_tamper_fails(self):
        p1 = synthetic_day(self.priv, "2026-12-17")
        fa._commit(self.comm, "2026-12-17", p1, "ok")
        p2 = synthetic_day(self.priv, "2026-12-18",
                           issue="2026-12-18T14:12:00Z")
        row2 = fa._commit(self.comm, "2026-12-18", p2, "ok")
        with open(self.comm, "rb") as f:
            line1 = f.read().split(b"\n")[0]
        self.assertEqual(row2["prev_commitment_sha256"],
                         hashlib.sha256(line1).hexdigest())
        ok, msgs = fa.verify(self.priv, self.comm)
        self.assertTrue(ok, msgs)
        with open(p1, "a") as f:  # tamper with day 1 after commitment
            f.write('{"break": "forged"}\n')
        ok, msgs = fa.verify(self.priv, self.comm)
        self.assertFalse(ok)
        self.assertTrue(any("2026-12-17" in m for m in msgs), msgs)

    def test_3_failure_hole_and_chain_continues(self):
        row = fa.capture(date_s="2026-12-17", private_dir=self.priv,
                         commitments_path=self.comm,
                         simulate_failure=True)
        self.assertEqual(row["status"], "hole")
        self.assertIsNone(row["prev_commitment_sha256"])  # genesis
        with open(os.path.join(self.priv, "2026-12-17.jsonl")) as f:
            header = json.loads(f.readline())
        self.assertEqual(header["status"], "hole")
        self.assertIn("simulated", header["hole_reason"])
        p2 = synthetic_day(self.priv, "2026-12-18",
                           issue="2026-12-18T14:12:00Z")
        fa._commit(self.comm, "2026-12-18", p2, "ok")
        ok, msgs = fa.verify(self.priv, self.comm)
        self.assertTrue(ok, msgs)

    def test_4_coarsening_residual_uncertainty(self):
        # Per-break exact values spread around the cluster median;
        # the coarsened archive must not recover them to better than
        # the declared 1 ft resolution.
        header = {"date": "2026-12-17",
                  "issue_time_utc": "2026-12-17T14:12:00Z",
                  "engine_version": fa.ENGINE_VERSION, "status": "ok"}
        rows = []
        exact = {}
        for i, name in enumerate(
                [n for n, c in fa.CLUSTERS.items() if c == "Newport"]):
            lo = 1.0 + 0.7 * i
            exact[name] = lo
            rows.append({"break": name, "mop_point": f"OC{i:03d}",
                         "proxy": False, "cluster": "Newport",
                         "target_time_utc": "2026-12-17T18:00:00Z",
                         "target_date_local": "2026-12-17",
                         "target_hour_local": 10, "lead_h": 4.0,
                         "status": "ok", "interpolated": False,
                         "F_lo": lo, "F_hi": lo * 1.27,
                         "face_set_ft": lo * 1.67})
        path = fa._write_private(self.priv, "2026-12-17", header, rows)
        _h, coarse = fa.coarsen(path)
        self.assertEqual(len(coarse), 1)
        est = coarse[0]["F_lo_median_ft"]
        residuals = [abs(v - est) for v in exact.values()]
        # best possible per-break recovery from the median alone
        # leaves most breaks off by more than the 1 ft resolution
        self.assertGreater(sum(r > 1.0 for r in residuals),
                           len(residuals) // 2)

    def test_append_only_refuses_recapture(self):
        p1 = synthetic_day(self.priv, "2026-12-17")
        fa._commit(self.comm, "2026-12-17", p1, "ok")
        with self.assertRaises(FileExistsError):
            fa.capture(date_s="2026-12-17", private_dir=self.priv,
                       commitments_path=self.comm, simulate_failure=True)


if __name__ == "__main__":
    unittest.main()
