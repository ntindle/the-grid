import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np


class CLITests(unittest.TestCase):
    def run_search(self, times):
        rng = np.random.default_rng(44)
        data = rng.normal(size=(120, 3))
        data[-3] += 12
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "grid.csv"
            with path.open("w") as f:
                f.write("timestamp,a,b,c\n")
                for t, row in zip(times, data, strict=True):
                    f.write(",".join([str(t), *map(str, row)]) + "\n")
            return subprocess.run(
                [sys.executable, "-m", "grid.cli", str(path), "--training", "60", "--window", "10"],
                capture_output=True, text=True, check=False,
            )

    def test_utc_timestamp_with_ns_accuracy(self):
        times = [f"2022-10-09T13:17:00.{n:09}Z" for n in range(120)]
        run = self.run_search(times)
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["timestamp"], times[-3])
        self.assertEqual(result["cadence_ns"], 1)
        self.assertEqual(result["null_trials"], 5)

    def test_rejects_duplicate_shuffled_and_gapped_rows(self):
        for discrepancy, replacement in [(0, 4), (1, 2), (2, 6)]:
            with self.subTest(discrepancy=discrepancy):
                times = list(range(120))
                if discrepancy == 2:
                    times[5:] = list(range(replacement, 121))
                else:
                    times[5] = replacement
                run = self.run_search(times)
                self.assertNotEqual(run.returncode, 0)
                self.assertIn("Timestamps must", run.stderr)
