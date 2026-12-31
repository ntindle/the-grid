import unittest
import numpy as np
from grid.qspa_replay import inverse_band, band_weights, conditioned, NPTS


class QspaTests(unittest.TestCase):
    def test_full_complex_response_inverse_and_out_of_band_rejection(self):
        t = np.arange(NPTS)
        native = np.sin(2*np.pi*32*t/NPTS)
        extra = 3*np.cos(2*np.pi*100*t/NPTS)
        h = np.full(NPTS//2+1, 3+4j)
        observed = np.fft.irfft(np.fft.rfft(native+extra)*h, n=NPTS)
        out, _ = inverse_band(observed, h)
        np.testing.assert_allclose(out, native, atol=1e-12)

    def test_no_inversion_outside_band_and_invalid_active_response(self):
        x = np.arange(NPTS)
        h = np.ones(NPTS//2+1, complex)
        h[0] = np.nan
        self.assertTrue(np.isfinite(inverse_band(x, h)[0]).all())
        h[32] = 0
        with self.assertRaisesRegex(ValueError, "ill-conditioned"):
            inverse_band(x, h)

    def test_fixed_taper_and_linear_detrend(self):
        t = np.arange(NPTS)
        np.testing.assert_allclose(conditioned(10+3*t), 0, atol=1e-9)
        w = band_weights(np.array([0., .001, .00125, .0015, .003, .005, .0055, .006]))
        np.testing.assert_allclose(w, [0,0,.5,1,1,1,.5,0], atol=1e-12)
        with self.assertRaises(ValueError):
            conditioned(t[:-1])
