import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from grid.cook import read_cook_csv
from grid.replay import utc_ns


HEADER = """Instrument.Importer.Format,JohnCook Data File
Observatory.Name,John Cook Observatory
Observation.Channel.Count,3
Observation.Channel.Name.0,Channel 0
Observation.Channel.Name.1,Channel 1
Observation.Channel.Name.2,Channel 2
Observation.Axis.Label.X,Time UTC
"""
DATA = """2022-10-08,23:59:55,12,34,56
2022-10-09,00:00:00,20,40,60
2022-10-09,00:00:10,21,41,61
"""


class CookTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.raw = self.root / "fixture.csv"
        self.raw.write_text(HEADER + DATA)

    def test_native_values_and_midnight(self):
        channels = read_cook_csv(self.raw, source="synthetic fixture")
        self.assertEqual([s.channel for s in channels],
                         ["cook:channel-0", "cook:channel-1", "cook:channel-2"])
        self.assertEqual(len({s.network for s in channels}), 1)
        self.assertEqual(channels[2].values.tolist(), [56, 60, 61])
        self.assertEqual(channels[0].time_ns.tolist(),
                         [utc_ns(t) for t in ("2022-10-08T23:59:55Z",
                                               "2022-10-09T00:00:00Z",
                                               "2022-10-09T00:00:10Z")])

    def test_reject_invalid_grid_and_metadata(self):
        for before, after in (("00:00:10", "00:00:11"), ("00:00:10", "00:00:00"),
                              ("Time UTC", "Time Local"), ("21,41,61", "21,41,256")):
            with self.subTest(after=after):
                self.raw.write_text((HEADER + DATA).replace(before, after))
                with self.assertRaises(ValueError):
                    read_cook_csv(self.raw, source="synthetic fixture")

    def test_cli_keeps_gap_and_rejects_changed_bytes(self):
        payload = self.raw.read_bytes()
        manifest = self.root / "manifest.json"
        manifest.write_text(json.dumps({
            "window_utc": ["00:00:00", "00:00:15"],
            "products": [{"date": "2022-10-09", "role": "reserved_challenge",
                          "catalog_xray_events_utc": [], "filename": self.raw.name,
                          "url": "fixture", "bytes": len(payload),
                          "sha256": hashlib.sha256(payload).hexdigest()}],
        }))
        command = [sys.executable, "-m", "grid.cook_replay", str(manifest), str(self.root)]
        report = json.loads(subprocess.check_output(command))
        self.assertEqual(report["products"][0]["parsed_rows"], 2)
        self.assertEqual(report["products"][0]["missing_rows"], 1)
        self.raw.write_bytes(payload.replace(b",12,", b",13,"))
        result = subprocess.run(command, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"Unexpected checksum", result.stderr)
