import unittest

import numpy as np

from grid.direction import C_M_S, plane_wave_lags, search_directions


class DirectionTests(unittest.TestCase):
    def test_source_sign_and_unresolved_patterns(self):
        p = [[0, 0, 0], [2 * C_M_S, 0, 0]]
        n = [[1, 0, 0], [-1, 0, 0], [0, 0, 1]]
        np.testing.assert_array_equal(plane_wave_lags(p, n, 1), [[0, -2], [0, 2], [0, 0]])
        np.testing.assert_array_equal(plane_wave_lags(p, n, 10), np.zeros((3, 2)))

    def test_direction_recovery_calibrates_full_search_and_retains_aliases(self):
        rng = np.random.default_rng(24)
        training = rng.normal(size=(800, 3))
        observed = rng.normal(size=(60, 3))
        observed[[30, 32, 28], np.arange(3)] += 10
        bank = np.array([[0, 2, -2], [0, 0, 0], [0, -2, 2], [0, 2, -2]])
        null = list(rng.normal(size=(15, 60, 3)))
        # An exact target replica among the nulls must count as an exceedance.
        result = search_directions(observed, training, null + [observed], bank)
        self.assertEqual(result.sample, 30)
        self.assertEqual(result.direction_indices, (0, 3))
        self.assertEqual(result.distinct_delay_patterns, 3)
        self.assertEqual(result.global_p, 2/17)
        self.assertEqual(result.null_trials, 16)

    def test_missing_or_incompatible_windows_are_rejected(self):
        rng = np.random.default_rng(22)
        train = rng.normal(size=(40, 2))
        obs = rng.normal(size=(10, 2))
        with self.assertRaisesRegex(ValueError, "common time"):
            search_directions(obs, train, [obs], [[0, 12]])
        with self.assertRaisesRegex(ValueError, "complete target"):
            search_directions(obs, train, [obs[:-1]], [[0, 0]])
