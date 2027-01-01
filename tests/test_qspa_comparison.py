import unittest
import numpy as np
from grid.qspa_replay import NPTS, inverse_band
from grid.qspa_comparison import BODY_BAND, summarize, EXPECTED, PHASES
from grid.replay import utc_ns


class QspaComparisonTests(unittest.TestCase):
    def test_body_band_keeps_phase_and_rejects_storm_band(self):
        t = np.arange(NPTS)
        body = np.sin(2*np.pi*432*t/NPTS)
        long = 2*np.cos(2*np.pi*32*t/NPTS)
        h = np.full(NPTS//2+1, 3+4j)
        raw = np.fft.irfft(np.fft.rfft(body+long)*h, n=NPTS)
        np.testing.assert_allclose(inverse_band(raw,h,BODY_BAND)[0],body,atol=1e-12)
        np.testing.assert_allclose(inverse_band(raw,h)[0],long,atol=1e-12)
        with self.assertRaises(ValueError):
            inverse_band(raw,h,(.02,.01,.08,.1))

    def test_all_blocks_survive_context_and_alignment_changes(self):
        t = np.arange(NPTS)
        values = np.stack([np.sin(t/7)*(i+1) for i in range(len(EXPECTED))])
        lo = utc_ns("2024-05-12T11:15:00Z")
        a = summarize(values,lo,300,True,PHASES)
        b = summarize(values,lo,300,True,{})
        c = summarize(values,lo,300,False,PHASES)
        self.assertEqual(len(a),24)
        self.assertEqual(a[0]["sample_index_range"],[1800,2100])
        self.assertEqual(a[-1]["sample_index_range"],[8700,9000])
        self.assertEqual(a[1]["annotations"],["Pdiff"])
        self.assertEqual(a[2]["annotations"],["PP"])
        for x,y,z in zip(a,b,c):
            self.assertEqual(x["demeaned_rms_native_units"],y["demeaned_rms_native_units"])
            self.assertEqual(x["demeaned_rms_native_units"],z["demeaned_rms_native_units"])
            self.assertEqual(x["zero_lag_correlation"],y["zero_lag_correlation"])
            self.assertIsNone(z["zero_lag_correlation"][0][1])
            self.assertAlmostEqual(x["rms_ratio_00_to_10"],.5)
