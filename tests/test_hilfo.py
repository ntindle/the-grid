import hashlib
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from grid.hilfo import read_hilfo_csv
from grid.hilfo_replay import audit, audit_window


class HilfoTests(unittest.TestCase):
    def read(self, payload):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv"
            path.write_text(payload, encoding="ascii")
            return read_hilfo_csv(path)

    def test_reordered_header_and_native_timing(self):
        labels, rows = self.read(
            "YYYY-MM-DD hh:mm:ss,DHO 23.4,ICV 20.27\n"
            "2022-10-08 23:59:56,-1,-2\n"
            "YYYY-MM-DD hh:mm:ss,ICV 20.27,DHO 23.4\n"
            "2022-10-09 00:00:00,-3,-4\n"
            "2022-10-09 00:00:00,-3,-5\n"
            "2022-10-09 00:00:10,-6,-7\n"
        )
        self.assertEqual(labels, ("DHO 23.4", "ICV 20.27"))
        self.assertEqual(rows[1][1], (-4, -3))
        self.assertEqual(rows[2][1], (-5, -3))
        lo = rows[1][0]
        self.assertEqual(lo.isoformat(), "2022-10-09T00:00:00+00:00")
        self.assertEqual(audit_window(rows, lo, lo + timedelta(seconds=11)), {
            "physical_rows": 3, "unique_labels": 2, "repeated_rows": 1,
            "conflicting_labels": 1, "step_histogram_seconds": {10: 1},
        })

    def test_reject_bad_records(self):
        for row in ("YYYY-MM-DD hh:mm:ss,B\n", "2022-10-09 00:00:00,nan\n",
                    "2022-10-08 00:00:00,-1\n"):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "HILFO row 3"):
                self.read("YYYY-MM-DD hh:mm:ss,A\n2022-10-09 00:00:00,-1\n" + row)

    def test_audit_verifies_bytes_and_accepts_per_file_column_order(self):
        payload = b"YYYY-MM-DD hh:mm:ss,B,A\n2022-10-09 00:00:00,-1,-2\n"
        entry = {
            "filename": "input.csv", "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "date": "2022-10-09", "role": "event",
        }
        manifest = {"products": [entry], "channel_labels": ["A", "B"],
                    "windows_utc": {"same_hour": ["00:00:00", "00:01:00"]}}
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            path = directory / entry["filename"]
            path.write_bytes(payload)
            output = audit(manifest, directory)
            self.assertEqual(output["products"][0]["windows"]["same_hour"]["unique_labels"], 1)
            path.write_bytes(payload.replace(b"-1", b"-9"))
            with self.assertRaisesRegex(ValueError, "checksum"):
                audit(manifest, directory)
