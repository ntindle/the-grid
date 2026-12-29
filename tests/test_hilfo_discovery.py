from datetime import datetime, timedelta, timezone
import unittest
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from grid.hilfo_discovery import native_window, fit, score_rows, summarize, replay


class NativeDiscoveryTests(unittest.TestCase):
    def test_phase_duplicates_and_gap_preserve_native_rows(self):
        lo = datetime(2022, 10, 8, 12, 30, tzinfo=timezone.utc)
        rows = [(lo + timedelta(seconds=4+5*i), (float(i), float(i*i))) for i in range(28)]
        rows.insert(11, (rows[10][0], (rows[10][1][0], -99.)))
        rows.pop(21)  # missing i=20, not an inferred observation
        out = native_window(("A", "B"), rows, ["B", "A"], lo, lo+timedelta(seconds=144))
        self.assertEqual(len(out), 27)
        self.assertTrue(all(datetime.fromisoformat(r["utc"]).second % 5 == 4 for r in out))
        self.assertEqual(out[10]["resolved"], [None, 10.])
        self.assertEqual(len(out[10]["records"]), 2)
        self.assertEqual(out[10]["contrast_status"], ["conflicting_duplicate", "valid"])
        self.assertEqual(out[10]["contrast"][1], 6.)
        self.assertEqual(out[19]["contrast_status"], ["missing_exact_support"]*2)
        self.assertIn(5, out[19]["missing_support_offsets_s"])
        self.assertEqual(out[0]["contrast_status"], ["window_boundary"]*2)

    def test_context_invariance_and_degenerate_scale(self):
        rows = [{"utc": "2022-10-08T12:30:04+00:00", "contrast": [float(i), 1.]}
                for i in range(100)]
        models = fit(rows, ["A", "B"])
        self.assertTrue(models[0]["usable"])
        self.assertFalse(models[1]["usable"])
        score_rows(rows, models, {"overlap": []})
        plain = [r["z"][:] for r in rows]
        summaries = summarize(rows, ["A", "B"])
        score_rows(rows, models, {"overlap": [{"type": "XRA", "start": "1230",
                   "end": "1231", "event": "12"}]})
        self.assertEqual(plain, [r["z"] for r in rows])
        self.assertEqual(summaries, summarize(rows, ["A", "B"]))
        self.assertTrue(all(r["xray_catalog_overlap"] == ["12"] for r in rows))
        self.assertEqual(summaries[1]["scored"], 0)

    def test_pinned_end_to_end(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            products, context = [], []
            def artifact(name, payload):
                (directory / name).write_bytes(payload)
                return {"filename": name, "bytes": len(payload),
                        "sha256": hashlib.sha256(payload).hexdigest()}
            for day in ("2022-10-08", "2022-10-09"):
                lo = datetime.fromisoformat(day+"T12:30:04+00:00")
                lines = ["YYYY-MM-DD hh:mm:ss,B,A"]
                for i in range(100):
                    stamp = lo + timedelta(seconds=5*i)
                    lines.append(f"{stamp:%Y-%m-%d %H:%M:%S},{i*i},{i*i*i}")
                products.append({"date": day, "role": "comparison",
                                 **artifact(day+".csv", ("\n".join(lines)+"\n").encode())})
                catalog = f":Date: {day.replace('-', ' ')}\n"
                context.append({"date": day, "swpc": artifact(day+".txt", catalog.encode())})
            window = ["12:30:00", "14:30:00"]
            m = {"channel_labels": ["A", "B"], "products": products,
                 "windows_utc": {"same_hour": window}}
            c = {"days": context, "window_utc": window}
            out = replay(m, c, directory)
            self.assertIsNone(out["global_p"])
            self.assertEqual(len(out["days"][1]["rows"]), 100)
            self.assertEqual(out["days"][1]["rows"][10]["resolved"], [1000., 100.])
            self.assertTrue(out["days"][0]["training_overlap"])
            self.assertFalse(out["days"][1]["training_overlap"])
            self.assertTrue(all(model["usable"] for model in out["background"]))
            (directory / products[1]["filename"]).write_text("not the pinned file")
            with self.assertRaisesRegex(ValueError, "checksum|size"):
                replay(m, c, directory)
