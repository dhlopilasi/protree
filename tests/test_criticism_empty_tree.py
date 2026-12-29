"""A tree that ARF has just reset has no root, so predict_leaf_one gives None for every point in it
(insects_v2 crashed on this after ~11 h on Colab, 2026-12-29). The tree distance treats None == None as the same
leaf; the criticism functions must do the same instead of failing in np.unique."""
import unittest

import numpy as np

from protree.criticism import mean_kernel, mmd2, select_criticisms, witness


def with_none(leaves: np.ndarray) -> np.ndarray:
    out = leaves.astype(object)
    out[:, 1] = None  # tree 1 has just been reset
    return out


def with_sentinel(leaves: np.ndarray) -> np.ndarray:
    out = leaves.copy()
    out[:, 1] = -1  # every point in the same (empty) leaf, as the tree distance sees it
    return out


class EmptyTreeTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.data = rng.integers(10, 14, size=(30, 4))
        self.protos = self.data[:5]

    def test_kernel_means_treat_none_as_one_leaf(self):
        got = mean_kernel(with_none(self.data), with_none(self.protos))
        np.testing.assert_allclose(got, mean_kernel(with_sentinel(self.data), with_sentinel(self.protos)))

    def test_witness_and_mmd_accept_none(self):
        w = witness(with_none(self.data), with_none(self.data), with_none(self.protos))
        np.testing.assert_allclose(w, witness(with_sentinel(self.data), with_sentinel(self.data),
                                              with_sentinel(self.protos)))
        self.assertAlmostEqual(mmd2(with_none(self.data), with_none(self.protos)),
                               mmd2(with_sentinel(self.data), with_sentinel(self.protos)))

    def test_selection_accepts_none(self):
        w = witness(with_sentinel(self.data), with_sentinel(self.data), with_sentinel(self.protos))
        self.assertEqual(select_criticisms(with_none(self.data), w, 3),
                         select_criticisms(with_sentinel(self.data), w, 3))


if __name__ == "__main__":
    unittest.main()
