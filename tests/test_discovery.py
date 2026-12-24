import json
import unittest

import numpy as np

from grid.discovery import discover
from grid.fusion import fit_background, score
from grid.observations import Series
from grid.search import search


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.background = np.array([[1, 3], [2, 1], [4, 5], [3, 2]], dtype=float)
        self.a = Series("a", "site-a", "arb", "synthetic-a",
                        np.array([0, 10, 20, 30, 40, 50, 70, 80]),
                        np.r_[self.background[:, 0], 20, 999, 20, 20],
                        np.array([True]*5 + [False, True, True]))
        self.b = Series("b", "site-b", "arb", "synthetic-b",
                        np.array([0, 10, 20, 30, 40, 50, 70]),
                        np.r_[self.background[:, 1], 20, 20, np.nan],
                        np.array([True]*6 + [False]))

    def scan(self, **kwargs):
        options = dict(training_start_ns=0, training_stop_ns=40,
                       start_ns=40, stop_ns=90, step_ns=10,
                       templates={"both": [1, 1], "only-a": [1, 0]})
        options.update(kwargs)
        return discover([self.a, self.b], **options)

    def test_inclusive_scan_and_marginal_covariance(self):
        result = self.scan()
        rows = result["rows"]
        self.assertEqual([r["time_ns"] for r in rows], [40, 50, 60, 70, 80])
        mean, scale, cov = fit_background(self.background)
        self.assertGreater(cov[0, 1], 0)
        self.assertAlmostEqual(rows[0]["templates"]["both"]["local_score"],
                               score([[20, 20]], (mean, scale, cov))[0])
        for i, col in [(1, 1), (3, 0), (4, 0)]:
            self.assertAlmostEqual(rows[i]["templates"]["both"]["local_score"],
                                   (20-mean[col])/scale[col]/np.sqrt(cov[col, col]))
            self.assertEqual(len(rows[i]["valid_network_labels"]), 1)
        self.assertEqual(rows[1]["observations"][0],
                         {"channel": "a", "status": "flagged", "source_row": 5, "raw_value": 999.0})
        self.assertEqual(rows[1]["templates"]["only-a"]["status"], "no_response_support")
        self.assertIsNone(rows[1]["templates"]["only-a"]["local_score"])
        self.assertEqual(rows[2]["templates"]["both"]["status"], "no_valid_observations")
        self.assertIsNone(rows[2]["templates"]["both"]["local_score"])
        self.assertEqual(rows[3]["observations"][1]["raw_value"], "nan")
        self.assertEqual(rows[2]["observations"][0]["status"], "missing")
        self.assertIsNone(rows[2]["observations"][0]["source_row"])
        self.assertEqual(rows[4]["templates"]["both"]["response_channels"], ["a"])
        self.assertIsNone(result["global_p"])
        self.assertEqual(result["status"], "uncalibrated_discovery")
        json.dumps(result, allow_nan=False)

    def test_environmental_labels_do_not_change_membership_or_score(self):
        plain = self.scan()
        tagged = self.scan(contexts={40: ["solar flare"], 50: ["weather"],
                                     60: ["outage"], 80: ["known event overlap"]})
        self.assertEqual(tagged["rows"][0]["context"], ["solar flare"])
        for row in tagged["rows"]:
            row["context"] = []
        self.assertEqual(plain, tagged)

    def test_reject_invalid_inputs_without_relaxing_legacy_path(self):
        for options, message in [
            ({"training_stop_ns": 50}, "Training must precede"),
            ({"training_stop_ns": 60, "start_ns": 60}, "fully observed"),
            ({"contexts": {41: ["solar"]}}, "context annotation"),
            ({"templates": {"bad": [1]}}, "response template"),
            ({"templates": {"bad": [0, 0]}}, "response template"),
        ]:
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, message):
                self.scan(**options)
        with self.assertRaisesRegex(ValueError, "finite"):
            search([[np.nan, 20]], fit_background(self.background),
                   [[1, 1]], [[[1, 2]]])

    def test_same_network_channels_not_multiple_network_labels(self):
        b = Series(self.b.channel, self.a.network, self.b.units, self.b.source,
                   self.b.time_ns, self.b.values, self.b.good)
        result = discover([self.a, b], training_start_ns=0, training_stop_ns=40,
                          start_ns=40, stop_ns=50, step_ns=10, templates={"both": [1, 1]})
        self.assertEqual(result["rows"][0]["valid_network_labels"], ["site-a"])
        self.assertEqual(result["rows"][0]["templates"]["both"]["response_network_labels"], ["site-a"])


if __name__ == "__main__":
    unittest.main()
