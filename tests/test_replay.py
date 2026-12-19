import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile

import numpy as np

from grid.observations import Series
from grid.replay import format_utc, summarize, unpack_member, utc_ns


class ReplayTests(unittest.TestCase):
    def test_replay_summary_is_half_open_masked_and_explicitly_shifted(self):
        t = utc_ns("2022-10-09T13:00:00Z")
        step = 10**9
        s = Series("test", "fixture", "counts", "synthetic",
                   t + np.arange(4) * step, [999., 2., 3., 900.],
                   [False, True, True, True])
        report = summarize(s, ["2022-10-09T13:00:02Z", "2022-10-09T13:00:05Z"],
                           correction_ns=2 * step)
        self.assertEqual(report["rows"], 3)
        self.assertEqual(report["good_rows"], 2)
        self.assertEqual(report["maximum"], 3)
        self.assertEqual(report["maximum_utc"], format_utc(t + 4 * step))
        self.assertNotIn("p", report)

    def test_unpacks_only_pin_and_rejects_changed_archive_bytes(self):
        with TemporaryDirectory() as tmp:
            archive = Path(tmp) / "fixture.zip"
            dest = Path(tmp) / "a.mat"
            payload = b"abcdef"
            entry = {"zip_member": "nested/a.mat", "bytes": len(payload),
                     "sha256": hashlib.sha256(payload).hexdigest()}
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("nested/a.mat", payload)
                z.writestr("../should-not-write", b"nothing")
            self.assertEqual(unpack_member(archive, dest, entry).read_bytes(), payload)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["a.mat", "fixture.zip"])
            with self.assertRaisesRegex(ValueError, "does not match manifest"):
                unpack_member(archive, dest, dict(entry, sha256="corrupted"))
