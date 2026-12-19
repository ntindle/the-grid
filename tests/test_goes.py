from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from grid.goes import read_goes_xrs
from grid.ingestion import goes_xrs_url

try:
    from netCDF4 import Dataset
except ImportError:
    Dataset = None


class GoesTests(unittest.TestCase):
    def test_verified_archive_path(self):
        self.assertEqual(
            goes_xrs_url(date(2022, 10, 9)),
            "https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/"
            "goes/goes16/l2/data/xrsf-l2-avg1m_science/2022/10/"
            "sci_xrsf-l2-avg1m_g16_d20221009_v2-2-2.nc",
        )

    @unittest.skipIf(Dataset is None, "requires archive extra")
    def test_netcdf_masks_fill_interpolation_and_eclipse(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.nc"
            with Dataset(path, "w") as f:
                f.createDimension("time", 5)
                t = f.createVariable("time", "f8", ("time",))
                t.units = "seconds since 2000-01-01 12:00:00 UTC"
                t[:] = np.arange(5) * 60
                for band in ("xrsa", "xrsb"):
                    flux = f.createVariable(f"{band}_flux", "f4", ("time",), fill_value=-9999.)
                    flux.units = "W/m2"
                    flux[:] = [1.e-6, 2.e-6, 3.e-6, -9999., 4.e-6]
                    flag = f.createVariable(f"{band}_flag", "u1", ("time",), fill_value=255)
                    flag[:] = [0, 4, 1, 0, 255]
            a, b = read_goes_xrs(path, satellite=16, source="synthetic")
            self.assertEqual(a.network, b.network)
            expected = int(datetime(2000, 1, 1, 12, tzinfo=timezone.utc).timestamp())
            self.assertEqual(a.time_ns[0], expected * 10**9)
            np.testing.assert_array_equal(np.diff(a.time_ns), np.full(4, 60 * 10**9))
            np.testing.assert_array_equal(a.good, [True, False, False, False, False])
            self.assertTrue(np.isnan(a.values[1:]).all())
