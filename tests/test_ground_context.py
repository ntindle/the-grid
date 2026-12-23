"""Regression tests for context support and missing/qualified values."""
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from grid.ground_context import (goes_context, overlapping_bins, read_dst,
                                 read_kp, swpc_context)

try:
    from netCDF4 import Dataset
except ImportError:
    Dataset = None


class GroundContextTests(unittest.TestCase):
    def test_fixed_width_kp_and_native_support(self):
        line = ("2210 9258020" + "".join(f"{x:2d}" for x in [0, 3, 7, 30, 37, 99, 0, 0])
                + "000" + "  0"*8 + " 23")
        day = date(2022, 10, 9)
        codes, ap = read_kp("# header\n"+line, 2022)[day]
        self.assertEqual(codes, (0, 3, 7, 30, 37, None, 0, 0))
        self.assertEqual(ap, 23)
        self.assertEqual(overlapping_bins(codes, 180, 750, 870),
                         [{"start_minute_utc": 720, "stop_minute_utc": 900, "value": 37}])
        self.assertIsNone(overlapping_bins(codes, 180, 900, 901)[0]["value"])
        with self.assertRaises(ValueError):
            read_kp(line+"\n"+line, 2022)

    def test_dst_hourly_support_and_missing(self):
        header = "Hourly Equatorial Dst Values (PROVISIONAL)\nOCTOBER   2022\nDAY\n"
        vals = [0]*12 + [-29, -32, -33, 9999] + [0]*8
        text = header + " 9  " + " ".join(map(str, vals)) + "\n</pre>"
        values = read_dst(text, 2022, 10)[date(2022, 10, 9)]
        self.assertEqual([r["value"] for r in overlapping_bins(values, 60, 750, 870)],
                         [-29, -32, -33])
        self.assertIsNone(values[15])
        with self.assertRaises(ValueError):
            read_dst(text.replace("9999", ""), 2022, 10)
        with self.assertRaises(ValueError):
            read_dst(text, 2022, 11)

    def test_swpc_overlap_boundary_and_unknown_time(self):
        text = """:Date: 2022 10 09
1234 +     1312   1313      1317  SVI  3   FLA  N28E16    SF
1235 +     1430   1440      1456  G16  5   XRA  1-8A      C3.9
1236       1305   ////      1305  SVI  C   RSP  029-083   III/1
1237      B1500   ////      1510  SVI  C   RSP  029-083   III/1
1238       ////   ////      1310  SVI  C   RSP  029-083   III/1
"""
        got = swpc_context(text, date(2022, 10, 9), 750, 870)
        self.assertEqual([r["type"] for r in got["overlap"]], ["FLA", "RSP"])
        self.assertEqual(got["boundary"][0]["event"], "1235")
        self.assertEqual(got["qualified_times"][0]["start"], "B1500")
        self.assertEqual(got["uncertain"][0]["event"], "1238")

    @unittest.skipIf(Dataset is None, "requires archive extra")
    def test_goes_distinguishes_quality_from_excluded_inputs(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.nc"
            day = date(2022, 10, 9)
            epoch = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
            offset = (datetime(2022, 10, 9, tzinfo=timezone.utc)-epoch).total_seconds()
            with Dataset(path, "w") as f:
                f.createDimension("time", 1440)
                t = f.createVariable("time", "f8", ("time",))
                t.units = "seconds since 2000-01-01 12:00:00 UTC"
                t[:] = offset + np.arange(1440)*60
                for band in ("xrsa", "xrsb"):
                    x = f.createVariable(f"{band}_flux", "f4", ("time",))
                    x.units = "W/m2"
                    x[:] = 1.e-6
                    flag = f.createVariable(f"{band}_flag", "u1", ("time",))
                    flag[:] = 0
                    flag[751] = 4
                n = f.createVariable("xrsb_num", "u1", ("time",))
                n[:] = 60
                n[750] = 59
                excl = f.createVariable("xrsb_flag_excluded", "u2", ("time",))
                excl[:] = 0
                excl[750] = 2
                ec = f.createVariable("electron_correction_flag", "u2", ("time",))
                ec[:] = 40
            got = goes_context(path, day, 750, 752)
            self.assertEqual(got["good_flux_rows"], 1)
            self.assertEqual(got["metadata_histograms"]["xrsb_num"], {"59": 1, "60": 1})
            self.assertEqual(got["metadata_histograms"]["xrsb_flag_excluded"], {"0": 1, "2": 1})
            self.assertEqual(got["metadata_histograms"]["electron_correction_flag"], {"40": 2})
            with self.assertRaises(ValueError):
                goes_context(path, date(2022, 10, 10), 750, 752)
