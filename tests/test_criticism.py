"""MMD-critic with the tree kernel (k = share of trees in which two points reach the same leaf).
Synthetic leaf arrays only: no ARF is run."""
import unittest

import numpy as np

from protree.criticism import mean_kernel, mmd2, select_criticisms, witness


def brute_kernel(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return (a[:, None, :] == b[None, :, :]).mean(axis=2)


class CriticismTests(unittest.TestCase):
    rng = np.random.default_rng(0)
    data = rng.integers(0, 4, size=(30, 5))
    protos = data[[0, 7, 12]]

    def test_mean_kernel_matches_brute_force(self):
        np.testing.assert_allclose(mean_kernel(self.data, self.protos), brute_kernel(self.data, self.protos).mean(1))
        np.testing.assert_allclose(mean_kernel(self.data, self.data), brute_kernel(self.data, self.data).mean(1))

    def test_mean_kernel_to_empty_reference_is_zero(self):
        np.testing.assert_array_equal(mean_kernel(self.data, self.data[:0]), np.zeros(30))

    def test_witness(self):
        k = brute_kernel
        expected = k(self.data, self.data).mean(1) - k(self.data, self.protos).mean(1)
        np.testing.assert_allclose(witness(self.data, self.data, self.protos), expected)

    def test_mmd2_matches_brute_force_and_vanishes_for_same_sample(self):
        k = brute_kernel
        expected = (k(self.data, self.data).mean() - 2 * k(self.data, self.protos).mean()
                    + k(self.protos, self.protos).mean())
        self.assertAlmostEqual(mmd2(self.data, self.protos), expected)
        self.assertAlmostEqual(mmd2(self.data, self.data), 0.0)

    def test_criticisms_maximise_absolute_witness(self):
        # Leaf patterns A (20 points), B (2), C (8); one prototype in A and one in B.
        # Witness: A 20/30 - 1/2 > 0, B 2/30 - 1/2 < 0 (over-represented), C 8/30 - 0 > 0 (missed).
        a, b, c = np.zeros((20, 4), int), np.ones((2, 4), int), np.full((8, 4), 2)
        data = np.vstack([a, b, c])
        w = witness(data, data, np.vstack([a[:1], b[:1]]))
        np.testing.assert_allclose(w[[0, 20, 22]], [20 / 30 - 0.5, 2 / 30 - 0.5, 8 / 30])
        chosen = select_criticisms(data, w, 2)
        self.assertIn(chosen[0], (20, 21))  # largest |witness|
        self.assertGreaterEqual(chosen[1], 22)  # next: C, not the other B point (log det)

    def test_log_det_regulariser_avoids_duplicates(self):
        # Points 0-2 identical (highest witness), point 3 distinct (a bit lower): the second pick must be 3.
        leaves = np.array([[1, 1, 1], [1, 1, 1], [1, 1, 1], [2, 2, 2], [3, 3, 3]])
        w = np.array([0.9, 0.9, 0.9, 0.8, 0.1])
        self.assertEqual(select_criticisms(leaves, w, 2), [0, 3])
        self.assertEqual(select_criticisms(leaves, w, 2, regularise=False), [0, 1])

    def test_select_at_most_available(self):
        self.assertEqual(len(select_criticisms(self.data[:2], np.ones(2), 5)), 2)
        self.assertEqual(select_criticisms(self.data[:0], np.ones(0), 3), [])


if __name__ == "__main__":
    unittest.main()
