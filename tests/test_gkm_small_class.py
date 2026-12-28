"""G_KM on a class with fewer points than n_prototypes (INSECTS imbalanced: ~5 points of a class per chunk)."""
import sys
import unittest
from pathlib import Path

import numpy as np
from river import forest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from protree.explainers.tree_distance import G_KM  # noqa: E402


def _gkm(k: int) -> G_KM:
    return G_KM(forest.ARFClassifier(n_models=1, seed=1), n_prototypes=k)


DIST = np.array([[0.0, 0.2, 0.9], [0.2, 0.0, 0.7], [0.9, 0.7, 0.0]])  # a 3-point class


class SmallClassTests(unittest.TestCase):
    def test_class_smaller_than_k_takes_every_point_once(self):
        self.assertEqual(sorted(_gkm(5)._find_single_class_prototypes(DIST)), [0, 1, 2])

    def test_class_at_least_k_is_unchanged(self):
        # greedy k-medoids order: first the medoid (point 1: 0.2+0+0.7), then the point that lowers the sum most
        self.assertEqual(list(_gkm(2)._find_single_class_prototypes(DIST)), [1, 2])
        self.assertEqual(len(_gkm(3)._find_single_class_prototypes(DIST)), 3)


if __name__ == "__main__":
    unittest.main()
