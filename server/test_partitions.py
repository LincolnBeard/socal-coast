"""Tests for /api/partitions partitioning (brief:
research/PARTITION_TILE_BRIEF.md). Synthetic spectra only; live
verification numbers are reported in the build handoff."""
import math
import unittest
from unittest import mock

import coast

FREQ = [0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11, 0.12, 0.13,
        0.14, 0.15, 0.16, 0.17, 0.18, 0.20, 0.22, 0.25, 0.30, 0.40]
BW = [0.01] * 15 + [0.02, 0.02, 0.03, 0.05, 0.10]


def spectrum(peaks):
    """Energy density with Gaussian bumps at (freq_idx, hs_m, dp_deg)."""
    E = [0.0] * len(FREQ)
    a1 = [0.0] * len(FREQ)
    b1 = [0.0] * len(FREQ)
    for idx, hs, dp in peaks:
        m0 = (hs / 4.0) ** 2
        weights = [math.exp(-((i - idx) ** 2) / 1.2) for i in range(len(FREQ))]
        scale = m0 / sum(w * b for w, b in zip(weights, BW))
        for i, w in enumerate(weights):
            e = w * scale
            E[i] += e
            a1[i] += e * math.cos(math.radians(dp))
            b1[i] += e * math.sin(math.radians(dp))
    for i in range(len(FREQ)):
        if E[i] > 0:
            r = math.hypot(a1[i], b1[i]) / E[i]
            a1[i] = a1[i] / E[i] * min(r, 0.95) / r if r else 0.0
            b1[i] = b1[i] / E[i] * min(r, 0.95) / r if r else 0.0
    hs_total = 4.0 * math.sqrt(sum(e * b for e, b in zip(E, BW)))
    return E, a1, b1, hs_total


class PartitionSpectrumTest(unittest.TestCase):
    def test_two_components_quadrature_and_kinds(self):
        E, a1, b1, hs = spectrum([(2, 0.8, 200.0), (10, 0.4, 245.0)])
        comps = coast.partition_spectrum(FREQ, BW, E, a1, b1, hs, 220.0)
        self.assertEqual(len(comps), 2)
        self.assertEqual(comps[0]["kind"], "swell")      # energy order
        self.assertEqual(comps[1]["kind"], "wind_sea")
        quad = math.sqrt(sum(c["hs_m"] ** 2 for c in comps))
        self.assertLess(abs(quad - hs) / hs, 0.05)
        self.assertAlmostEqual(comps[0]["dp_deg"], 200.0, delta=3.0)
        self.assertAlmostEqual(comps[1]["dp_deg"], 245.0, delta=3.0)

    def test_qc_failure_raises(self):
        E, a1, b1, hs = spectrum([(2, 0.8, 200.0)])
        with self.assertRaises(ValueError):
            coast.partition_spectrum(FREQ, BW, E, a1, b1, hs * 1.5, 220.0)

    def test_at_most_three_components(self):
        E, a1, b1, hs = spectrum([(1, 0.7, 190.0), (5, 0.5, 220.0),
                                  (9, 0.4, 240.0), (14, 0.35, 250.0)])
        comps = coast.partition_spectrum(FREQ, BW, E, a1, b1, hs, 220.0)
        self.assertLessEqual(len(comps), 3)


class FallbackTest(unittest.TestCase):
    def test_forced_failure_returns_labeled_bulk(self):
        bulk = {"point": "OC427", "t": "2026-12-18T20:00Z", "hs_m": 0.358,
                "tp_s": 7.1, "dp_deg": 234, "proxy": False}
        with mock.patch.object(coast, "_partitions_point",
                               side_effect=RuntimeError("forced")), \
             mock.patch.object(coast, "_mop_doc", return_value=bulk):
            doc = coast._partitions_doc("OC427", False, {}, 11)
        self.assertEqual(doc["error"], "forced")
        self.assertEqual(doc["components"],
                         [{"hs_m": 0.358, "tp_s": 7.1, "dp_deg": 234,
                           "kind": "bulk"}])


if __name__ == "__main__":
    unittest.main()
