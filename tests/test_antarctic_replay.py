import unittest

import numpy as np

from grid.antarctic_replay import pair_metrics, pressure_context, to_si, CONTRACTS, SBA
from grid.qspa_comparison import EXPECTED


class AntarcticReplayTests(unittest.TestCase):
    def test_pair_specific_clock_guard_retains_others_and_rms(self):
        t=np.arange(12,dtype=np.int64)*10**9
        ts=np.stack([t,t+3000,t+700000000])
        values=np.stack([np.arange(12),-2*np.arange(12),3*np.arange(12)])
        out=pair_metrics(values,ts,0,12)
        self.assertAlmostEqual(out["zero_lag_correlation"][0][1],-1)
        self.assertIsNone(out["zero_lag_correlation"][0][2])
        self.assertIsNone(out["zero_lag_correlation"][1][2])
        self.assertEqual(out["pair_max_label_skew_ns"][0][2],700000000)
        self.assertGreater(out["rms_si"][2],0)
        self.assertEqual(out["rms_si"],pair_metrics(values,np.stack([t]*3),0,12)["rms_si"])

    def test_native_field_unit_and_orientation_contracts(self):
        a=np.array([1.,-2.])
        y,units=to_si(a,"nT")
        np.testing.assert_array_equal(y,a*1e-9)
        self.assertEqual(units,"T")
        np.testing.assert_array_equal(to_si(a,"T")[0],a)
        self.assertEqual(CONTRACTS[EXPECTED[5]][2],"north")
        self.assertEqual(CONTRACTS[SBA[2]][2],"east")
        self.assertEqual(CONTRACTS[SBA[3]][2],"north")
        with self.assertRaises(ValueError):
            to_si(a,"counts")

    def test_pressure_polynomial_preserves_unqualified_slots(self):
        counts=np.array([-100,0,100,200])
        a=pressure_context(counts,[80000.,100.],[80000.,90000.])
        self.assertEqual(a["calibrated_point_values"],[None,80000.,90000.,None])
        self.assertEqual(a["qualified_points"],2)
        b=pressure_context(counts,[0.,.1],[0.,0.])
        self.assertEqual(b["calibrated_point_values"],[None]*4)
        self.assertEqual(b["qualified_points"],0)
