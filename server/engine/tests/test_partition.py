"""Partition QC and splitting tests (offline, no network).

Run: cd server && python3 -m unittest discover -s engine/tests -t .
"""
import math
import unittest

from engine.partition import (PartitionQCError, angdiff, hs_from_bands, partition,
                              qc_check, segments)

# MOP nowcast/hindcast band layout, verified from the aggregate file.
FREQ = [0.04, 0.045, 0.05, 0.055, 0.06, 0.065, 0.07, 0.075, 0.0813, 0.09, 0.1, 0.11,
        0.1225, 0.14, 0.16, 0.18, 0.2075, 0.25, 0.3125, 0.4]
BW = [0.005] * 8 + [0.0075, 0.01, 0.01, 0.01, 0.015, 0.02, 0.02, 0.02, 0.0325, 0.05,
                    0.075, 0.1]


def gauss(fp, peak, width):
    return [peak * math.exp(-((f - fp) / width) ** 2) for f in FREQ]


def moments(deg, r=0.9):
    """a1, b1 for a coming-from direction, CDIP convention atan2(b1,a1)."""
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


def bimodal():
    swell = gauss(0.065, 2.0, 0.006)     # ~15 s
    sea = gauss(0.16, 0.6, 0.025)        # ~6 s
    E = [a + b for a, b in zip(swell, sea)]
    a1, b1 = [], []
    for f in FREQ:
        a, b = moments(265 if f < 0.1 else 235)
        a1.append(a)
        b1.append(b)
    return E, a1, b1


class QCGate(unittest.TestCase):
    def test_reconstruction_matches_definition(self):
        E, _, _ = bimodal()
        m0 = sum(e * w for e, w in zip(E, BW))
        self.assertAlmostEqual(hs_from_bands(E, BW), 4 * math.sqrt(m0), places=12)

    def test_pass_within_5_percent(self):
        E, a1, b1 = bimodal()
        hs = hs_from_bands(E, BW)
        for scale in (1.0, 1.049, 0.953):
            ok, _, rel = qc_check(E, BW, hs * scale)
            self.assertTrue(ok, f"scale {scale} rel {rel}")
        out = partition(FREQ, BW, E, a1, b1, hs * 1.04, 220.0)
        self.assertTrue(out["qc"]["ok"])

    def test_fail_beyond_5_percent_raises(self):
        E, a1, b1 = bimodal()
        hs = hs_from_bands(E, BW)
        for scale in (1.06, 0.94, 2.0):
            with self.assertRaises(PartitionQCError):
                partition(FREQ, BW, E, a1, b1, hs * scale, 220.0)

    def test_boundary_is_strict(self):
        # rel error exactly 5% fails: the gate is "< 5%".
        E, _, _ = bimodal()
        hs = hs_from_bands(E, BW)
        ok, _, _ = qc_check(E, BW, hs / 1.05)
        self.assertFalse(ok)

    def test_missing_or_zero_waveHs_fails(self):
        E, a1, b1 = bimodal()
        for bad in (None, 0.0, -1.0):
            ok, _, _ = qc_check(E, BW, bad)
            self.assertFalse(ok)
            with self.assertRaises(PartitionQCError):
                partition(FREQ, BW, E, a1, b1, bad, 220.0)

    def test_fill_bands_count_as_zero(self):
        E, a1, b1 = bimodal()
        hs = hs_from_bands(E, BW)
        E2 = list(E)
        E2[0] = None  # fill band carrying ~no energy
        out = partition(FREQ, BW, E2, a1, b1, hs, 220.0)
        self.assertTrue(out["qc"]["ok"])

    def test_report_mode_does_not_raise(self):
        E, a1, b1 = bimodal()
        out = partition(FREQ, BW, E, a1, b1, 99.0, 220.0, enforce_qc=False)
        self.assertFalse(out["qc"]["ok"])


class Splitting(unittest.TestCase):
    def test_bimodal_splits_and_conserves_energy(self):
        E, a1, b1 = bimodal()
        segs = segments(E)
        self.assertEqual(len(segs), 2)
        self.assertEqual(sorted(i for s in segs for i in s), list(range(len(FREQ))))
        out = partition(FREQ, BW, E, a1, b1, hs_from_bands(E, BW), 220.0)
        parts = out["partitions"] + out["dropped"]
        m0 = sum(p["m0"] for p in parts)
        self.assertAlmostEqual(4 * math.sqrt(m0), hs_from_bands(E, BW), places=9)

    def test_roles_and_direction(self):
        E, a1, b1 = bimodal()
        out = partition(FREQ, BW, E, a1, b1, hs_from_bands(E, BW), 220.0)
        roles = {p["role"]: p for p in out["partitions"]}
        self.assertIn("primary_swell", roles)
        self.assertIn("wind_swell", roles)
        self.assertAlmostEqual(roles["primary_swell"]["tp_s"], 1 / 0.065, places=6)
        self.assertAlmostEqual(roles["primary_swell"]["dp_deg"], 265.0, places=6)
        self.assertAlmostEqual(roles["wind_swell"]["dp_deg"], 235.0, places=6)
        # r = 0.9 -> spread = sqrt(2(1-0.9)) rad
        self.assertAlmostEqual(roles["primary_swell"]["spread_deg"],
                               math.degrees(math.sqrt(0.2)), places=6)

    def test_shallow_valley_merges(self):
        a = gauss(0.06, 2.0, 0.008)
        b = gauss(0.075, 1.6, 0.008)
        E = [x + y for x, y in zip(a, b)]
        # two local maxima, but the valley between them is above half the
        # smaller peak -> one segment
        from engine.partition import _peaks
        self.assertEqual(len(_peaks(E)), 2)
        self.assertEqual(len(segments(E)), 1)

    def test_drop_rules(self):
        E, a1, b1 = bimodal()
        # shore normal 90: both partitions arrive from the far side of the
        # normal (> 85 deg off), so both drop and the fixed-band fallback
        # also drops them: nothing kept, nothing raised.
        out = partition(FREQ, BW, E, a1, b1, hs_from_bands(E, BW), 90.0)
        self.assertEqual(out["partitions"], [])
        self.assertTrue(all("drop_reason" in p for p in out["dropped"]))

    def test_cdip_convention_sample(self):
        # OC427 nowcast 2026-12-04T15Z band 4: a1 -0.85504305, b1 -0.51843774,
        # file waveMeanDirection 211.22966.
        d = math.degrees(math.atan2(-0.51843774, -0.85504305)) % 360
        self.assertAlmostEqual(d, 211.22966, places=3)

    def test_angdiff(self):
        self.assertEqual(angdiff(10, 350), 20)
        self.assertEqual(angdiff(350, 10), -20)
        self.assertEqual(angdiff(180, 0), 180)


if __name__ == "__main__":
    unittest.main()
