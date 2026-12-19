"""Synthetic STIX quicklook FITS tests; no flight files are bundled."""
from io import BytesIO
import unittest

import numpy as np
try:
    from astropy.io import fits
except ImportError:
    fits = None

from grid.stix import geocentric_offset_ns, read_stix_ql


def make_stix_fits(overlap=False):
    primary = fits.PrimaryHDU()
    for k, v in {
        "INSTRUME": "STIX", "LEVEL": "L1", "STYPE": 21, "SSTYPE": 6,
        "DATE-OBS": "2022-10-09T00:00:00.277", "TIMESYS": "UTC", "VERSION": "02",
        "EAR_TDEL": 347.5838699302407,
    }.items():
        primary.header[k] = v
    data = fits.BinTableHDU.from_columns([
        fits.Column(name="time", format="J", unit="cs", array=[200, 590 if overlap else 600, 1400]),
        fits.Column(name="timedel", format="J", unit="cs", array=[400] * 3),
        fits.Column(name="counts", format="2D", unit="count", array=[[2, 6], [50, 60], [8, 0]]),
        fits.Column(name="counts_comp_err", format="2E", unit="count", array=[[1, 2]] * 3),
        fits.Column(name="rcr", format="B", array=[0, 1, 0]),
        fits.Column(name="control_index", format="B", array=[0, 1, 0]),
    ], name="DATA")
    energy = fits.BinTableHDU.from_columns([
        fits.Column(name="channel", format="B", array=[0, 1]),
        fits.Column(name="e_low", format="E", unit="keV", array=[4, 10]),
        fits.Column(name="e_high", format="E", unit="keV", array=[10, 15]),
    ], name="ENERGIES")
    control = fits.BinTableHDU.from_columns([
        fits.Column(name="index", format="B", array=[0, 1]),
    ], name="CONTROL")
    payload = BytesIO()
    fits.HDUList([primary, data, energy, control]).writeto(payload)
    payload.seek(0)
    return payload


class TestGeocentricOffset(unittest.TestCase):
    def test_projection_has_correct_sign_and_not_radial_distance(self):
        self.assertEqual(geocentric_offset_ns([299792.458, 42.0, 100], 0, 0), 1_000_000_000)
        self.assertEqual(geocentric_offset_ns([299792.458, 42.0, 100], 180, 0), -1_000_000_000)
        self.assertEqual(geocentric_offset_ns([299792.458, 0.0, 100], 90, 0), 0)


@unittest.skipIf(fits is None, "Astropy is required for FITS tests")
class TestStixQL(unittest.TestCase):
    def test_raw_utcs_bin_support_gap_and_rate_control(self):
        obs = read_stix_ql(make_stix_fits(), source="fixture")
        self.assertEqual(obs.version, "02")
        # No implicit use of EAR_TDEL.
        self.assertEqual(int(obs.center_ns[0]), 1665273602277000000)
        self.assertEqual(int(obs.start_ns[0]), 1665273600277000000)
        np.testing.assert_array_equal(obs.stop_ns - obs.start_ns, [4_000_000_000] * 3)
        self.assertEqual(int(obs.start_ns[2] - obs.stop_ns[1]), 4_000_000_000)
        s = obs.series([1])
        self.assertEqual(s.network, "solo-stix")
        self.assertEqual(s.source, "fixture")
        np.testing.assert_array_equal(s.good, [True, False, True])
        np.testing.assert_allclose(s.values, [1.5, np.nan, 0])
        np.testing.assert_allclose(obs.compression_error[0], [1, 2])
        with self.assertRaisesRegex(ValueError, "Unknown"):
            obs.series([3])

    def test_packet_overlap_is_flagged_but_original_support_is_preserved(self):
        obs = read_stix_ql(make_stix_fits(overlap=True), source="overlap fixture")
        self.assertEqual(int(obs.stop_ns[0] - obs.start_ns[1]), 100_000_000)
        np.testing.assert_array_equal(obs.series().good, [False, False, True])
