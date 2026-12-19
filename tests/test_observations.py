import unittest

import numpy as np

from grid.observations import Series, align_exact


class AlignmentTests(unittest.TestCase):
    def stream(self, name, times, values, valid):
        return Series(name, "fixture", "arb", "synthetic", np.array(times),
                      np.array(values), np.array(valid))

    def test_exact_alignment_preserves_gaps_and_quality(self):
        a = self.stream("a", [-10, 0, 10, 30, 40], [1, 2, 99, 4, 5],
                        [True, True, False, True, True])
        b = self.stream("b", [10, 20, 30], [6, 7, 8], [True] * 3)
        merged = align_exact([a, b], 0, 40, 10)
        np.testing.assert_array_equal(merged.time_ns, [0, 10, 20, 30])
        np.testing.assert_array_equal(merged.valid, [[1, 0], [0, 1], [0, 1], [1, 1]])
        np.testing.assert_allclose(merged.values, [[2, np.nan], [np.nan, 6],
                                                  [np.nan, 7], [4, 8]])
        self.assertEqual(merged.channels, ("a", "b"))

    def test_bad_time_axes_rejected(self):
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            self.stream("a", [3, 3], [1, 2], [True, True])
        a = self.stream("a", [3], [1], [True])
        with self.assertRaisesRegex(ValueError, "Off-grid"):
            align_exact([a], 0, 20, 10)
        with self.assertRaisesRegex(ValueError, "integer number"):
            align_exact([a], 0, 21, 10)

    def test_defined_quality_required(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            self.stream("a", [3], [np.nan], [True])
        with self.assertRaisesRegex(ValueError, "Boolean"):
            self.stream("a", [3], [1], [1])
