"""Synthetic FITS fixtures only: no observational data are bundled."""
from io import BytesIO
import unittest

import numpy as np
try:
    from astropy.io import fits
except ImportError:
    fits = None

from grid.fermi import GRB_221009A_TRIGGER_MET, read_fermi_pha


def _pha(overlap=False):
    origin = GRB_221009A_TRIGGER_MET
    start = origin + np.array([0, 0, 218.5, 277.5, 508, 600, 700])
    if overlap:
        start[4] = start[3] + 0.25
        start[3], start[4] = start[4], start[3]
    stop = start + 1
    stop[0] = start[0]
    primary = fits.PrimaryHDU()
    primary.header["INSTRUME"] = "GBM"
    primary.header["DETNAM"] = "NAI_04"
    primary.header["DATATYPE"] = "CTIME"
    table = fits.BinTableHDU.from_columns([
        fits.Column(name="TIME", format="D", array=start),
        fits.Column(name="ENDTIME", format="D", array=stop),
        fits.Column(name="EXPOSURE", format="E", array=[0] + [0.5] * (len(start) - 1)),
        fits.Column(name="COUNTS", format="2I", array=[[2, 3]] * len(start)),
        fits.Column(name="QUALITY", format="I", array=[1, 0, 0, 0, 0, 1, 0]),
    ], name="SPECTRUM")
    for key, value in {
        "TIMESYS": "TT", "TIMEUNIT": "s", "MJDREFI": 51910,
        "MJDREFF": 64.184 / 86400,
    }.items():
        table.header[key] = value
    bounds = fits.BinTableHDU.from_columns([
        fits.Column(name="CHANNEL", format="I", array=[0, 1]),
        fits.Column(name="E_MIN", format="E", array=[4, 11]),
        fits.Column(name="E_MAX", format="E", array=[11, 20]),
    ], name="EBOUNDS")
    gti = fits.BinTableHDU.from_columns([
        fits.Column(name="START", format="D", array=[start[0]]),
        fits.Column(name="STOP", format="D", array=[stop[-2]]),
    ], name="GTI")
    payload = BytesIO()
    fits.HDUList([primary, table, bounds, gti]).writeto(payload)
    payload.seek(0)
    return payload


@unittest.skipIf(fits is None, "Astropy is required for FITS tests")
class TestFermiPHA(unittest.TestCase):
    def test_preserves_support_and_masks_advisory_flags_and_outside_gti(self):
        obs = read_fermi_pha(_pha(), source="fixture")
        assert abs(int(obs.start_ns[0]) - 1665321419987530000) < 200
        assert obs.stop_ns[1] - obs.start_ns[1] == 1_000_000_000
        np.testing.assert_array_equal(obs.good, [False, True, False, True, False, False, False])
        np.testing.assert_array_equal(obs.counts[0], [2, 3])
        np.testing.assert_allclose(obs.energy_hi_kev, [11, 20])
        rate = obs.series([1])
        assert rate.network == "fermi-gbm"
        assert rate.source == "fixture"
        assert rate.time_ns[0] - obs.start_ns[0] == 500_000_000
        np.testing.assert_allclose(rate.values, [6, np.nan, 6, np.nan, np.nan, np.nan])
        with self.assertRaisesRegex(ValueError, "Unknown"):
            obs.series([2])

    def test_clock_overlap_is_flagged_without_losing_unaffected_rows(self):
        obs = read_fermi_pha(_pha(overlap=True), source="clock-overlap fixture")
        np.testing.assert_array_equal(obs.good, [False, True, False, False, False, False, False])
        self.assertTrue(np.all(np.diff(obs.series().time_ns) > 0))
