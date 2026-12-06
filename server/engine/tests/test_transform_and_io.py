"""Transform, wind-sea blend, OPeNDAP parser and USGS client tests
(offline, no network)."""
import math
import unittest
from unittest import mock

from engine import transform as T
from engine import usgs, windsea
from engine.net import parse_ascii


class Dispersion(unittest.TestCase):
    def test_deep_and_shallow_limits(self):
        T_ = 10.0
        self.assertAlmostEqual(T.celerity(T_, 5000.0), T.deep_c(T_), places=6)
        self.assertAlmostEqual(T.celerity(T_, 0.05), math.sqrt(T.G * 0.05), places=3)
        self.assertAlmostEqual(T.shoaling_coeff(T_, 5000.0), 1.0, places=6)

    def test_dispersion_residual(self):
        for per, h in ((6.0, 10.0), (15.0, 10.0), (20.0, 3.0)):
            k = T.wavenumber(per, h)
            w = 2 * math.pi / per
            self.assertAlmostEqual(T.G * k * math.tanh(k * h), w * w, places=9)


class Breaker(unittest.TestCase):
    def test_komar_gaughan_forms_agree(self):
        # CEM II-4-8 form vs the 0.39 g^(1/5) (T H0^2)^(2/5) form.
        for H0, per in ((1.0, 8.0), (2.0, 15.0), (0.5, 6.0)):
            a = T.komar_gaughan(H0, per)
            b = 0.39 * T.G ** 0.2 * (per * H0 * H0) ** 0.4
            self.assertAlmostEqual(a / b, 0.56 / (2 * math.pi) ** 0.2 / 0.39, places=9)
            self.assertLess(abs(a / b - 1), 0.01)

    def test_depth_cap_binds_at_low_tide(self):
        prof = {"slope": 0.02, "control_depth_m": 1.0, "c_spot": 1.2}
        lo = T.breaking(2.5, 14.0, 10.0, 0.0, 0.0, prof)
        hi = T.breaking(2.5, 14.0, 10.0, 0.0, 1.8, prof)
        self.assertTrue(lo["depth_capped"])
        self.assertLess(lo["hb_m"], hi["hb_m"])

    def test_oblique_breaks_smaller(self):
        prof = T.SPOT_PROFILES["default"]
        a = T.breaking(1.0, 12.0, 10.0, 0.0, 1.0, prof)["hb_uncapped_m"]
        b = T.breaking(1.0, 12.0, 10.0, 50.0, 1.0, prof)["hb_uncapped_m"]
        self.assertLess(b, a)

    def test_face_ratios(self):
        f = T.face_from_partitions([{"hs_m": 1.0, "tp_s": 12.0, "rel_deg": 0.0}], 10.0, 1.0)
        self.assertAlmostEqual(f["face_max_ft"] / f["face_min_ft"], 1.27)
        self.assertAlmostEqual(f["face_set_ft"] / f["face_min_ft"], 1.67)
        self.assertAlmostEqual(f["face_min_ft"], 3.28084 * 1.2 * f["hb_tot_m"])

    def test_energy_combination(self):
        p = [{"hs_m": 1.0, "tp_s": 12.0, "rel_deg": 0.0},
             {"hs_m": 0.5, "tp_s": 6.0, "rel_deg": 10.0}]
        f = T.face_from_partitions(p, 10.0, 1.0)
        self.assertAlmostEqual(f["hb_tot_m"],
                               math.sqrt(sum(x["hb_m"] ** 2 for x in f["partitions"])))


class WindSea(unittest.TestCase):
    FREQ = [0.06, 0.1, 0.2]
    BW = [0.01, 0.01, 0.05]

    def test_offshore_wind_adds_nothing(self):
        E = [1.0, 0.5, 0.1]
        p, why = windsea.blend(self.FREQ, self.BW, E, 220.0, 15.0, 40.0, 1.0, 5.0, None)
        self.assertIsNone(p)
        self.assertEqual(why, "wind_not_onshore")

    def test_deficit_only_and_labeled(self):
        E = [1.0, 0.5, 0.1]
        have = windsea.mop_sea_hs(self.FREQ, self.BW, E)
        p, why = windsea.blend(self.FREQ, self.BW, E, 220.0, 15.0, 230.0, 1.2, 5.0, 250.0)
        self.assertEqual(why, "added")
        self.assertTrue(p["estimated"])
        self.assertAlmostEqual(p["hs_m"], math.sqrt(1.2 ** 2 - have ** 2))

    def test_no_deficit(self):
        E = [1.0, 0.5, 5.0]
        p, why = windsea.blend(self.FREQ, self.BW, E, 220.0, 15.0, 230.0, 0.5, 5.0, None)
        self.assertIsNone(p)
        self.assertEqual(why, "no_deficit")


class Opendap(unittest.TestCase):
    AGG = """Dataset {
} x;
---------------------------------------------
waveHs[2][2]
[0], 0.96, 0.97
[1], 0.94, 0.95

waveModelInputSource[1][2]
[0], "191p1-067p1___", "191p1-220p1___"

waveEnergyDensity[2][3][1]
[0][0], 0.1
[0][1], 0.2
[0][2], 0.3
[1][0], 0.4
[1][1], 0.5
[1][2], 0.6

metaSiteLabel[2]
"D0101", "D0102"
"""
    SITE = """Dataset {
} y;
---------------------------------------------
waveEnergyDensity.waveEnergyDensity[2][3]
[0], 1.5E-6, 4.5E-6, 1.3E-5
[1], 2.1E-6, 6.3E-6, 1.4E-5

waveEnergyDensity.waveTime[2]
1743465600, 1743469200

metaWaterDepth, 10.04
metaShoreNormal, 221.97
"""

    def test_aggregate_shapes(self):
        d = parse_ascii(self.AGG)
        self.assertEqual(d["waveHs"], [[0.96, 0.97], [0.94, 0.95]])
        self.assertEqual(d["waveModelInputSource"], [["191p1-067p1", "191p1-220p1"]])
        self.assertEqual(d["waveEnergyDensity"][1][2][0], 0.6)
        self.assertEqual(d["metaSiteLabel"], ["D0101", "D0102"])

    def test_grid_and_scalars(self):
        d = parse_ascii(self.SITE)
        self.assertEqual(d["waveEnergyDensity"][1][0], 2.1e-6)
        self.assertEqual(d["waveEnergyDensity.waveTime"], [1743465600.0, 1743469200.0])
        self.assertEqual(d["metaShoreNormal"], 221.97)


class USGS(unittest.TestCase):
    def test_latest_parses_and_flags_missing(self):
        docs = {
            "11078000": {"features": [{"properties": {
                "time": "2026-12-06T18:15:00+00:00", "value": "0.00",
                "unit_of_measure": "ft^3/s", "approval_status": "Provisional",
                "qualifier": None}}]},
            "11103500": {"features": []},
        }

        def fake(url, api_key=None, **kw):
            for gid, doc in docs.items():
                if f"USGS-{gid}" in url:
                    return doc
            raise RuntimeError("boom")
        with mock.patch.object(usgs, "_get", side_effect=fake):
            out = usgs.latest_discharge(["11078000", "11103500", "99999999"])
        self.assertEqual(out["11078000"]["cfs"], 0.0)
        self.assertEqual(out["11078000"]["status"], "ok")
        self.assertEqual(out["11103500"]["status"], "no_live_discharge")
        self.assertEqual(out["99999999"]["status"], "error")


if __name__ == "__main__":
    unittest.main()
