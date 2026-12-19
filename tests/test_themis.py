from datetime import datetime, timezone
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from grid.themis import read_themis_sst
from grid.themis_replay import replay

try:
    from cdflib import cdfwrite
except ImportError:
    cdfwrite = None


@unittest.skipIf(cdfwrite is None, "requires archives extra")
class ThemisTests(unittest.TestCase):
    t0 = int(datetime(2022, 10, 9, 13, 20, 30, tzinfo=timezone.utc).timestamp())

    def fixture(self, path, *, convention="Unleaped seconds"):
        c = cdfwrite.CDF(path)
        with c:
            c.write_globalattrs({"Logical_source": {0: "thb_l2_sst"}})
            base = "thb_psif"

            def var(name, values, typ, attrs):
                data = np.asarray(values)
                c.write_var({
                    "Variable": base + name, "Data_Type": typ, "Num_Elements": 1,
                    "Rec_Vary": True, "Dim_Sizes": list(data.shape[1:]),
                }, attrs, data)

            var("_time", self.t0 + np.array([0, 4, 9, 9, 20]), c.CDF_DOUBLE, {
                "UNITS": "sec", "CATDESC": "UTC seconds since 01-Jan-1970",
                "VAR_NOTES": convention,
            })
            var("_delta_time", [3.] * 5, c.CDF_DOUBLE, {"UNITS": "sec"})
            var("_data_quality", [0, 1, 0, 0, 0], c.CDF_INT4, {"UNITS": "0=good"})
            var("_en_eflux", [[4, 2], [100, 2], [200, 2], [300, 2], [9, -99]], c.CDF_DOUBLE, {
                "UNITS": "eV/(cm^2-s-sr-eV) (All Qs)",
                "VALIDMIN": 0., "VALIDMAX": 1.e10, "FILLVAL": -99.,
            })
            var("_en_eflux_yaxis", [[48000., 60000.]] * 5, c.CDF_DOUBLE, {"UNITS": "eV"})

    def test_time_support_and_quality_flags_survive_native_decode(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.cdf"
            self.fixture(path)
            x = read_themis_sst(path, probe="thb", source="synthetic")
            ns = self.t0 * 10**9
            self.assertEqual(x.start_ns[0], ns - 1_500_000_000)
            self.assertEqual(x.stop_ns[0], ns + 1_500_000_000)
            np.testing.assert_array_equal(x.quality, [0, 1, 0, 0, 0])
            np.testing.assert_array_equal(x.good[:, 0], [1, 0, 0, 0, 1])
            self.assertFalse(x.good[-1, 1])
            s = x.series(0)
            np.testing.assert_array_equal(s.time_ns, ns + np.array([0, 4, 9, 20]) * 10**9)
            np.testing.assert_allclose(s.values, [4, np.nan, np.nan, 9])
            with self.assertRaisesRegex(ValueError, "requested L2"):
                read_themis_sst(path, probe="thc", source="synthetic")

    def test_refuses_an_unverified_clock_convention(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.cdf"
            self.fixture(path, convention="unspecified")
            with self.assertRaisesRegex(ValueError, "time standard"):
                read_themis_sst(path, probe="thb", source="synthetic")

    def test_replay_reports_only_unmasked_maximum_and_keeps_empty_windows(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.cdf"
            self.fixture(path)
            data = path.read_bytes()
            manifest = {
                "status": "synthetic test", "reference_utc": "2022-10-09T13:16:59.990Z",
                "windows_utc": {"main": ["13:20:30", "13:21:00"], "empty": ["14:00:00", "14:01:00"]},
                "products": [{"filename": path.name, "bytes": len(data),
                              "sha256": hashlib.sha256(data).hexdigest(), "url": "synthetic",
                              "probe": "thb", "date": "2022-10-09", "role": "event",
                              "species": "ion", "channel_index": 0, "expected_energy_ev": 48000}],
            }
            windows = replay(manifest, Path(tmp))["results"][0]["windows"]
            self.assertEqual(windows["main"]["maximum"], 9.)
            self.assertEqual(windows["main"]["raw_quality_counts"], {"0": 4, "1": 1})
            self.assertEqual(windows["main"]["good_rows"], 2)
            self.assertEqual(windows["empty"]["good_rows"], 0)
            self.assertNotIn("maximum", windows["empty"])
