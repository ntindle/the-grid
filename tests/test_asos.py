from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import unittest

from grid.asos import read_page2, window_report
from grid.asos_replay import audit


def record(local, utc, fields, station="KDTO"):
    chars = list(" " * 112)
    for start, value in ((0, "03991"), (5, station), (13, local), (25, utc),
                         *zip((70, 78, 86), fields)):
        chars[start:start+len(value)] = value
    return "".join(chars)


class TestASOS(unittest.TestCase):
    def test_rollover_duplicates_and_missing_labels(self):
        # Local standard time Jan 15 18:00 becomes Jan 16 00:00 UTC.
        lines = [
            record("202201151800", "0000", ("30.001", "30.003", "      ")),
            record("202201151800", "0000", ("30.001", "30.004", "30.010")),
            record("202201151802", "0002", ("30.005", "30.046", "  M   ")),
            record("202201151803", "0003", ("99.999", " 27   ", "30.000")),
        ]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.dat"
            path.write_text("\n".join(lines) + "\n", encoding="ascii")
            rows = read_page2(path, station="KDTO", month="202201", utc_offset_hours=-6)
            report = window_report(rows, "2022-01-16T00:00:00Z", "2022-01-16T00:04:00Z")
            self.assertEqual(report["physical_rows"], 4)
            self.assertEqual(report["present_labels"], 3)
            self.assertEqual(report["duplicate_labels"], 1)
            first, absent, later, flagged = report["minutes"]
            self.assertEqual([r["line"] for r in first["source_rows"]], [1, 2])
            self.assertEqual(first["slots"]["PRS1"], {"status": "numeric", "milli_inhg": 30001})
            self.assertEqual(first["slots"]["PRS2"]["status"], "ambiguous_duplicate")
            self.assertEqual(first["slots"]["PRS3"]["status"], "ambiguous_duplicate")
            self.assertEqual(first["source_rows"][0]["pressure"]["PRS3"]["raw"], "      ")
            self.assertEqual(first["source_rows"][1]["pressure"]["PRS3"]["milli_inhg"], 30010)
            self.assertEqual(absent["slots"]["PRS1"]["status"], "absent_label")
            self.assertEqual(absent["source_rows"], [])
            self.assertEqual(later["same_site_agreement"][0]["difference_milli_inhg"], 41)
            self.assertFalse(later["same_site_agreement"][0]["within_operational_tolerance"])
            self.assertEqual(later["slots"]["PRS2"]["status"], "numeric")
            self.assertEqual(later["slots"]["PRS3"]["status"], "missing")
            self.assertEqual(flagged["slots"]["PRS1"], {"status": "outside_nominal_range", "milli_inhg": 99999})
            self.assertEqual(flagged["slots"]["PRS2"]["status"], "unparsed")

    def test_clock_and_station_validation(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.dat"
            for line in (
                record("202201151800", "0100", ("30.001", "30.003", "      ")),
                record("202201151800", "0000", ("30.001", "30.003", "      "), station="KJFK"),
                record("202202151800", "0000", ("30.001", "30.003", "      ")),
                "bad",
            ):
                with self.subTest(line=line[:29]):
                    path.write_text(line + "\n", encoding="ascii")
                    with self.assertRaises(ValueError):
                        read_page2(path, station="KDTO", month="202201", utc_offset_hours=-6)

    def test_manifest_replay_provenance_and_context_invariance(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "example.dat"
            path.write_text(record("202201010000", "0600", ("30.001", "30.003", "      ")) + "\n")
            raw = path.read_bytes()
            entry = {
                "filename": path.name, "url": "https://example.invalid/example.dat",
                "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                "month": "202201", "utc_offset_hours": -6,
                "windows": {"event": {"bounds_utc": ["2022-01-01T06:00:00Z", "2022-01-01T06:02:00Z"],
                                      "role": "coverage", "context": ["disturbed"]}},
            }
            manifest = {"stations": {"KDTO": entry}}
            report = audit(manifest, root)
            w = report["stations"]["KDTO"]["windows"]["event"]
            json.dumps(report, allow_nan=False)
            self.assertEqual(w.pop("context"), ["disturbed"])
            entry["windows"]["event"]["context"] = []
            other = audit(manifest, root)["stations"]["KDTO"]["windows"]["event"]
            self.assertEqual(other.pop("context"), [])
            self.assertEqual(w, other)
            path.write_bytes(raw.replace(b"30.001", b"30.002"))
            with self.assertRaisesRegex(ValueError, "checksum"):
                audit(manifest, root)
