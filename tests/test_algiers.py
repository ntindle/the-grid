from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from grid.algiers import read_algiers

try:
    from scipy.io import savemat
except ImportError:
    savemat = None


@unittest.skipIf(savemat is None, "requires archive extra")
class AlgiersTests(unittest.TestCase):
    def fixture(self, path, mode, rate, values):
        fields = dict(
            start_year=2022, start_month=10, start_day=9, start_hour=11, start_minute=56,
            start_second=31, station_name=np.frombuffer(b"Algeria", dtype=np.uint8),
            call_sign=np.frombuffer(b"DHO", dtype=np.uint8), is_broadband=0, is_amp=mode,
            adc_channel_number=0, Fs=rate, Fc=23400, gps_quality=255,
            cal_factor=1., latitude=36.75, longitude=3.05, data=values,
        )
        savemat(path, fields, format="4")

    def test_native_time_cadences_and_numeric_masks(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fiction.mat"
            start = np.datetime64("2022-10-09T11:56:31", "ns").astype(np.int64)
            for mode, rate, data, expected_units in (
                (1, 1, [1, np.nan, -1], "receiver_units"),
                (0, 50, [179, 180, 181], "deg"),
            ):
                self.fixture(path, mode, rate, data)
                r = read_algiers(path, source="synthetic")
                np.testing.assert_array_equal(r.series.time_ns, start + np.arange(3) * (10**9 // rate))
                np.testing.assert_array_equal(r.series.good, [True, mode == 0, False])
                self.assertEqual(r.series.units, expected_units)
                self.assertEqual(r.gps_quality_raw, 255)
                self.assertEqual(r.frequency_hz, 23400)
                self.assertTrue(r.series.channel.startswith("AL/DHO/"))
            self.fixture(path, 1, 3, [0])
            with self.assertRaisesRegex(ValueError, "Unsupported Algiers"):
                read_algiers(path)
