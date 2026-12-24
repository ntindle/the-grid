import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_cook import HEADER
from grid.replay import utc_ns


class CookDiscoveryTest(unittest.TestCase):
    def test_cli_inclusive_context_and_source_ranges(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            entries = []
            for day in ("2022-10-08", "2022-10-09"):
                # One pre-window record and one missing target label per channel.
                rows = (f"{day},11:59:55,1,2,3\n"
                        f"{day},12:00:00,10,20,30\n"
                        + (f"{day},12:00:05,12,22,32\n" if day.endswith("08") else "")
                        + f"{day},12:00:10,14,24,34\n")
                raw = (HEADER + rows).encode()
                name = day + ".csv"
                (root / name).write_bytes(raw)
                entries.append({"date": day, "filename": name, "url": "fixture:" + name,
                                "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                                "catalog_xray_events_utc": ([{"class": "C3.9", "start": "12:00",
                                                             "end": "12:01"}]
                                                           if day.endswith("09") else [])})
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({
                "catalog": "fixture", "window_utc": ["12:00:00", "12:00:15"],
                "products": entries, "inclusive_discovery": {
                    "training_date": entries[0]["date"], "target_date": entries[1]["date"]},
            }))
            command = [sys.executable, "-m", "grid.cook_discovery", str(manifest), str(root)]
            report = json.loads(subprocess.check_output(command))
            self.assertEqual(len(report["channels"]), 3)
            for channel in report["channels"]:
                self.assertTrue(channel["context_invariant"])
                self.assertEqual(channel["source_record_ranges"][0]["file_records"], [1, 4])
                self.assertEqual(channel["source_record_ranges"][1]["file_records"], [1, 3])
                self.assertEqual(channel["source_record_ranges"][1]["joined_rows"], [3, 5])
                scan = channel["scan"]
                self.assertIsNone(scan["global_p"])
                self.assertEqual(len(scan["channels"]), 1)
                rows = scan["rows"]
                self.assertEqual(len(rows), 3)
                self.assertEqual(rows[1]["time_ns"], utc_ns("2022-10-09T12:00:05Z"))
                self.assertEqual(rows[1]["observations"][0]["status"], "missing")
                self.assertIsNone(rows[1]["templates"]["positive"]["local_score"])
                self.assertEqual(rows[2]["observations"][0]["source_row"], 4)
                self.assertEqual(rows[2]["context"], ["SWPC C3.9 catalog overlap"])
            (root / entries[1]["filename"]).write_bytes(raw.replace(b",14,", b",15,"))
            result = subprocess.run(command, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"Unexpected checksum", result.stderr)
